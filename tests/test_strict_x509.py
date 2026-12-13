"""Run with Python 3.13, PyMySQL 1.1.1, cryptography >= 42 and OpenSSL 3.x."""

from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cryptography import x509

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'pidoors'), str(ROOT / 'tools')]
import db_tls
import stage_strict_ca as migration

PROFILE = ROOT / 'pidoorserv/includes/tls.cnf'
IP = '192.0.2.10'


def openssl(*args, check=True):
    return subprocess.run(['openssl', *args], check=check, capture_output=True, text=True,
                          env=dict(os.environ, OPENSSL_CONF=str(PROFILE)))


class StrictTLS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.d = d = Path(temp.name)
        cls.ca, cls.key = d / 'ca.pem', d / 'ca-key.pem'
        for key in (cls.key, d / 'leaf.key'):
            openssl('genrsa', '-out', key, '2048')
        openssl('req', '-new', '-key', d / 'leaf.key', '-subj', '/CN=simulated',
                '-out', d / 'leaf.csr')
        legacy = d / 'legacy.cnf'
        legacy.write_text(PROFILE.read_text().replace('keyUsage = critical,keyCertSign,cRLSign', '')
                          .replace(',pathlen:0', ''))
        for config, out in [(PROFILE, cls.ca), (legacy, d / 'legacy.pem')]:
            openssl('req', '-new', '-x509', '-sha256', '-days', '30', '-key', cls.key,
                    '-config', config, '-extensions', 'root_ca', '-out', out)
        for name, san in [('db', 'IP:' + IP), ('web', 'DNS:server,IP:' + IP),
                          ('docker', 'DNS:server'), ('listener', 'DNS:sim,IP:192.0.2.11'),
                          ('poll', 'DNS:sim,IP:192.0.2.11'), ('old', 'IP:' + IP)]:
            ext = d / 'leaf.cnf'
            ext.write_text(PROFILE.read_text() + '\nsubjectAltName=' + san + '\n')
            signer = (['-signkey', d / 'leaf.key'] if name == 'poll' else
                      ['-CA', d / 'legacy.pem' if name == 'old' else cls.ca, '-CAkey', cls.key])
            profile = ['-extensions', 'server_leaf']
            if name == 'old':
                ext.write_text('subjectAltName=' + san + '\n')
                profile = []
            openssl('x509', '-req', '-sha256', '-in', d / 'leaf.csr', *signer,
                    '-extfile', ext, *profile, '-out', d / name)

    def test_fresh_root_and_all_leaf_roles(self):
        root = migration.certificate(self.ca)
        usage = root.extensions.get_extension_for_class(x509.KeyUsage)
        self.assertTrue(usage.critical and usage.value.key_cert_sign and usage.value.crl_sign)
        for name, identity in [('db', IP), ('web', IP), ('web', 'server'),
                               ('docker', 'server'), ('listener', '192.0.2.11'),
                               ('listener', 'sim'), ('poll', '192.0.2.11')]:
            with self.subTest(role=name, identity=identity):
                path = self.d / name
                migration.verify_leaf(path if name == 'poll' else self.ca, path, identity)
                leaf = migration.certificate(path)
                bc = leaf.extensions.get_extension_for_class(x509.BasicConstraints)
                self.assertTrue(bc.critical and not bc.value.ca)
                self.assertTrue(leaf.extensions.get_extension_for_class(x509.KeyUsage).critical)
                self.assertIn(x509.ExtendedKeyUsageOID.SERVER_AUTH,
                              leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value)

    def stage(self, dest, key=None, identity=IP, ca=None):
        with redirect_stdout(StringIO()):
            migration.stage(ca or self.d / 'legacy.pem', key or self.key,
                            (self.d / 'old', identity), (self.d / 'web', IP),
                            [(self.d / 'listener', '192.0.2.11')], dest)

    def test_error_92_and_same_key_repair(self):
        legacy = self.d / 'legacy.pem'
        result = openssl('verify', '-x509_strict', '-trusted', legacy, '-purpose', 'sslserver',
                         '-verify_ip', IP, self.d / 'old', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('error 92 at 1 depth', result.stderr)
        dest = self.d / 'candidate.pem'
        originals = {p: p.read_bytes() for p in self.d.iterdir()}
        self.stage(dest)
        old, new = map(migration.certificate, [legacy, dest])
        self.assertEqual(old.public_key(), new.public_key())
        self.assertEqual(old.subject, new.subject)
        self.assertEqual(old.not_valid_after_utc, new.not_valid_after_utc)
        self.assertNotEqual(old.serial_number, new.serial_number)
        for path, data in originals.items():
            self.assertEqual(path.read_bytes(), data)
        with self.assertRaises(FileExistsError):
            self.stage(dest)
        self.handshake(dest, 'old', IP)

    def test_invalid_inputs_do_not_publish(self):
        dest = self.d / 'invalid.pem'
        for args in [dict(key=self.d / 'leaf.key'), dict(identity='192.0.2.99'), dict(ca=self.ca)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.stage(dest, **args)
            self.assertFalse(dest.exists())

    def test_invalid_listener_rejects_entire_candidate(self):
        dest = self.d / 'bad-listener.pem'
        with self.assertRaises(subprocess.CalledProcessError):
            migration.stage(self.d / 'legacy.pem', self.key, (self.d / 'old', IP),
                            (self.d / 'web', IP), [(self.d / 'poll', '192.0.2.11')], dest)
        self.assertFalse(dest.exists())

    def test_installer_and_api_profiles(self):
        for name in ('install.sh', 'docker/server-entrypoint.sh'):
            script = (ROOT / name).read_text(encoding='utf8')
            self.assertIn('-config "$TLS_PROFILE" -extensions root_ca', script)
            self.assertGreaterEqual(script.count('-extensions server_leaf'), 2)
            self.assertIn('openssl verify -x509_strict', script)
        for name in ('install.sh', 'docker/door-entrypoint.sh'):
            script = (ROOT / name).read_text(encoding='utf8')
            self.assertIn('-verify_ip "$CONTROLLER_IP"', script)
            self.assertIn('-extensions server_leaf -extfile', script)
        api = (ROOT / 'pidoorserv/api.php').read_text(encoding='utf8')
        self.assertIn('/includes/tls.cnf', api)
        self.assertIn('-extensions server_leaf', api)
        self.assertIn('openssl verify -x509_strict -purpose sslserver', api)

    def handshake(self, ca, leaf, host):
        with patch.object(db_tls._TLSConnection, 'connect'):
            db = db_tls.connect_verified(str(ca), host=host, user='sim', password='sim',
                                         database='sim', connect_timeout=1)
        if sys.version_info >= (3, 13):
            self.assertTrue(db.ctx.verify_flags & ssl.VERIFY_X509_STRICT)
        self.assertTrue(db.ctx.check_hostname)
        self.assertEqual(db.ctx.verify_mode, ssl.CERT_REQUIRED)
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.load_cert_chain(self.d / leaf, self.d / 'leaf.key')
        ci, co, si, so = [ssl.MemoryBIO() for _ in range(4)]
        client = db.ctx.wrap_bio(ci, co, server_hostname=db.host)
        peer = server.wrap_bio(si, so, server_side=True)
        for _ in range(16):
            for endpoint, out, other in [(client, co, si), (peer, so, ci)]:
                try:
                    endpoint.do_handshake()
                except ssl.SSLWantReadError:
                    pass
                other.write(out.read())
            if client.version() and peer.version():
                return
        self.fail('TLS handshake did not finish')

    def test_driver_checks_server_identity(self):
        self.handshake(self.ca, 'docker', 'server')
        self.handshake(self.ca, 'db', IP)
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.handshake(self.ca, 'db', '192.0.2.99')
        if sys.version_info >= (3, 13):
            with self.assertRaises(ssl.SSLCertVerificationError) as failure:
                self.handshake(self.d / 'legacy.pem', 'old', IP)
            self.assertEqual(failure.exception.verify_code, 92)
