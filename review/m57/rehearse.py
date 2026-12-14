"""Disposable loopback rehearsal only. Child processes inherit no CA trust changes."""
from pathlib import Path
import http.client
import os
import runpy
import ssl
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
lab = runpy.run_path(str(HERE.parent/'m55/lab.py'))


def test(cmd, env, tmp):
    cnf = tmp/'openssl.cnf'
    cnf.write_text('[req]\ndistinguished_name=dn\n[dn]\n')
    def openssl(*args):
        subprocess.run(['openssl', *args], env=dict(os.environ, OPENSSL_CONF=str(cnf)),
                       cwd=tmp, check=True, capture_output=True, timeout=20)

    openssl('req','-new','-x509','-nodes','-newkey','rsa:2048','-subj','/CN=Fixture Root',
            '-days','1','-keyout','ca.key','-out','ca.pem','-addext','basicConstraints=critical,CA:TRUE',
            '-addext','keyUsage=critical,keyCertSign,cRLSign','-addext','subjectKeyIdentifier=hash')
    openssl('req','-new','-nodes','-newkey','rsa:2048','-subj','/CN=Fixture',
            '-keyout','leaf.key','-out','leaf.csr')
    (tmp/'leaf.cnf').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n'
                                'extendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1\nauthorityKeyIdentifier=keyid\n')
    openssl('x509','-req','-in','leaf.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial',
            '-days','1','-extfile','leaf.cnf','-out','leaf.pem')
    context = ssl.create_default_context(cafile=str(tmp/'ca.pem'))
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    with lab['LAB']['portal'](cmd,env,tmp,False) as (admin,ids), lab['phone'](cmd,env,tmp) as (employee,pair):
        js = """
        import {readFileSync as read} from 'node:fs';
        const {gateway}=await import(process.argv[1]);
        const server=gateway({key:read('leaf.key'),cert:read('leaf.pem')},Number(process.argv[2]),
                             '127.0.0.1','127.0.0.1:0');
        server.listen(0,'127.0.0.1',()=>console.log(server.address().port));
        """
        proc = subprocess.Popen(['node','--input-type=module','-e',js,(HERE/'gateway.mjs').as_uri(),
                                 employee.split(':')[1]], cwd=tmp, stdout=subprocess.PIPE, text=True)
        try:
            port = int(proc.stdout.readline())
            lab['exercise'](admin,ids,employee,pair,
                            lambda: http.client.HTTPSConnection('127.0.0.1',port,context=context,timeout=12))
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='m57-') as folder:
        lab['LAB']['run'](Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(folder),lab=test)
