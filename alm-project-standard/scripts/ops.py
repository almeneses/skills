"""Portable, local coordination. Never merge, deploy, call models or read chat logs."""
import argparse
import math
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time


def need(ok, message):
    if not ok:
        raise SystemExit(message)


def ident(name):
    need(isinstance(name,str) and re.fullmatch(r'[a-zA-Z0-9_.-]{1,64}',name), 'Usa identificadores cortos, sin datos personales')
    return name


def parse():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('board')
    sub.add_parser('metrics')
    rec=sub.add_parser('record')
    rec.add_argument('task',type=ident)
    rec.add_argument('run',type=ident)
    rec.add_argument('--result',choices=('pass','fail'),required=True)
    rec.add_argument('--model',type=ident)
    rec.add_argument('--rule',type=ident)
    rec.add_argument('--ms',type=int,required=True)
    rec.add_argument('--tokens',type=int)
    rec.add_argument('--usd',type=float)
    route=sub.add_parser('route')
    route.add_argument('skill',type=ident)
    route.add_argument('--budget',type=float,default=0)
    route.add_argument('--risk',choices=['normal','high'],default='normal')
    route.add_argument('--private',action='store_true')
    route.add_argument('--exclude',type=ident,action='append',default=[])
    for cmd in ('add','claim','review','done','block','retry'):
        s=sub.add_parser(cmd)
        s.add_argument('task',type=ident)
        if cmd=='add':
            s.add_argument('--resource',type=ident,action='append',default=[])
            s.add_argument('--after',type=ident,action='append',default=[])
            s.add_argument('--priority',type=int,choices=range(1,6),default=3)
        if cmd=='claim':
            s.add_argument('agent',type=ident)
        if cmd in ('review','done'):
            s.add_argument('--sha',required=True)
        if cmd=='review':
            s.add_argument('--dist')
            s.add_argument('--ttl',type=int,default=1200)
        if cmd=='done':
            s.add_argument('--reviewer',required=True,type=ident)
        if cmd=='block':
            s.add_argument('--reason',type=ident,required=True)
    return p


def board(tasks,limit):
    result={k:[] for k in ('ready','doing','review','done')}
    result['blocked']={}
    occupied={r for v in tasks.values() if v['state'] in ('doing','review') for r in v['resources']}
    active=sum(v['state']=='doing' for v in tasks.values())
    for key,t in sorted(tasks.items(),key=lambda item:(item[1]['priority'],item[0])):
        state=t['state']
        if state=='blocked':
            result['blocked'][key]=[t['reason']]
        elif state!='queued':
            result[state].append(key)
        else:
            reasons=['after:'+d for d in t['deps'] if tasks[d]['state']!='done']
            reasons.extend('busy:'+r for r in sorted(occupied.intersection(t['resources'])))
            if active>=limit:
                reasons.append('wip-limit')
            if reasons:
                result['blocked'][key]=reasons
            else:
                result['ready'].append(key)
    result['next_batch']=[]
    for k in result['ready']:
        if active>=limit:
            break
        resources=set(tasks[k]['resources'])
        if not resources.intersection(occupied):
            result['next_batch'].append(k)
            occupied.update(resources)
            active+=1
    return result


def transition(a,tasks,limit):
    op,k=a.action,a.task
    t=tasks.get(k)
    if op=='add':
        need(not t and all(d in tasks for d in a.after),'ID duplicado o dependencia no registrada')
        tasks[k]=dict(state='queued',resources=sorted(set(a.resource)),deps=sorted(set(a.after)),priority=a.priority)
        return
    need(t,'Tarea desconocida')
    if op=='claim':
        need(k in board(tasks,limit)['ready'],'No disponible')
        t.update(state='doing',agent=a.agent,started=time.time())
    if op=='block':
        need(t['state'] in ('doing','review','queued'),'Transición inválida')
        t.update(state='blocked',reason=a.reason)
    if op=='retry':
        need(t['state']=='blocked','No está bloqueada')
        tasks[k]={name:t[name] for name in ('deps','resources','priority')}
        tasks[k]['state']='queued'
    if op in ('review','done'):
        need(re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',a.sha),'SHA completo requerido')
    if op=='review':
        need(t['state']=='doing','No está en curso')
        t.update(state='review',sha=a.sha)
    if op=='done':
        need(t['state']=='review' and t['sha']==a.sha and a.reviewer.casefold()!=t['agent'].casefold(),'Falta revisión independiente del mismo SHA')
        t.update(state='done',reviewer=a.reviewer)


def route(a,config):
    need(math.isfinite(a.budget) and a.budget>=0,'Presupuesto no válido')
    options=[]
    high=a.risk=='high'
    for m in config.get('models',[]):
        name=ident(m['id'])
        if name in a.exclude or ('deepseek' in (name+str(m.get('provider',''))).lower() and name!='deepseek-flash'):
            continue
        if not isinstance(m['skills'],list) or a.skill not in m['skills'] or (a.private and m['local'] is not True):
            continue
        q,cost=m['quality'],m['cost']
        need(all(type(x) in (float,int) and math.isfinite(x) for x in (q,cost)) and 0<=q<=100 and cost>=0,'Perfil no válido')
        if cost>a.budget or q<(80 if high else 60):
            continue
        rank=(-q,cost,name) if high else (cost,-q,name)
        options.append((rank,dict(model=name,quality=q,estimated_usd=cost,local=m['local'] is True)))
    need(options,'Sin modelo elegible; no despachar ni gastar')
    chosen=min(options,key=lambda item:item[0])[1]
    if chosen['model']=='deepseek-flash':
        chosen['effort']='max' if high or a.skill in ('analysis','review','audit') else 'low'
    return dict(chosen,skill=a.skill,criterion='quality-first' if high else 'cost-first',alternatives=len(options)-1,dispatched=False)


def metrics(db):
    rows=[dict(json.loads(body),time=stamp,task=task) for stamp,task,body in db.execute("SELECT time, task, body FROM events WHERE action='record' ORDER BY id")]
    incidents={}
    for row in rows:
        if row['result']=='fail' and row['rule']:
            incidents.setdefault(row['rule'],[]).append(row['run'])
    proposals=[dict(rule=key,runs=ids,status='candidate',prevent='Reproducir en una prueba de regresión y revisar el control antes de adoptarlo') for key,ids in incidents.items() if len(ids)>=2]
    ms=sorted(row['ms'] for row in rows)
    return dict(runs=len(rows),failures=sum(row['result']=='fail' for row in rows),
                known_usd=round(sum(row['usd'] or 0 for row in rows),8),unknown_cost=sum(row['usd'] is None for row in rows),
                tokens_known=sum(row['tokens'] or 0 for row in rows),tokens_unknown=sum(row['tokens'] is None for row in rows),
                p95_ms=ms[math.ceil(.95*len(ms))-1] if ms else None,proposals=proposals,
                history=[dict(at=at,action=op,task=task,details=json.loads(b)) for at,op,task,b in db.execute('SELECT time,action,task,body FROM events ORDER BY id DESC LIMIT 50')])


def main(a):
    os.umask(0o077)
    root=a.root.resolve(strict=True)
    config=json.loads((root/'.ai-project.json').read_text())
    limit=config.get('wip',3)
    need(type(limit)==int and 1<=limit<=32,'WIP inválido')
    ident(config['project'])
    if a.action=='route':
        return route(a,config)
    common=Path(subprocess.check_output(['git','-C',str(root),'rev-parse','--path-format=absolute','--git-common-dir'],text=True).strip()).resolve(strict=True)
    need((common/'objects').is_dir(), 'No hay directorio Git común')
    file=common/'ai-project-ops.sqlite3'
    need(not file.is_symlink(),'SQLite enlazado')
    db=sqlite3.connect(file,timeout=10)
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS state (project TEXT PRIMARY KEY, tasks TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, time REAL, action TEXT, task TEXT, body TEXT)')
        row=db.execute('SELECT project,tasks FROM state').fetchone()
        need(not row or row[0]==config['project'],'Clave de proyecto distinta en este worktree')
        tasks=json.loads(row[1]) if row else {}
        if a.action=='metrics':
            return metrics(db)
        if a.action=='record':
            need(a.task in tasks and tasks[a.task].get('agent'),'Reclamar la tarea primero')
            need(a.ms>=0 and (a.tokens is None or a.tokens>=0) and (a.usd is None or math.isfinite(a.usd) and a.usd>=0),'Métrica inválida')
            need(not db.execute("SELECT 1 FROM events WHERE action='record' AND json_extract(body,'$.run')=?",(a.run,)).fetchone(),'Ejecución registrada')
            t=tasks[a.task]
            body=dict(run=a.run,result=a.result,rule=a.rule,agent=t['agent'],sha=t.get('sha'),model=a.model,usd=a.usd,tokens=a.tokens,ms=a.ms)
            db.execute('INSERT INTO events(time,action,task,body) VALUES(?,?,?,?)',(time.time(),a.action,a.task,json.dumps(body)))
            return metrics(db)
        if a.action!='board':
            transition(a,tasks,limit)
            db.execute('INSERT OR REPLACE INTO state VALUES(?,?)',(config['project'],json.dumps(tasks)))
            db.execute('INSERT INTO events(time,action,task,body) VALUES(?,?,?,?)',(time.time(),a.action,a.task,json.dumps(tasks[a.task])))
        return dict(board(tasks,limit),tasks=tasks)


if __name__=='__main__':
    args=parse().parse_args()
    if args.action=='review' and args.dist:
        from preview import prepare,serve
        server,url=prepare(args.root.resolve(strict=True),args.dist,args.ttl)
        with server:
            main(args)
            serve(server,url,args)
    else:
        print(json.dumps(main(args),ensure_ascii=False,indent=2))
