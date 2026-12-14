// Disposable employee-only boundary. No browser, admin, redirects or request logs.
import https from 'node:https';
import http from 'node:http';
import {readFileSync} from 'node:fs';
import {isIPv4} from 'node:net';
import {pathToFileURL} from 'node:url';

export function gateway(tls,port,phone,host='employee.pidoors.test:8443'){
  if(!Number.isInteger(port)||port<1024||port>65535) throw Error('Invalid employee port');
  return https.createServer({...tls,minVersion:'TLSv1.2'},(req,res)=>{
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Content-Type','application/json');
    const reject=(code=502)=>{if(!res.writableEnded)res.writeHead(code).end('{}')};
    const h=req.headers;
    if(req.socket.remoteAddress!==phone || h.host!==(host==='127.0.0.1:0'?'127.0.0.1:'+req.socket.localPort:host) || h.origin!==undefined ||
       h.cookie!==undefined || h['transfer-encoding'] || Number(h['content-length']??0)!==0 ||
       !/^Bearer [a-f0-9]{48}$/.test(h.authorization??'') ||
       !(req.method==='GET' && req.url==='/api/v1/me/state' ||
         req.method==='POST' && /^\/api\/v1\/me\/enrollments\/[1-9]\d{0,17}\/accept$/.test(req.url)))
      return reject(403);
    const upstream=http.request({host:'127.0.0.1',port,path:req.url,method:req.method,
      agent:false,headers:{authorization:h.authorization}},reply=>{
      if(![200,201,400,401,403,404,409,422].includes(reply.statusCode) ||
         reply.headers.location || !/^application\/json\b/i.test(reply.headers['content-type']??'')){
        reply.destroy();return reject();
      }
      let size=0;const chunks=[];
      reply.on('error',()=>reject());
      reply.on('data',b=>{if((size+=b.length)>16384){reply.destroy();reject()}else chunks.push(b)});
      reply.on('end',()=>{if(!res.writableEnded)res.writeHead(reply.statusCode).end(Buffer.concat(chunks))});
    });
    upstream.on('error',()=>reject());
    upstream.setTimeout(7000,()=>upstream.destroy());
    upstream.end();
  });
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  const [ip,phone,port,chain,key]=process.argv.slice(2);
  for(const addr of [ip,phone])if(!isIPv4(addr)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(addr))
    throw Error('Explicit private lab addresses required');
  if(ip===phone)throw Error('Separate phone required');
  gateway({cert:readFileSync(chain),key:readFileSync(key)},Number(port),phone)
    .listen(8443,ip,()=>console.log('Employee TLS gateway ready. Stop before ending the fixture.'));
}
