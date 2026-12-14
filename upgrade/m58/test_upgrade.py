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
        for case in ('history','nonadmin','bearer','overflow','missing','state','accept','capabilities','mixed','csrf','role','plain','no-profile','expired'):
            with self.subTest(case=case):
                got=subprocess.run([os.environ.get('M58_PHP','php'),*os.environ.get('M58_TEST_ARGS','').split(),
                    str(src/'route_test.php'),case,str(target)],check=True,capture_output=True,text=True)
                self.assertIn('PASS '+case,got.stdout)

    def test_compatibility(self):
        root=Path(__file__).resolve().parents[2]
        self.assertEqual(len(U.auth_fingerprints(root/'pidoorserv')),7)
        conf=(root/'nginx/pidoors.conf').read_text(encoding='utf8')
        params='\nfastcgi_param HTTPS $https if_not_empty;\nfastcgi_param REQUEST_URI $request_uri;\n'
        U.check_nginx(conf+params)
        with self.assertRaises(RuntimeError):
            U.check_nginx(conf.replace('/var/www/pidoors/api.php','/wrong.php')+params)
        with self.assertRaises(RuntimeError):
            U.check_nginx(conf)

    def test_publish_and_restore(self):
        root=Path(__file__).resolve().parents[2]
        for fail in (True,False):
            backup=self.root/('pidoors-m58-20261214T00000'+str(int(fail))+'Z')
            backup.mkdir()
            (backup/'api.php').write_bytes(self.old)
            (backup/'index.html').write_bytes(b'old portal')
            U.API.write_bytes(self.old)
            (self.ui/'index.html').write_bytes(b'old portal')
            (self.ui/'assets').mkdir(exist_ok=True)
            (self.ui/'assets/old.js').write_bytes(b'old asset')
            (self.web/'includes/config.php').write_bytes(b'original config')
            shutil.copytree(root/'pidoorserv/includes/mobile',self.package/'mobile',dirs_exist_ok=True)
            (self.package/'ui/assets').mkdir(exist_ok=True)
            (self.package/'ui/assets/new.js').write_bytes(b'new asset')
            with patch.object(U,'run'),patch.object(U,'preflight'),patch.object(U,'migrate'), \
                 patch.object(U.os,'chown',create=True),patch.object(U.time,'sleep'),patch.object(U,'probe') as probe:
                if fail:
                    probe.side_effect=RuntimeError('offline')
                    with self.assertRaisesRegex(RuntimeError,'offline'):
                        U.apply(backup)
                else:
                    U.apply(backup)
                    self.assertEqual(U.API.read_bytes(),self.original)
                    self.assertEqual((self.ui/'index.html').read_bytes(),b'new')
                    U.rollback(backup)
            self.assertFalse(U.FLAG.exists())
            self.assertEqual(U.API.read_bytes(),self.old)
            self.assertEqual((self.ui/'index.html').read_bytes(),b'old portal')
            self.assertEqual((self.ui/'assets/old.js').read_bytes(),b'old asset')
            self.assertEqual((self.web/'includes/config.php').read_bytes(),b'original config')

    def test_router(self):
        self.assertEqual(U.hook(self.old),self.original)
        for router in (self.original,self.old+U.ANCHOR,b''):
            with self.assertRaises(RuntimeError):
                U.hook(router)

    def test_preflight_requires_compatibility(self):
        (self.web/'VERSION').write_text('0.4.11')
        U.API.write_bytes(self.old)
        (self.ui/'index.html').touch()
        (self.ui/'assets').mkdir()
        with patch.object(U,'compatible',side_effect=RuntimeError('compatibility refused')),patch.object(U,'run'):
            with self.assertRaisesRegex(RuntimeError,'compatibility refused'):
                U.preflight()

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
