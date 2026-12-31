import json, os, subprocess, sys, tempfile, unittest, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent


class Ops(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.r = Path(self.temp.name)
        subprocess.run([sys.executable,str(HERE/'project.py'),str(self.r),'--init','prueba'],check=True,capture_output=True)
        self.cmd = [sys.executable,str(HERE/'ops.py'),str(self.r)]
    def runop(self,*args,fail=False):
        self.assertTrue((HERE/'ops.py').is_file(), 'Falta motor de operaciones')
        p = subprocess.run(self.cmd+list(args),capture_output=True,text=True,timeout=10)
        if fail:
            self.assertNotEqual(p.returncode,0)
            return
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)
    def test_routing(self):
        conf=self.r/'.ai-project.json'
        cfg=json.loads(conf.read_text())
        cfg['models']=[dict(id='deepseek-pro',skills=['code'],local=False,cost=0,quality=99),dict(id='deepseek-flash',skills=['code','analysis'],local=False,cost=1,quality=88),dict(id='local-test',skills=['code','analysis'],local=True,cost=0,quality=66)]
        conf.write_text(json.dumps(cfg))
        self.assertEqual(self.runop('route','analysis','--budget','1','--risk','high')['model'],'deepseek-flash')
        self.assertEqual(self.runop('route','code','--private')['model'],'local-test')
        self.runop('route','code','--private','--risk','high',fail=True)
        self.runop('route','code','--risk','high',fail=True)
        self.runop('route','vision','--budget','1',fail=True)

    def test_learning(self):
        self.runop('add','T9')
        self.runop('claim','T9','qa')
        def record(run):
            return self.runop('record','T9',run,'--model','deepseek-flash','--result','fail','--rule','tenant-boundary','--ms','500','--tokens','30','--usd','0.02')
        record('run1')
        self.assertEqual(self.runop('metrics')['proposals'],[])
        record('run2')
        self.runop('record','T9','run2','--result','pass','--ms','50',fail=True)
        self.runop('record','T9','run3','--result','pass','--ms','25')
        m=self.runop('metrics')
        self.assertEqual(m['runs'],3)
        self.assertEqual(m['known_usd'],0.04)
        self.assertEqual(m['unknown_cost'],1)
        self.assertEqual(m['proposals'][0]['rule'],'tenant-boundary')
        self.assertEqual(m['proposals'][0]['status'],'candidate')
        self.assertEqual(m['failures'],2)
        self.assertTrue(m['history'])

    def test_demo(self):
        self.runop('add','UI')
        self.runop('claim','UI','dev')
        dist=self.r/'dist'
        dist.mkdir()
        (dist/'index.html').write_text('<h1>Prueba de revisión</h1>')
        (dist/'.env').write_text('NO')
        proc=subprocess.Popen(self.cmd+['review','UI','--sha','b'*40,'--dist','dist','--ttl','2'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            import select
            self.assertTrue(select.select([proc.stdout],[],[],8)[0])
            line=proc.stdout.readline()
            self.assertTrue(line,'No se publicó la URL de prueba')
            url=json.loads(line)['url']
            self.assertTrue(url.startswith('http://127.0.0.1:'))
            with urllib.request.urlopen(url,timeout=2) as response:
                self.assertIn('Prueba de revisión',response.read().decode())
            for bad in [url+'.env',url+'../AGENTS.md',url.split('/')[0]+'//'+url.split('/')[2]+'/']:
                with self.assertRaises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(bad,timeout=2)
                self.assertEqual(err.exception.code,404)
                err.exception.close()
            self.assertEqual(proc.wait(timeout=6),0)
            with self.assertRaises(urllib.error.URLError):urllib.request.urlopen(url,timeout=1)
        finally:
            if proc.poll() is None:proc.kill()
            proc.communicate()

    def test_board(self):
        self.runop('add','T1','--resource','api')
        self.runop('add','T2','--after','T1')
        self.runop('add','T3','--resource','api')
        self.runop('add','T4','--after','T4',fail=True)
        self.runop('claim','T2','a',fail=True)
        self.assertEqual(self.runop('board')['next_batch'],['T1'])
        self.runop('add','T5','--resource','web','--priority','1')
        self.assertEqual(self.runop('board')['next_batch'],['T5','T1'])
        self.runop('block','T5','--reason','espera')
        self.assertIn('T5',self.runop('board')['blocked'])
        self.runop('retry','T5')
        self.assertIn('T5',self.runop('board')['ready'])
        with ThreadPoolExecutor(2) as ex:
            codes=list(ex.map(lambda a:subprocess.run(self.cmd+['claim','T1',a],capture_output=True).returncode,['a','b']))
        self.assertEqual(sorted(codes),[0,1])
        self.runop('claim','T3','c',fail=True)
        self.assertEqual(self.runop('board')['doing'],['T1'])
        self.runop('review','T1','--sha','a'*40)
        self.runop('done','T1','--sha','b'*40,'--reviewer','qa',fail=True)
        self.runop('done','T1','--sha','a'*40,'--reviewer','qa')
        self.assertIn('T2',self.runop('board')['ready'])


if __name__ == '__main__':unittest.main(verbosity=2)
