"""Serve only allowlisted static build artifacts in memory, never the source tree."""
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets
import time
from urllib.parse import unquote, urlsplit
import urllib.request

ALLOWED={'.html','.css','.js','.mjs','.png','.jpg','.jpeg','.svg','.webp','.avif','.ico','.woff','.woff2','.gif','.wasm'}


def prepare(root,subdir,ttl):
    folder=root/subdir
    if (not 1<=ttl<=3600 or not folder.is_dir() or folder.resolve()!=folder or
        folder==root or root not in folder.parents or any(p.startswith('.') for p in folder.relative_to(root).parts)):
        raise SystemExit('Indica una carpeta de build real dentro del repo y TTL de 1 a 3600 s')
    files={}
    size=0
    for p in folder.rglob('*'):
        rel=p.relative_to(folder)
        if p.is_symlink():
            raise SystemExit('No se permiten enlaces en la demo')
        if not p.is_file() or p.suffix.lower() not in ALLOWED or any(part.startswith('.') for part in rel.parts):
            continue
        size+=p.stat().st_size
        if size>100*1024*1024 or len(files)>=4000:
            raise SystemExit('Build demasiado grande para la demo local')
        files[rel.as_posix()]=p.read_bytes()
    if not files.get('index.html'):
        raise SystemExit('Falta index.html')
    prefix='/'+secrets.token_urlsafe(24)+'/'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            path=unquote(urlsplit(self.path).path)
            key=path[len(prefix):] or 'index.html'
            if self.headers.get('Host')!=host or not path.startswith(prefix) or key not in files:
                self.send_error(404)
                return
            data=files[key]
            self.send_response(200)
            self.send_header('Content-Type',mimetypes.guess_type(key)[0] or 'application/octet-stream')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self';img-src 'self' data:;style-src 'self' 'unsafe-inline';frame-ancestors 'none';base-uri 'none';form-action 'none';worker-src 'none';object-src 'none'")
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    return server,'http://'+host+prefix


def serve(server,url,a):
    from threading import Thread
    deadline=time.monotonic()+a.ttl
    worker=Thread(target=server.serve_forever,kwargs={'poll_interval':.1},daemon=True)
    worker.start()
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=3) as response:
            if not response.read(1):
                raise SystemExit('Demo sin contenido')
        print(json.dumps(dict(url=url,ttl=a.ttl,task=a.task,sha=a.sha)),flush=True)
        time.sleep(max(0,deadline-time.monotonic()))
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
