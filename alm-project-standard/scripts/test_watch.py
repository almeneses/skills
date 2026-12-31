import json, subprocess, sys, tempfile, unittest
from pathlib import Path
import packs


class Watch(unittest.TestCase):
    def test_notice(self):
        script = Path(__file__).with_name('watch.py')
        self.assertTrue(script.exists(), 'Falta el vigilante')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            rev = dict(packs.DEFAULT, osmani='df3cf45b18b6d4fe1c5b9bee5874681e1297cca4')
            lock = path / '.ai-skills.lock.json'
            lock.write_text(json.dumps(packs.manifest(rev, {})))
            def tick():
                return subprocess.check_output([sys.executable, str(script), str(path)], text=True, timeout=120)
            msg = tick()
            self.assertIn('accessibility-engineering', msg)
            self.assertIn('Osmani', msg)
            self.assertEqual(tick(), '')
            self.assertEqual(packs.load(lock)['locked'], rev)


if __name__ == '__main__':
    unittest.main(verbosity=2)
