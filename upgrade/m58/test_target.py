"""Offline tests against the extracted targeted archive and original M5.8 payload."""
import importlib.util
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

package, original = map(Path, sys.argv[1:3])
spec = importlib.util.spec_from_file_location('target', package / 'target.py')
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class Cut(BaseException):
    pass


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        t.M, t.U, t.STATE = root / 'mobile', root / 'ui', root / 'private'
        t.STATE.mkdir()
        t.probe, t.reload_php = Mock(), Mock()
        self.u = t.Update()
        with tarfile.open(original) as archive:
            for name in self.u.old:
                path = t.dest(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.extractfile('pidoors-m58/' + name).read())
        self.other = t.M / 'other.php'
        self.other.write_bytes(b'preserve')
        self.old = self.u.baseline()

    def restored(self):
        self.u.inspect(self.old)
        self.assertEqual(self.other.read_bytes(), b'preserve')

    def test_repeat(self):
        for _ in range(2):
            for action in ['check', 'apply', 'apply', 'verify', 'rollback', 'rollback']:
                t.Update().run(action, None)
            self.restored()

    def test_each_interruption(self):
        publish = t.publish
        for name in self.u.steps:
            def cut(path, *args):
                publish(path, *args)
                if path == t.dest(name):
                    raise Cut()
            with patch.object(t, 'publish', cut), self.assertRaises(Cut):
                self.u.run('apply', None)
            t.Update().rollback()
            self.restored()

    def test_rollback_interruption(self):
        self.u.run('apply', None)
        t.reload_php.side_effect = Cut()
        with self.assertRaises(Cut):
            self.u.rollback()
        t.reload_php.side_effect = None
        t.Update().rollback()
        self.restored()

    def test_failed_verification(self):
        t.probe.side_effect = [None, RuntimeError('HTTPS')]
        with self.assertRaisesRegex(RuntimeError, 'HTTPS'):
            self.u.run('apply', None)
        self.restored()

    def test_helper(self):
        helper = t.dest(t.HISTORY)
        helper.write_bytes(b'foreign')
        with self.assertRaises(RuntimeError):
            self.u.run('apply', None)
        helper.write_bytes((t.ROOT / t.HISTORY).read_bytes())
        self.old = self.u.baseline()
        self.u.run('apply', None)
        self.u.rollback()
        self.restored()

    def test_drift(self):
        self.u.run('apply', None)
        t.dest(t.HISTORY).write_bytes(b'changed')
        with self.assertRaises(RuntimeError):
            self.u.rollback()
        self.u.inspect({t.INDEX: self.u.new[t.INDEX]})

    def test_backup(self):
        self.u.run('apply', None)
        (t.STATE / 'routes.php').write_bytes(b'damaged')
        with self.assertRaises(RuntimeError):
            self.u.rollback()
        self.u.inspect(self.u.new)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
