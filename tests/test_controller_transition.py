"""Offline controller lifecycle tests. No daemon, service or device is started."""

import os
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'pidoors'))
import enroll
import upgrade_controller_0411 as migration


class Transition(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name)
        self.conf = self.target / 'conf'
        self.conf.mkdir()
        (self.target / 'VERSION').write_text('0.4.11\n')
        (self.conf / 'zone.json').write_text('{"zone":"simulation"}')
        (self.conf / 'config.json').write_text('{"simulation":{"sqladdr":"192.0.2.1","custom":true}}')
        (self.conf / 'ca.pem').write_text('synthetic CA')
        (self.conf / 'listener.key').write_text('synthetic identity')
        (self.target / 'cache').mkdir()
        (self.target / 'cache' / 'data').write_text('synthetic cache')
        for name in (migration.DAEMON, migration.UPDATER):
            (self.target / name).write_text('legacy ' + name)
        self.before = self.snapshot()

    def snapshot(self):
        return {p.relative_to(self.target): p.read_bytes()
                for p in self.target.rglob('*') if p.is_file()}

    def test_order_configuration_and_retry(self):
        with patch('ssl.create_default_context'), patch('os.replace', wraps=os.replace) as replace:
            migration.upgrade(self.target)
            self.assertEqual([call.args[1].name for call in replace.call_args_list],
                             [migration.UPDATER, migration.HELPER, migration.DAEMON])
            after = self.snapshot()
            migration.upgrade(self.target)
            self.assertEqual(self.snapshot(), after)
        for name, data in self.before.items():
            if name.name not in (migration.DAEMON, migration.UPDATER):
                self.assertEqual(after[name], data)

    def test_invalid_ca_changes_nothing(self):
        with self.assertRaises(ssl.SSLError):
            migration.upgrade(self.target)
        self.assertEqual(self.snapshot(), self.before)

    def test_wrong_version(self):
        (self.target / 'VERSION').write_text('0.4.10')
        with self.assertRaises(ValueError):
            migration.upgrade(self.target)

    def test_missing_helper_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'pidoors'
            source.mkdir()
            (source.parent / 'VERSION').write_text('0.4.11')
            shutil.copy(migration.SOURCE / migration.UPDATER, source)
            with patch('ssl.create_default_context'), self.assertRaises(FileNotFoundError):
                migration.upgrade(self.target, source)
        self.assertEqual(self.snapshot(), self.before)

    def test_failed_activation_leaves_legacy_daemon_and_disabled_updater(self):
        real_replace = os.replace
        for failed in (migration.HELPER, migration.DAEMON):
            def inject(src, dest):
                if dest.name == failed:
                    raise OSError('simulated write failure')
                real_replace(src, dest)

            with self.subTest(failed=failed), patch('ssl.create_default_context'), \
                    patch('os.replace', side_effect=inject), self.assertRaises(OSError):
                migration.upgrade(self.target)
            after = self.snapshot()
            for path, data in self.before.items():
                if path.name != migration.UPDATER:
                    self.assertEqual(after[path], data)
            self.assertEqual(after[Path(migration.UPDATER)],
                             (migration.SOURCE / migration.UPDATER).read_bytes())
        with patch('ssl.create_default_context'):
            migration.upgrade(self.target)


class Bootstrap(unittest.TestCase):
    def test_automatic_update_paths_disabled(self):
        daemon = (ROOT / 'pidoors/pidoors.py').read_text(encoding='utf8')
        self.assertNotIn('trigger_update', daemon)
        self.assertIn('failed: automatic updates disabled', daemon)
        stub = (ROOT / 'pidoors/pidoors-update.sh').read_text(encoding='utf8')
        commands = [line for line in stub.splitlines() if line and not line.startswith('#')]
        self.assertEqual(len(commands), 2)
        self.assertTrue(commands[0].startswith('echo "Automatic controller updates'))
        self.assertEqual(commands[1], 'exit 1')

    def test_verified_bootstrap_only(self):
        for path in ('install.sh', 'docker/door-entrypoint.sh'):
            script = (ROOT / path).read_text(encoding='utf8')
            self.assertNotIn('ssl_disabled', script)
            self.assertNotIn('http://$DB_HOST/ca.pem', script)
            self.assertLess(script.index('openssl verify -CAfile "$CA_PATH"'),
                            script.index('/enroll.py'))
            self.assertEqual(script.count('db = connect_verified('), 2)
        native = (ROOT / 'install.sh').read_text(encoding='utf8')
        self.assertLess(native.index('connect_verified(ca,'), native.index('/enroll.py'))
        self.assertLess(native.index('Unexpected database verification result'),
                        native.index('systemctl enable pidoors.service'))
        door = (ROOT / 'docker/door-entrypoint.sh').read_text(encoding='utf8')
        self.assertLess(door.index('/run/pidoors-trust/ca.pem'), door.index('connect_verified'))

    def test_enrollment_verification_failure_never_retries(self):
        with tempfile.TemporaryDirectory() as temp:
            csr = Path(temp) / 'request'
            csr.write_text('synthetic')
            output = Path(temp) / 'listener.crt'
            with patch.dict(os.environ, ENROLL_PASSWORD='synthetic', ENROLL_SECRET='test'), \
                    patch('ssl.create_default_context') as context, \
                    patch('http.client.HTTPSConnection') as https:
                https.return_value.request.side_effect = ssl.SSLCertVerificationError('bad identity')
                with self.assertRaises(ssl.SSLCertVerificationError):
                    enroll.enroll('server', 'test-ca.pem', 'test', 'sim', '192.0.2.2', csr, output)
                context.assert_called_once_with(cafile='test-ca.pem')
                https.assert_called_once_with('server', context=context.return_value, timeout=10)
                https.return_value.request.assert_called_once()
                self.assertFalse(output.exists())
