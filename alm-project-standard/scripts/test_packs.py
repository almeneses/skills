"""Integration tests: official public Git sources; no remote writes."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).with_name('packs.py')
OLD = 'df3cf45b18b6d4fe1c5b9bee5874681e1297cca4'


class Packs(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lock = self.root / '.ai-skills.lock.json'
        self.skills = self.root / '.agents/skills'

    def call(self, *args, reject=False):
        self.assertTrue(CLI.is_file(), 'Falta el gestor de versiones')
        p = subprocess.run([sys.executable, str(CLI), str(self.root), *args], text=True, capture_output=True, timeout=180)
        if reject:
            self.assertNotEqual(p.returncode, 0)
        else:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)

    def test_cycle(self):
        before = self.call('install')
        self.assertEqual(before['count'], 31)
        self.assertTrue((self.skills / 'grilling/SKILL.md').is_file())
        original = self.lock.read_bytes()
        self.assertEqual(self.call('check')['locked'], before['locked'])
        self.assertEqual(self.lock.read_bytes(), original)
        self.assertEqual(self.call('install')['locked'], before['locked'])
        change = self.call('preview', 'osmani', OLD)
        self.assertTrue(change['changes'])
        self.assertEqual(self.lock.read_bytes(), original)
        self.call('apply', 'osmani', OLD)
        self.assertEqual(self.call('verify')['locked']['osmani'], OLD)
        self.assertEqual(self.call('rollback')['locked'], before['locked'])
        self.assertEqual(original, self.lock.read_bytes())
        (self.skills / 'grilling/SKILL.md').write_text('edición local')
        self.call('verify', reject=True)
        self.call('rollback', reject=True)

    def test_preserve(self):
        self.skills.mkdir(parents=True)
        (self.skills/'manual').write_text('local')
        self.call('install', reject=True)
        self.assertEqual((self.skills/'manual').read_text(), 'local')
        self.assertFalse(self.lock.exists())

    def test_escape(self):
        (self.root/'.agents').symlink_to(self.root.parent)
        self.call('install', reject=True)
        self.assertFalse(self.lock.exists())

    def test_reject_mutable(self):
        self.call('apply','pocock','main',reject=True)
        self.assertFalse(self.lock.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
