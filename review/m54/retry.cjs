const {chromium}=require('playwright-core');
const fs=require('node:fs');
const {host,ticket}=JSON.parse(fs.readFileSync(0,'utf8'));
if(!/^127\.0\.0\.1:\d+$/.test(host)) throw Error('Loopback required');
const url='http://'+host;
(async()=>{
 const b=await chromium.launch({executablePath:process.env.M54_EDGE,headless:true,chromiumSandbox:true,
 args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 const page=await b.newPage({viewport:{width:1440,height:1020}});
 const errors=[];
 await page.route('**/*',route=>route.request().url().startsWith(url+'/')?route.continue():route.abort());
 page.setDefaultTimeout(5000);
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(r.status()>=400)errors.push([r.url(),r.status()])});
 const btn=name=>page.getByRole('button',{name,exact:true}).first();
 const click=name=>btn(name).click();
 const shot=async(name)=>{await page.screenshot({path:name+'.png',fullPage:true})};
 const wait=txt=>page.getByText(txt,{exact:false}).first().waitFor();
 const confirm=async()=>{const response=page.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('/v1/admin/'));
 await click('Confirm'); if(!(await response).ok())throw Error('API failure');
 await page.getByRole('dialog').waitFor({state:'hidden'}); await page.waitForLoadState('networkidle');};
 try {
 await page.goto(url+'/lab');
 await page.locator('input').fill(ticket);
 await click('Open Cards');
 await wait('F1');
 await page.getByTitle('Switch to light mode').click();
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
 await click('Mobile credentials');await wait('Device 53');
 await click('Revoke');await confirm();
 await click('Replace');await page.getByLabel('Destination device').selectOption('53');
 const sent=[],receipts=[];
 await page.route(url+'/api/v1/admin/credentials/61/reissue',async route=>{
   const req=route.request(), headers=req.headers();
   sent.push([req.postData(),headers['idempotency-key'],headers['if-match']]);
   const response=await route.fetch();
   if(!response.ok())throw Error('reissue failed');
   receipts.push((await response.json()).receipt);
   if(sent.length===1)return route.abort('failed');
   return route.fulfill({response});
 });
 await click('Confirm'); await btn('Retry').waitFor();
 if(!await page.getByLabel('Destination device').isDisabled())throw Error('destination still editable');
 await click('Retry');await wait('Replaces 61');
 if(sent.length!==2||!sent[0][1]||JSON.stringify(sent[0])!==JSON.stringify(sent[1])||
    JSON.stringify(receipts[0])!==JSON.stringify(receipts[1])||await page.getByText('Replaces 61',{exact:false}).count()!==1||errors.length)throw Error('retry mismatch');
 console.log('PASS dropped committed response, disabled destination, identical body, key, If-Match, receipt and one successor');
 }catch(e){console.log(errors,(await page.locator('body').innerText()).slice(0,550));throw e}finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
