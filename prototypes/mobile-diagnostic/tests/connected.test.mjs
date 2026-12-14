import {test} from 'node:test';
import assert from 'node:assert/strict';
import {connection} from '../src/connection.ts';
import {Refused,client} from '../src/client.ts';
const pending={id:44,label:'Fictional Indigo',invitation:'pending',deadline:'2030-02-01',
  device:null,deviceState:null,enforcement:false,credential:null};
const bound={...pending,invitation:'accepted',device:54,deviceState:'bound'};
const active={...bound,credential:{id:61,state:'active',revision:1,expires:'2032-01-01'}};
const reader=value=>({refresh:async()=>value,accept:async()=>bound});
test('enroll once without issuing anything locally',async()=>{
  const c=connection();
  assert.equal(c.snapshot().freshness,'Unavailable');
  let calls=0;
  await c.attach({...reader(pending),accept:async id=>{calls++;assert.equal(id,44);return bound;}});
  await Promise.all([c.accept(),c.accept()]);
  await c.accept();
  assert.equal(calls,1);
  assert.equal(c.snapshot().data.credential,null);
  assert.equal(c.snapshot().history.length,2);
  assert.equal(c.suspend,undefined);
});
test('age and discard at exact boundaries, stale cannot accept',async()=>{
  let now=0;
  const c=connection(()=>now);
  await c.attach(reader(pending));
  now=29999;c.age();assert.equal(c.snapshot().freshness,'Current');
  now++;c.age();assert.equal(c.snapshot().freshness,'Stale');
  await c.accept();assert.equal(c.snapshot().data.invitation,'pending');
  now=120000;c.age();assert.equal(c.snapshot().data,undefined);
  assert.deepEqual(c.snapshot().history,[]);
  await c.refresh();assert.equal(c.snapshot().freshness,'Current');
  now--;c.age();assert.equal(c.snapshot().freshness,'Unavailable');
});
test('failed refresh marks stale immediately and next response restores currency',async()=>{
  let fail=false;
  const c=connection();
  await c.attach({refresh:async()=>{if(fail)throw new TypeError('offline');return active;}});
  fail=true;await c.refresh();assert.equal(c.snapshot().freshness,'Stale');
  fail=false;await c.refresh();assert.equal(c.snapshot().freshness,'Current');
  assert.equal(c.snapshot().history.length,1);
});
test('initial failure never shows a default pass',async()=>{
  const c=connection();
  await c.attach({refresh:async()=>{throw new TypeError('offline');}});
  assert.equal(c.snapshot().freshness,'Unavailable');
  assert.equal(c.snapshot().data,undefined);
});
test('late replies cannot cross profiles, leave or background',async()=>{
  let finish;
  const slow={refresh:()=>new Promise(resolve=>finish=resolve)};
  const c=connection();
  const first=c.attach(slow);await c.attach(reader(pending));
  finish(active);await first;assert.equal(c.snapshot().data,pending);
  for(const action of ['background','leave']){
    const later=c.attach(slow);c[action]();finish(active);await later;
    assert.equal(c.snapshot().data,undefined);
  }
  await c.attach(reader(active));c.background();assert.equal(c.snapshot().freshness,'Stale');
});
test('denied, malformed or regressing responses clear cached information',async()=>{
  for(const failure of [new Refused(),new SyntaxError(),{...active,id:45},
    {...active,credential:{...active.credential,revision:1}},{...active,device:null}]){
    const c=connection();let n=0;
    await c.attach({refresh:async()=>{
      if(n++===0)return {...active,credential:{...active.credential,revision:2}};
      if(failure instanceof Error)throw failure;
      return failure;
    }});
    await c.refresh();
    assert.equal(c.snapshot().paired,false);
    assert.equal(c.snapshot().data,undefined);
    assert.equal(c.snapshot().history.length,0);
  }
});
test('native rejects cleartext, scope changes and redirected responses',async()=>{
  const token='f'.repeat(48);
  for(const invalid of ['http://127.0.0.1:80','http://example.invalid','https://user@example.invalid','https://example.invalid/api'])
    assert.throws(()=>client(invalid,token));
  for(const status of [401,403,404]){
    const api=client('https://lab.invalid',token,false,async()=>new Response(null,{status}));
    await assert.rejects(api.refresh(),Refused);
  }
  const api=client('https://lab.invalid',token,false,async()=>({redirected:true}));
  await assert.rejects(api.refresh(),Refused);
});
test('later credential revisions come from the server only',async()=>{
  let value=active;
  const c=connection();
  await c.attach({refresh:async()=>value});
  for(const status of ['suspended','active','revoked']){
    value={...value,credential:{...value.credential,state:status,revision:value.credential.revision+1}};
    await c.refresh();
    assert.equal(c.snapshot().data.credential.state,status);
  }
  assert.deepEqual(c.snapshot().history.map(e=>e.change),['Revoked','Active','Suspended','Active']);
});

test('resume after a long sleep discards history before the network completes',async()=>{
  let now=0,finish;
  const c=connection(()=>now);
  let first=true;
  await c.attach({...reader(active),refresh:()=>first?(first=false,Promise.resolve(active)):new Promise(r=>finish=r)});
  c.background();
  assert.equal(c.snapshot().freshness,'Stale');
  now=121000;
  const pendingRefresh=c.refresh();
  assert.equal(c.snapshot().data,undefined);
  assert.deepEqual(c.snapshot().history,[]);
  finish({...active,credential:{...active.credential,state:'revoked',revision:2}});
  await pendingRefresh;
  assert.equal(c.snapshot().data.credential.state,'revoked');
  assert.equal(c.snapshot().freshness,'Current');
});

test('exchange invitation once and keep the session out of snapshots',async()=>{
  const seen=[];
  const api=client('https://192.168.0.195','a'.repeat(48),false,async(url,o)=>{
    seen.push(o.headers.Authorization);
    return Response.json(o.method==='POST'?{...bound,sessionProfile:'b'.repeat(48)}:active);
  });
  assert.deepEqual(await api.accept(44),bound);
  assert.deepEqual(await api.refresh(),active);
  assert.deepEqual(seen,['Bearer '+'a'.repeat(48),'Bearer '+'b'.repeat(48)]);
});
test('refuse profile injection on state reads',async()=>{
  const api=client('https://192.168.0.195','a'.repeat(48),false,
    async()=>Response.json({...bound,sessionProfile:'b'.repeat(48)}));
  await assert.rejects(api.refresh(),Refused);
});

test('server enrollment cannot fall back to a consumed invitation',async()=>{
  const api=client('https://192.168.0.195','a'.repeat(48),false,async()=>Response.json(bound));
  await assert.rejects(api.accept(44),Refused);
});
