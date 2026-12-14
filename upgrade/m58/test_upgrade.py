import sys
from pathlib import Path
import tempfile
import subprocess
import shutil
import os
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import install as U


class Upgrade(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.web=self.root/'api'
        self.ui=self.root/'ui'
        self.web.mkdir()
        self.ui.mkdir()
        self.mobile=self.web/'includes/mobile'
        self.mobile.parent.mkdir()
        self.package=self.root/'release'
        self.package.mkdir()
        (self.package/'ui').mkdir()
        (self.package/'ui/index.html').write_bytes(b'new')
        (self.package/'SHA256SUMS').write_bytes(b'manifest')
        original=(U.ROOT.parents[1]/'pidoorserv/api.php').read_bytes()
        off=original.index(b'// PiDoors mobile 0058.1.')
        end=original.index(U.ANCHOR,off)
        (self.package/'hook.txt').write_bytes(original[off:end])
        self.old=original[:off]+original[end:]
        self.original=original
        replacements=patch.multiple(U, ROOT=self.package, WEB=self.web, API=self.web/'api.php',
                MOBILE=self.mobile, FLAG=self.mobile/'enabled', UI=self.ui, BACKUPS=self.root)
        replacements.start()
        self.addCleanup(replacements.stop)

    def test_routes(self):
        src=Path(__file__).resolve().parent
        target=self.root/'mobile'
        shutil.copytree(src.parents[1]/'pidoorserv/includes/mobile',target)
        (target/'enabled').touch()
        for case in ('state','accept','capabilities','mixed','csrf','role','plain','no-profile','expired'):
            with self.subTest(case=case):
                got=subprocess.run([os.environ.get('M58_PHP','php'),*os.environ.get('M58_TEST_ARGS','').split(),
                    str(src/'route_test.php'),case,str(target)],check=True,capture_output=True,text=True)
                self.assertIn('PASS '+case,got.stdout)

    def test_router(self):
        self.assertEqual(U.hook(self.old),self.original)
        for router in (self.original,self.old+U.ANCHOR,b''):
            with self.assertRaises(RuntimeError):
                U.hook(router)

    def test_migration(self):
        tables=U.ddl()
        self.assertEqual(len(tables),10)
        for name in tables:
            self.assertTrue(name.startswith(('m52_','m58_')))
        with patch.object(U,'sql',return_value='m52_employees'):
            with self.assertRaises(RuntimeError):
                U.migrate(True)

    def test_rollback(self):
        backup=self.root/'pidoors-m58-20261214T000000Z'
        backup.mkdir()
        (backup/'api.php').write_bytes(self.old)
        (backup/'index.html').write_bytes(b'old')
        (backup/'started').write_text(U.digest(self.package/'SHA256SUMS'))
        U.API.write_bytes(self.original)
        (self.ui/'index.html').write_bytes(b'new')
        self.mobile.mkdir()
        U.FLAG.touch()
        with patch.object(U,'run'),patch.object(U,'sql',side_effect=AssertionError), patch.object(U.os,'chown',create=True):
            U.rollback(backup)
        self.assertEqual(U.API.read_bytes(),self.old)
        self.assertEqual((self.ui/'index.html').read_bytes(),b'old')
        self.assertFalse(U.FLAG.exists())

    def test_drift(self):
        with patch.object(U,'sql',side_effect=['m58_migrations\nm52_employees','m52_employees\t0058.1\tbad\tbad']):
            with self.assertRaises(RuntimeError):
                U.migrate(True)


if __name__=='__main__':
    unittest.main()
