"""Loopback, process-scoped TLS tests. No host trust-store modifications."""
from pathlib import Path
from unittest.mock import patch
import http.server
import os
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
sys.path.insert(0,str(Path(__file__).resolve().parent))
import install as U


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.calls.append(self.path)
        if self.server.redirect:
            self.send_response(307)
            self.send_header('Location','/unexpected')
        else:
            self.send_response(200)
            self.send_header('Content-Type','text/html')
        self.end_headers()

    def log_message(self,*args):
        pass


class Trust(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dir=Path(tmp.name)
        conf=cls.dir/'openssl.cnf'
        conf.write_text('[req]\ndistinguished_name=dn\n[dn]\n')
        def openssl(*args):
            subprocess.run(['openssl',*args],cwd=cls.dir,env=dict(os.environ,OPENSSL_CONF=str(conf)),
                           check=True,capture_output=True,timeout=30)
        for issuer in ('web','database'):
            openssl('req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN='+issuer,
                    '-keyout',issuer+'.key','-out',issuer+'.pem','-addext','basicConstraints=critical,CA:TRUE',
                    '-addext','keyUsage=critical,keyCertSign,cRLSign','-addext','subjectKeyIdentifier=hash')
        openssl('req','-new','-newkey','rsa:2048','-nodes','-subj','/CN=localhost',
                '-keyout','leaf.key','-out','leaf.csr')
        for case in ('web','database','wrong','expired','client'):
            issuer='database' if case=='database' else 'web'
            (cls.dir/'ext').write_text('basicConstraints=critical,CA:FALSE\n'
                'keyUsage=critical,digitalSignature,keyEncipherment\nauthorityKeyIdentifier=keyid\n'
                'extendedKeyUsage='+('clientAuth' if case=='client' else 'serverAuth')+
                '\nsubjectAltName=IP:'+('127.0.0.2' if case=='wrong' else '127.0.0.1')+'\n')
            validity=['-not_before','20200101000000Z','-not_after','20200102000000Z'] if case=='expired' else ['-days','1']
            openssl('x509','-req','-in','leaf.csr','-CA',issuer+'.pem','-CAkey',issuer+'.key',
                    '-CAcreateserial',*validity,'-extfile','ext','-out',case+'.crt')

    def probe(self,cert,trust='web',redirect=False):
        with http.server.HTTPServer(('127.0.0.1',0),Handler) as srv:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(self.dir/(cert+'.crt'),self.dir/'leaf.key')
            srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
            srv.redirect=redirect
            srv.calls=[]
            worker=threading.Thread(target=srv.serve_forever,args=(.02,),daemon=True)
            worker.start()
            try:
                with patch.object(U,'WEB_CA',self.dir/(trust+'.pem')),patch.object(U,'ORIGIN','https://127.0.0.1:'+str(srv.server_port)):
                    U.tls_check()
            finally:
                srv.shutdown()
                worker.join()
                self.assertEqual(srv.calls, ['/'] if cert==trust else [])

    def test_roots(self):
        self.probe('web')
        for cert,ca in [('database','web'),('web','database'),('wrong','web'),('expired','web'),('client','web')]:
            with self.subTest(cert=cert,ca=ca), self.assertRaises(urllib.error.URLError) as caught:
                self.probe(cert,ca)
            self.assertIsInstance(caught.exception.reason,ssl.SSLCertVerificationError)

    def test_redirect(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.probe('web',redirect=True)
        self.assertEqual(caught.exception.code,307)

    def test_configuration(self):
        mixed=self.dir/'mixed.pem'
        mixed.write_bytes((self.dir/'web.pem').read_bytes()+(self.dir/'database.pem').read_bytes())
        for value in [None,Path('relative.pem'),mixed,self.dir/'web.crt',self.dir/'web.key']:
            with self.assertRaises(RuntimeError):
                U.web_context(value)


if __name__=='__main__':
    unittest.main()
