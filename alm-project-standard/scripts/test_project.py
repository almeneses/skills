import unittest, subprocess, sys, tempfile, os, json
from pathlib import Path
script=Path(__file__).resolve().with_name('project.py')
class Flows(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR')); self.addCleanup(self.tmp.cleanup); self.r=Path(self.tmp.name)/'repo'
 def cli(self,*args,ok=True):
  self.assertTrue(script.is_file(), 'Falta CLI de proyectos')
  p=subprocess.run([sys.executable,str(script),str(self.r),*args],capture_output=True,text=True)
  if ok:self.assertEqual(0,p.returncode,p.stderr)
  else:self.assertNotEqual(0,p.returncode);return
  return json.loads(p.stdout)
 def test_sin_efectos(self):
  self.assertFalse(self.cli()['git']);self.assertFalse(self.r.exists())
 def test_nuevo(self):
  self.cli('--init','demo','--stack','go,typescript'); self.assertTrue(self.cli()['git']);self.assertEqual('main',subprocess.check_output(['git','branch','--show-current'],cwd=self.r,text=True).strip()); self.assertFalse((self.r/'pyproject.toml').exists());self.assertFalse((self.r/'LICENSE').exists());a=(self.r/'AGENTS.md').read_text();self.assertIn('mem_context',a);self.assertIn('autorización',a);self.assertIn('demo',a);self.assertIn('deepseek-flash',(self.r/'docs/agents.md').read_text());self.assertFalse(self.cli('--init','demo')['created'])
 def test_existente(self):
  (self.r/'web').mkdir(parents=True);(self.r/'web/package.json').write_text('{}');(self.r/'go.mod').write_text('module example.org/demo');(self.r/'AGENTS.md').write_text('original');self.assertEqual(['go','javascript'],self.cli()['stacks']);self.cli('--init','demo');self.assertEqual('original',(self.r/'AGENTS.md').read_text());self.cli('--init','otro',ok=False)
 def test_rechaza(self):
  self.cli('--init','../x',ok=False); self.assertFalse(self.r.exists());self.r.mkdir();(self.r/'docs').symlink_to(self.r.parent);self.cli('--init','demo',ok=False);self.assertFalse((self.r.parent/'agents.md').exists());self.assertFalse((self.r/'.git').exists())
 def test_control(self):
  p=self.cli('--policy','check');self.assertEqual('active',p['enforcement']);self.assertEqual([],p['bypass_actors']);self.assertEqual(['refs/heads/main'],p['conditions']['ref_name']['include']);self.assertEqual({'pull_request','deletion','non_fast_forward','required_status_checks'},{r['type'] for r in p['rules']});self.assertFalse(self.r.exists())
 def test_plan(self):
  p=self.cli('--init','demo','--dry-run');self.assertIn('AGENTS.md',p['planned']);self.assertFalse(self.r.exists())
 def test_sin_checks_ficticios(self):
  self.assertNotIn('required_status_checks',{x['type'] for x in self.cli('--policy')['rules']})
if __name__=='__main__':unittest.main(verbosity=2)
