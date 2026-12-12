"""Run with python -m unittest discover -s tests -p test_controller_tls.py."""

import ssl
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pymysql
from pymysql.constants import CLIENT

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pidoors'))
import db_tls

PARAMS = dict(host='192.0.2.10', user='synthetic', password='test-only',
              database='simulation', connect_timeout=5)
CA = 'synthetic-ca.pem'


class ControllerTLS(unittest.TestCase):
    def setUp(self):
        # Never create a socket, even if a test unexpectedly calls connect().
        guard = patch('socket.create_connection', side_effect=AssertionError('network'))
        self.addCleanup(guard.stop)
        self.socket = guard.start()

    def tearDown(self):
        self.socket.assert_not_called()

    def test_driver_keeps_ca_and_identity_checks(self):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with patch('ssl.create_default_context', return_value=ctx) as create, \
                patch.object(db_tls._TLSConnection, 'connect') as connect:
            db = db_tls.connect_verified(CA, **PARAMS)
        self.assertEqual(create.call_args.kwargs['cafile'], CA)
        self.assertTrue(db.ssl)
        self.assertEqual(db.host, PARAMS['host'])
        self.assertEqual(db.ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(db.ctx.check_hostname)
        connect.assert_called_once()

    def test_missing_or_invalid_ca_stops_before_network(self):
        with self.assertRaises(ValueError):
            db_tls.connect_verified('', **PARAMS)
        with patch('ssl.create_default_context', side_effect=ssl.SSLError('bad CA')):
            with self.assertRaises(ssl.SSLError):
                db_tls.connect_verified(CA, **PARAMS)

    def test_certificate_errors_propagate_without_retry(self):
        for reason in ('unknown issuer', 'IP address mismatch'):
            with self.subTest(reason=reason):
                error = ssl.SSLCertVerificationError(reason)
                with patch('ssl.create_default_context'), \
                        patch.object(db_tls._TLSConnection, 'connect', side_effect=error) as connect:
                    with self.assertRaises(ssl.SSLCertVerificationError):
                        db_tls.connect_verified(CA, **PARAMS)
                    connect.assert_called_once()

    def test_tls_required_before_authentication(self):
        with patch('ssl.create_default_context'), patch.object(db_tls._TLSConnection, 'connect'):
            db = db_tls.connect_verified(CA, **PARAMS)
        with patch.object(pymysql.connections.Connection, '_request_authentication') as auth:
            db.server_capabilities = 0
            with self.assertRaises(ssl.SSLError):
                db._request_authentication()
            auth.assert_not_called()
            db.server_capabilities = CLIENT.SSL
            db._request_authentication()
            auth.assert_called_once()
