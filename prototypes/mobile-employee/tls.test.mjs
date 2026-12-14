// Local transport test. Trust is scoped to a child process. No OS trust changes.
import {execFileSync,spawn} from 'node:child_process';
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {createServer} from 'node:https';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {gateway} from '../../review/m57/gateway.mjs';
import {createServer as httpServer} from 'node:http';
import {client} from './client.ts';

if (process.env.NODE_TLS_REJECT_UNAUTHORIZED === '0') throw Error('TLS verification required');
if (process.argv[2]) {
  const endpoint = client(process.argv[2], 'f'.repeat(48));
  if (process.argv[3]==='valid') {
    assert.equal((await endpoint.refresh()).label,'Fictional TLS');
  } else if(process.argv[3]==='redirect'){
    await assert.rejects(endpoint.refresh(),e=>e.cause?.message==='unexpected redirect');
  } else if(process.argv[3]==='gateway'){
    assert.equal((await endpoint.refresh()).label,'Fictional TLS');
    assert.equal((await endpoint.accept(1)).label,'Fictional TLS');
    const headers={Authorization:'Bearer '+'f'.repeat(48)};
    for(const path of ['/api/v1/admin','/api/v1/me/state?x=1','/'])
      assert.equal((await fetch(process.argv[2]+path,{headers})).status,403);
    const blocked=await fetch(process.argv[2]+'/api/v1/me/enrollments/2/accept',{headers,method:'POST',redirect:'error'});
    assert.equal(blocked.status,502);
    assert.equal(blocked.headers.has('location'),false);
  } else {
    const codes=process.argv[3]==='expired'?['CERT_HAS_EXPIRED']:process.argv[3]==='wrong-name' ? ['ERR_TLS_CERT_ALTNAME_INVALID'] :
      ['UNABLE_TO_VERIFY_LEAF_SIGNATURE','UNABLE_TO_GET_ISSUER_CERT_LOCALLY','SELF_SIGNED_CERT_IN_CHAIN'];
    await assert.rejects(endpoint.refresh(),e=>codes.includes(e.cause?.code));
  }
} else {
  const dir=mkdtempSync(join(tmpdir(),'employee-tls-'));
  const openssl=(...args)=>execFileSync('openssl',args,{cwd:dir,stdio:'pipe',env:{...process.env,OPENSSL_CONF:join(dir,'test.cnf')}});
  try {
    writeFileSync(join(dir,'test.cnf'),'[req]\ndistinguished_name=dn\n[dn]\n[ca_cert]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n');
    openssl('req','-new','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=Fictional lab root','-extensions','ca_cert','-keyout','ca.key','-out','ca.pem');
    openssl('req','-new','-newkey','rsa:2048','-nodes','-subj','/CN=Fictional server','-keyout','server.key','-out','server.csr');
    for(const mode of ['valid','untrusted','wrong-name','expired','redirect','gateway']) {
      writeFileSync(join(dir,'leaf.cnf'),'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=IP:'+(mode==='wrong-name'?'127.0.0.2':'127.0.0.1')+'\n');
      openssl('x509','-req','-in','server.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial',...(mode==='expired'?['-not_before','20200101000000Z','-not_after','20200102000000Z']:['-days','1']),'-extfile','leaf.cnf','-out','server.pem');
      let hits=0;
      const options={cert:readFileSync(join(dir,'server.pem')),key:readFileSync(join(dir,'server.key')),minVersion:'TLSv1.2'};
      const handler=(req,res)=>{
        hits++;
        if(mode==='redirect'||req.url.endsWith('/2/accept'))return res.writeHead(307,{Location:'/blocked'}).end();
        res.setHeader('Content-Type','application/json');
        res.end(JSON.stringify({label:'Fictional TLS',id:1,invitation:'pending',enforcement:false,deviceState:null,credential:null}));
      };
      const local=httpServer(handler);
      local.listen(0,'127.0.0.1');
      await once(local,'listening');
      const server=mode==='gateway'?gateway(options,local.address().port,'127.0.0.1','127.0.0.1:0'):createServer(options,handler);
      server.listen(0,'127.0.0.1');
      await once(server,'listening');
      try {
        const env={...process.env};
        if(mode!=='untrusted')env.NODE_EXTRA_CA_CERTS=join(dir,'ca.pem');
        const child=spawn(process.execPath,['--experimental-strip-types',fileURLToPath(import.meta.url),
          'https://127.0.0.1:'+server.address().port,mode],{stdio:'inherit',env});
        const [code]=await once(child,'exit');
        assert.equal(code,0);
        assert.equal(hits,mode==='gateway'?3:['valid','redirect'].includes(mode)?1:0);
        console.log('PASS',mode);
      } finally { server.close(); local.close(); }
    }
  } finally { rmSync(dir,{recursive:true,force:true}); }
}
