// Optional browser lab. The launcher supplies the ephemeral tickets over stdin only.
const {chromium} = require('playwright-core');
const {createInterface}=require('node:readline');
const lines=createInterface({input:process.stdin})[Symbol.asyncIterator]();
(async()=>{
 const {host,ticket,employee}=JSON.parse((await lines.next()).value);
 const allowed=[host,employee].map(h=>{
   if(!/^127\.0\.0\.1:\d+$/.test(h)) throw Error('loopback required');
   return 'http://'+h;
 });
 const b=await chromium.launch({executablePath:process.env.M54_EDGE,headless:true,chromiumSandbox:true,
   args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 try {
   const admin=await b.newPage({viewport:{width:1440,height:1040}});
   const phone=await b.newPage({viewport:{width:390,height:844}});
   const errors=[];
   for(const [i,page] of [admin,phone].entries()){
     page.setDefaultTimeout(8000);
     await page.route('**/*',route=>route.request().url().startsWith(allowed[i]+'/')?route.continue():route.abort());
     page.on('pageerror',e=>errors.push(e.message));
     page.on('response',r=>{if(r.status()>=400)errors.push(r.status())});
   }
   const click=(page,name)=>page.getByRole('button',{name,exact:true}).first().click();
   const wait=(page,text)=>page.getByText(text,{exact:true}).first().waitFor();
   const screenshot=(page,name)=>page.screenshot({path:name+'.png',fullPage:true});
   const confirm=async()=>{
     const result=admin.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('/v1/admin/'));
     await click(admin,'Confirm');
     if(!(await result).ok()) throw Error('admin refused');
     await admin.getByRole('dialog').waitFor({state:'hidden'});
     await admin.waitForLoadState('networkidle');
   };
   await admin.goto(allowed[0]+'/lab');
   await admin.locator('input').fill(ticket);
   await click(admin,'Open Cards');
   await click(admin,'Enrollment');
   await click(admin,'Add employee');
   await admin.getByPlaceholder('Taylor').fill('Indigo');
   await confirm();
   await admin.locator('select').first().selectOption('3');
   await click(admin,'Invite employee');
   await confirm();
   await wait(admin,'pending');
   await screenshot(admin,'01-admin-invite');
   console.log('profile');
   const profile=(await lines.next()).value;
   await phone.goto(allowed[1]+'/');
   await phone.getByPlaceholder('Lab profile').fill(profile);
   await click(phone,'View invitation');
   await wait(phone,'Invitation ready');
   await screenshot(phone,'02-invitation');
   await click(phone,'Accept invitation');
   await wait(phone,'Awaiting issuance');
   await screenshot(phone,'03-accepted');
   await admin.reload();
   await click(admin,'Mobile credentials');
   await admin.locator('select').first().selectOption('3');
   await click(admin,'Issue credential');
   await confirm();
   await screenshot(admin,'04-admin-issued');
   async function current(status,name) {
     await click(phone,'Refresh status');
     await wait(phone,status);
     await wait(phone,'Fictional Indigo');
     if(/Simulation Lab|Deactivate|Reinstate|Suspend\b|Issue credential|Add employee/.test(
         await phone.locator('body').innerText()))throw Error('administration in employee client');
     await screenshot(phone,name);
   }
   await current('Active','05-active');
   for(const [action,status,name] of [['Suspend','Suspended','06-suspended'],
        ['Reinstate','Active','07-reinstated'],['Revoke','Revoked','08-revoked']]){
     await click(admin,action);
     await confirm();
     await current(status,name);
   }
   if(errors.length)throw Error(JSON.stringify(errors));
   console.log('PASS two browser contexts, invitation through revocation, no panel controls');
 } finally {await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
