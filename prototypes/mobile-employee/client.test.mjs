import test from 'node:test';
import assert from 'node:assert/strict';
import {client} from './client.ts';
const profile='a'.repeat(48);
const state={id:44,label:'Fictional River',invitation:'pending',enforcement:false,credential:null,deviceState:null};
test('native rejects cleartext and untrusted paths',()=>{
  for(const host of ['http://127.0.0.1:80','http://lab.invalid','https://lab.invalid/a','https://user@lab.invalid'])
    assert.throws(()=>client(host,profile));
  assert.throws(()=>client('http://lab.invalid',profile,true));
});
test('employee transport exposes only scoped commands',async()=>{
  const calls=[];
  const c=client('https://lab.invalid',profile,false,async(url,o)=>{
    calls.push([url,o.method]);assert.equal(o.credentials,'omit');assert.equal(o.redirect,'error');
    assert.equal(o.body,undefined);return Response.json(state);
  });
  assert.deepEqual(Object.keys(c).sort(),['accept','refresh']);
  await c.refresh();await c.accept(44);assert.throws(()=>c.accept(-1));
  assert.deepEqual(calls,[['https://lab.invalid/api/v1/me/state','GET'],
    ['https://lab.invalid/api/v1/me/enrollments/44/accept','POST']]);
});
test('reject authorization or unknown state and surface failures',async()=>{
  for (const response of [Response.json({...state,enforcement:true}),Response.json({...state,invitation:'bad'}),
    new Response(null,{status:403})]) {
    await assert.rejects(client('https://lab.invalid',profile,false,async()=>response).refresh());
  }
});
