"""Only public trees, no checkout, no agent, no install. Empty output means no news."""
import hashlib
import json
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import packs


def snapshot(src, rev, folder):
    packs.git(folder, 'fetch', '-q', '--depth=1', '--no-tags', packs.url(src), packs.sha(rev))
    raw = packs.git(folder, 'ls-tree', '-rz', rev, '--', 'skills', 'LICENSE')
    rows = {}
    for entry in filter(None, raw.split(b'\0')):
        meta, name = entry.decode().split('\t', 1)
        rows[name] = meta
    return rows


def compare(src, old):
    head = packs.latest(src)
    if head == old:
        return None
    with tempfile.TemporaryDirectory() as folder:
        packs.git(folder, 'init', '-q')
        a, b = (snapshot(src, r, folder) for r in (old, head))
    def dirs(tree):
        return {p.rsplit('/',1)[0] for p in tree if p.endswith('/SKILL.md')}
    known = set(packs.PATHS[src].values())
    paths = dirs(a) ^ dirs(b)
    changed = {p:b.get(p) for p in a.keys()|b.keys() if a.get(p)!=b.get(p) and
               (p=='LICENSE' or any(p.startswith(d+'/') for d in known|paths))}
    if not changed:
        return None
    risky = 'LICENSE' in changed or bool(dirs(a)-dirs(b)) or any(not p.endswith(('.md','.yaml','.yml')) for p in changed)
    labels = []
    for label, group in [('Nuevas',dirs(b)-dirs(a)),('Retiradas o movidas',dirs(a)-dirs(b)),
                         ('Modificadas',{d for d in known & dirs(a) & dirs(b) if any(p.startswith(d+'/') for p in changed)})]:
        if group:
            names = [re.sub('[^a-zA-Z0-9._-]','?',d.split('/')[-1])[:60] for d in sorted(group)]
            labels.append(label+': '+', '.join(names[:8])+(' y otras '+str(len(names)-8) if len(names)>8 else ''))
    if 'LICENSE' in changed:
        labels.append('Cambió la licencia.')
    if not labels:
        labels.append('Cambios de estructura: revisar compatibilidad.')
    author = {'osmani':'Addy Osmani','pocock':'Matt Pocock'}[src]
    advice = 'Mantener la versión actual; revisar compatibilidad, licencias o scripts.' if risky else 'Probar por separado antes de proponer la actualización.'
    body = '\n'.join([author+' · '+old[:8]+' → '+head[:8], *labels, advice,
                     'https://github.com/'+packs.REPOS[src]+'/compare/'+old+'...'+head])
    fingerprint = hashlib.sha256(json.dumps([old,changed],sort_keys=True).encode()).hexdigest()
    return fingerprint,body


def watch(root):
    state = root/'.watch-state.json'
    old = json.loads(state.read_text()) if state.exists() else {}
    locked = packs.load(root/'.ai-skills.lock.json')['locked']
    updated, messages = {}, []
    with ThreadPoolExecutor(2) as pool:
        futures = {s:pool.submit(compare,s,v) for s,v in locked.items()}
        for src,f in futures.items():
            result = f.result()
            if result:
                updated[src], text = result
                if old.get(src)!=updated[src]:
                    messages.append(text)
    if updated!=old:
        with tempfile.NamedTemporaryFile('w',dir=root,delete=False) as tmp:
            json.dump(updated,tmp)
        os.replace(tmp.name,state)
    if messages:
        print('Novedades de skills · sin instalar cambios\n\n'+'\n\n'.join(messages))


if __name__=='__main__':
    watch(Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'.local/share/alm-project-standard')
