"""Read-only check, pinned installation and reversible updates for a dedicated skills directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from contextlib import contextmanager

REPOS = {'osmani': 'addyosmani/agent-skills', 'pocock': 'mattpocock/skills'}
DEFAULT = {'osmani': 'abeb209c43eb9fff62ab078d48c16d8d11d6257c',
           'pocock': '558baad362af1352fb24c7998d758ba15ed8d581'}
OSMANI = '''accessibility-engineering api-and-interface-design browser-testing-with-devtools ci-cd-and-automation code-review-and-quality code-simplification constraint-driven-development context-engineering debugging-and-error-recovery deprecation-and-migration documentation-and-adrs doubt-driven-development frontend-ui-engineering git-workflow-and-versioning idea-refine incremental-implementation interview-me observability-and-instrumentation performance-optimization planning-and-task-breakdown security-and-hardening shipping-and-launch source-driven-development spec-driven-development test-driven-development using-agent-skills'''.split()
POCOCK = ['grill-me','grill-with-docs','grilling','domain-modeling','improve-codebase-architecture']
PATHS = {'osmani': {n:'skills/'+n for n in OSMANI},
         'pocock': {n:('skills/productivity/' if n in ('grill-me','grilling') else 'skills/engineering/')+n for n in POCOCK}}
ALL = sorted(OSMANI + POCOCK)


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def sha(s):
    require(isinstance(s,str) and re.fullmatch('[a-f0-9]{40}',s), 'Se requiere commit SHA completo, no rama ni etiqueta')
    return s


def git(folder,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(['git','-c','core.hooksPath='+os.devnull,*args],cwd=folder,
                          env=env,capture_output=True,check=True,timeout=90).stdout


def url(src):
    return 'https://github.com/'+REPOS[src]+'.git'


def latest(src):
    with tempfile.TemporaryDirectory() as d:
        result=git(d,'ls-remote','--exit-code',url(src),'refs/heads/main')
        return sha(result.decode().split()[0])


def fetch(src,rev,out):
    with tempfile.TemporaryDirectory() as d:
        git(d,'init','-q')
        git(d,'fetch','-q','--no-tags','--depth=1',url(src),sha(rev))
        require(git(d,'rev-parse','FETCH_HEAD^{commit}').decode().strip()==rev,'Commit inesperado')
        paths=PATHS[src]
        entries=git(d,'ls-tree','-r','-z',rev,'--','LICENSE',*paths.values()).split(b'\0')
        require(len(entries)<1000,'Demasiados archivos: revisar')
        for entry in filter(None,entries):
            info, name=entry.decode().split('\t',1)
            mode,kind,oid=info.split()
            require(mode in ('100644','100755') and kind=='blob','Enlace o submódulo no admitido')
            if name=='LICENSE':
                dest='LICENSE-'+src
            else:
                matches=[n for n,p in paths.items() if name.startswith(p+'/')]
                require(len(matches)==1,'Ruta inesperada')
                n=matches[0]
                dest=n+name[len(paths[n]):]
            require(all(re.fullmatch('[a-zA-Z0-9_+.-]+',s) and s not in ('.','..','.git') for s in dest.split('/')),'Ruta no permitida')
            b=git(d,'cat-file','blob',oid)
            require(len(b)<3000000 and b'\x00' not in b,'Revisar archivo binario o tamaño')
            b.decode('utf-8')
            target=out/dest
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as f:
                f.write(b)
        require('MIT License' in (out/('LICENSE-'+src)).read_text(encoding='utf-8'),'Revisar licencia')


def index(folder):
    files={}
    for p in folder.rglob('*'):
        require(not p.is_symlink() and (p.is_file() or p.is_dir()),'Ruta especial: '+str(p))
        if p.is_file():
            files[p.relative_to(folder).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    delta={p.name for p in folder.iterdir()} ^ set(ALL+['LICENSE-osmani','LICENSE-pocock'])
    require(not delta,'Revisar elementos ausentes o inesperados: '+str(sorted(delta)))
    for n in ALL:
        text=(folder/n/'SKILL.md').read_text(encoding='utf-8')
        require(re.search('(?m)^name: *'+re.escape(n)+' *$',text),'Nombre inválido: '+n)
    return files


def manifest(revs,files):
    data=json.dumps(files,sort_keys=True).encode()
    return dict(format=1,sources=REPOS,locked=revs,skills=ALL,count=len(ALL),sha256=hashlib.sha256(data).hexdigest())


def load(path):
    data=json.loads(path.read_text(encoding='utf-8'))
    require(data.get('format')==1 and data.get('sources')==REPOS and data.get('skills')==ALL and set(data['locked'])==set(REPOS),'Lock incompatible; revisar antes de continuar')
    for rev in data['locked'].values():
        sha(rev)
    return data


@contextmanager
def guard(path):
    path.mkdir()
    try:
        yield
    finally:
        path.rmdir()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('cmd',choices=['install','check','preview','apply','rollback','verify'])
    parser.add_argument('source',nargs='?',choices=list(REPOS))
    parser.add_argument('commit',nargs='?')
    a=parser.parse_args()
    changing=a.cmd in ('apply','preview')
    require(bool(a.source and a.commit) if changing else not (a.source or a.commit),'Uso: preview|apply osmani|pocock SHA')
    if changing:
        sha(a.commit)
    root=a.root.expanduser().absolute()
    require(root.is_dir() and root.resolve()==root and root not in (Path.home(),Path(root.anchor)), 'Directorio raíz no válido')
    parent=root/'.agents'
    dst=parent/'skills'
    lock=root/'.ai-skills.lock.json'
    last=parent/'ai-skills.previous.json'
    busy=parent/'ai-skills.busy'
    for p in (parent,dst,lock,last,busy):
        require(not p.is_symlink() and p.resolve()==p,'No se admiten enlaces en el destino')
    require(not busy.exists(),'Hay otra instalación en curso')
    old=load(lock) if lock.exists() else None
    revs=dict(old['locked'] if old else DEFAULT)
    result=dict(locked=revs,count=len(ALL))
    if a.cmd=='check':
        with ThreadPoolExecutor(2) as pool:
            heads=dict(zip(REPOS,pool.map(latest,REPOS)))
        return dict(result,remote=heads,changed=[s for s in REPOS if revs[s]!=heads[s]],has_lock=bool(old))
    if dst.exists():
        require(old and dst.is_dir(),'No se sustituye una instalación ajena')
        current=index(dst)
        require(manifest(revs,current)==old,'Ediciones locales o lock distinto: revisar y no sobrescribir')
        if a.cmd in ('install','verify'):
            return dict(result,verified=True)
    else:
        require(a.cmd=='install','Instalar primero')
        current={}
    expected=old
    if a.cmd=='rollback':
        expected=load(last)
        revs=expected['locked']
    if changing:
        revs[a.source]=a.commit
        expected=None
    if a.cmd!='preview':
        parent.mkdir(exist_ok=True)
    work=None if a.cmd=='preview' else parent
    with tempfile.TemporaryDirectory(dir=work,prefix='packs-') as temp:
        tmp=Path(temp)
        stage=tmp/'new'
        stage.mkdir()
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda s:fetch(s,revs[s],stage),REPOS))
        new=index(stage)
        doc=manifest(revs,new)
        if expected:
            require(expected==doc,'El contenido no coincide con el lock')
        changes=sorted(k for k in set(current)|set(new) if current.get(k)!=new.get(k))
        result=dict(locked=revs,count=len(ALL),changes=changes)
        if a.cmd=='preview':
            return result
        def save(p,obj):
            p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n',encoding='utf-8')
        save(tmp/'lock',doc)
        with guard(busy):
            require((load(lock) if lock.exists() else None)==old,'El lock cambió durante la descarga')
            require((index(dst) if dst.exists() else {})==current,'Instalación concurrente: cancelar')
            if current and doc==old:
                return dict(result,verified=True)
            if current:
                save(tmp/'previous',old)
                (tmp/'previous').replace(last)
                dst.rename(tmp/'old')
            try:
                stage.rename(dst)
                require(manifest(revs,index(dst))==doc,'Falló la verificación')
                (tmp/'lock').replace(lock)
            except BaseException:
                if not stage.exists():
                    dst.rename(stage)
                if current:
                    (tmp/'old').rename(dst)
                raise
            require(load(lock)==doc,'Falló la lectura del lock')
        return dict(result,verified=True)


if __name__=='__main__':
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        raise SystemExit('No se completó: '+str(exc))
