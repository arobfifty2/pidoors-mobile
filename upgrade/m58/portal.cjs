// Test the normal compiled SPA with browser-only replies. No listener or server.
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const path=require('node:path');
const dist=path.resolve(__dirname,'../../pidoors-ui/dist');
const url='http://127.0.0.1:51917';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.M54_EDGE,headless:true,chromiumSandbox:true,
 args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 const page=await b.newPage({viewport:{width:1440,height:1020}});
 const errors=[];
 await page.route('**/*',route=>{
   const u=new URL(route.request().url());
   if (u.origin!==url) return route.abort();
   if (u.pathname==='/cards') return route.fulfill({path:path.join(dist,'index.html')});
   if (/^\/assets\/[\w.-]+$/.test(u.pathname)) return route.fulfill({path:path.join(dist,u.pathname)});
   const employees=[1,2].map(id=>({id,enabled:1,label:'Fictional Indigo',activeCards:0,revision:1}));
   const responses={
     '/api/auth/me':{user:{id:7,username:'Operator',isAdmin:true,email:'test@example.invalid'}},
     '/api/auth/csrf':{token:'synthetic'},
     '/api/cards':{cards:[]},'/api/groups':{groups:[]},'/api/schedules':{schedules:[]},
     '/api/v1/admin/capabilities':{enabled:true},
     '/api/v1/admin/employees':{employees,credentials:employees.map(e=>({id:70+e.id,device_id:e.id,
       employee_id:e.id,state:'revoked',revision:4,expires_at:'2032-01-01'})),devices:[],enrollments:[],enforcement:false}
   };
   const m=u.pathname.match(/^\/api\/v1\/admin\/employees\/(1|2)\/events(\/before\/9)?$/);
   if (m) {
     const id=Number(m[1]);
     return route.fulfill({json:{employeeId:id,before:m[2]?null:'9',events:[{event_id:m[2]?'8':'9',
       occurred_at:'2026-12-14 15:00:00',subject_kind:'credential',subject_id:id+70,
       action_name:m[2]?'issue':'revoke',before_state:m[2]?null:'active',after_state:m[2]?'active':'revoked',
       actor_kind:null,actor_id:null,revision:m[2]?1:4,reason_code:'review',correlation_id:'ref-'+id}]}});
   }
   return route.fulfill({json:responses[u.pathname]??{}});
 });
 page.setDefaultTimeout(5000);
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(r.status()>=400)errors.push([r.url(),r.status()])});
 const btn=name=>page.getByRole('button',{name,exact:true}).first();
 const click=name=>btn(name).click();
 const wait=txt=>page.getByText(txt,{exact:false}).first().waitFor();
 try {
 await page.goto(url+'/cards');
 await wait('Physical cards');
 // Exercise the actual physical UI with a browser-local API double.
 let cards=[]; const writes=[];
 await page.route(url+'/api/cards**',async route=>{
   const r=route.request(), method=r.method(), path=decodeURIComponent(new URL(r.url()).pathname);
   if(method==='GET') return route.fulfill({json:{cards}});
   const data=r.postDataJSON?.bind(r);
   writes.push([method,path]);
   if(method==='POST') cards=[{...data(),id:799,card_id:null}];
   if(method==='PUT') cards=[{...data(),id:799,card_id:'FAKE-TEST'}];
   if(method==='DELETE') cards=[];
   await route.fulfill({json:{ok:true}});
 });
 await click('Add Card');
 const form=page.locator('form');
 await form.locator('input').nth(0).fill('88001');
 await form.locator('input').nth(1).fill('12');
 await form.locator('input').nth(2).fill('Fictional');
 await form.getByRole('button',{name:'Add Card'}).click();
 await wait('88001');
 const search=page.getByPlaceholder('Search cards...');
 await search.fill('not-present');await page.getByRole('cell',{name:'88001'}).waitFor({state:'hidden'});
 await search.fill('88001');await page.getByTitle('Edit',{exact:true}).first().click();
 await form.locator('input').nth(2).fill('Revised');
 await click('Save Changes');await wait('Revised');
 await page.getByTitle('Delete',{exact:true}).first().click();
 await page.locator('button.btn-danger').last().click();
 await page.getByRole('cell',{name:'88001'}).waitFor({state:'hidden'});
 if(JSON.stringify(writes)!==JSON.stringify([['POST','/api/cards'],['PUT','/api/cards/id:799'],['DELETE','/api/cards/FAKE-TEST']]))throw Error(JSON.stringify(writes));
 console.log('PASS physical UI CRUD, search, unscanned and scanned keys with mocked writes');

 await click('Mobile credentials');
 await wait('Fictional Indigo · Employee #1');
 await click('Show lifecycle history');
 await wait('Revision 4');await wait('Not recorded');await wait('ref-1');
 await click('Older');await wait('Revision 1');await click('Newer');await wait('Revision 4');
 await page.locator('select').first().selectOption('2');
 await wait('Fictional Indigo · Employee #2');
 await click('Show lifecycle history');await wait('ref-2');
 if(await page.getByText('ref-1',{exact:false}).count()||errors.length)throw Error('Unexpected history or errors '+errors);
 console.log('PASS employee identity, unknown actor, history pagination and selection isolation');
 }catch(e){console.error((await page.locator('body').innerText()).slice(-470));throw e}
 finally{await b.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
