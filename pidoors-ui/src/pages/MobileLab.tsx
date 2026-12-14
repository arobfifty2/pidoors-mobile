import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Smartphone, ShieldCheck, Users, X } from 'lucide-react';
import { api, ApiError } from '../api/client';

type Row = { id: number; revision: number; employee_id: number; state: string };
type Employee = { id: number; revision: number; label: string; enabled: number; activeCards: number };
type Data = {
  employees: Employee[];
  devices: Row[];
  credentials: (Row & { device_id: number; replaces_id: number | null; expires_at: string })[];
  enrollments: (Row & { expires_at: string })[];
  enforcement: false;
};
type Change = { title: string; path: string; revision?: number; reasons: string[];
  expiry?: boolean; destinations?: Row[]; warning?: string };
const preview = import.meta.env.MODE === 'm54';
const dateAfter = (days:number) => new Date(Date.now()+days*86400000).toISOString().slice(0,10);
const base = 'v1/admin/';
const line = 'flex flex-wrap items-center justify-between gap-3 p-4';
const caption = 'text-sm text-slate-500 dark:text-slate-400';
const badge = (state: string) => <span className={'badge ' +
  (['active','bound','accepted'].includes(state) ? 'badge-success' : 'badge-warning')}>{state}</span>;

function Confirm({ change, close, done }: {
  change: Change; close: () => void; done: (id: string, code?:string) => Promise<void>;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [retry, setRetry] = useState(false);
  const key = useRef(crypto.randomUUID());
  const sent = useRef<string | undefined>(undefined);
  useEffect(() => { ref.current?.showModal(); }, []);
  async function submit(form: HTMLFormElement) {
    // Disabled fields are omitted by FormData. A retry must reuse the frozen request.
    if (sent.current === undefined) {
      const fields = new FormData(form);
      const body: Record<string, string | number> = { reasonCode: String(fields.get('reason')) };
      if (change.path === 'employees') body.label = 'Fictional ' + String(fields.get('label')).trim();
      if (change.expiry) body.expiresAt = fields.get('date') + 'T00:00:00Z';
      if (change.destinations) {
        const device = change.destinations.find(d => d.id === Number(fields.get('device')));
        if (!device) return;
        body.deviceId = device.id;
        body.deviceRevision = device.revision;
      }
      sent.current = JSON.stringify(body);
    }
    setBusy(true);
    try {
      const headers: Record<string,string> = { 'Idempotency-Key': key.current };
      if (change.revision) headers['If-Match'] = '"' + change.revision + '"';
      const result = await api<{ invitationCode?:string; receipt: { correlation: string } }>(base + change.path,
        { method: 'POST', headers, body: sent.current });
      await done(result.receipt.correlation,result.invitationCode);
    } catch (err) {
      if (err instanceof ApiError && err.status < 500) {
        setMessage('Request declined (' + err.message + '). Close to refresh the record.');
        setRetry(false);
      } else {
        setMessage('Response unavailable. Retry the same request to retrieve its receipt.');
        setRetry(true);
      }
    } finally { setBusy(false); }
  }
  return <dialog ref={ref} aria-labelledby="confirm-title" onCancel={e => { e.preventDefault(); if (!busy) close(); }}
    className="card w-full max-w-md text-slate-900 dark:text-white backdrop:bg-slate-950/50">
    <form className="space-y-4 p-6" onSubmit={e => { e.preventDefault(); void submit(e.currentTarget); }}>
      <div className={line + ' !p-0'}><h2 id="confirm-title" className="text-lg font-semibold">{change.title}</h2>
        <button type="button" aria-label="Close" disabled={busy} onClick={close}><X size={20}/></button></div>
      {change.warning && <p role="alert" className="rounded-lg bg-amber-100 p-3 text-sm text-amber-950">{change.warning}</p>}
      <fieldset disabled={busy || !!message} className="space-y-4 text-sm">
        {change.path === 'employees' && <label className="block">Fictional name
          <input required className="input mt-1" name="label" pattern="[A-Za-z ]+" maxLength={60} placeholder="Taylor"/></label>}
        {change.destinations && <label className="block">Destination device
          <select name="device" className="input mt-1">{change.destinations.map(d =>
            <option key={d.id} value={d.id}>Device {d.id} · revision {d.revision}</option>)}</select></label>}
        {change.expiry && <label className="block">Expires at midnight UTC
          <input type="date" className="input mt-1" required name="date" min={preview?'2030-01-02':dateAfter(1)} defaultValue={preview?'2030-07-01':dateAfter(30)}/></label>}
        <label className="block">Audit reason
          <select className="input mt-1" name="reason">{change.reasons.map(r => <option key={r}>{r}</option>)}</select></label>
      </fieldset>
      <p className={caption}>Synthetic records only. No door access is granted.</p>
      {message && <p role="alert">{message}</p>}
      <div className="flex justify-end gap-2"><button className="btn btn-outline" type="button" disabled={busy} onClick={close}>Cancel</button>
        <button className="btn btn-primary" disabled={busy || (!!message && !retry)}>{retry ? 'Retry' : 'Confirm'}</button></div>
    </form>
  </dialog>;
}

type AuditEvent = {
  event_id:string; occurred_at:string; subject_kind:string; subject_id:number;
  action_name:string; before_state:string|null; after_state:string; revision:number;
  actor_kind:string|null; actor_id:number|null; reason_code:string; correlation_id:string;
};
type AuditPage = { employeeId:number; events:AuditEvent[]; before:string|null };

function History({employee,receipt}:{employee:Employee; receipt:string}) {
  const [open,setOpen]=useState(false);
  const [pages,setPages]=useState<string[]>([]);
  const cursor=pages[pages.length-1];
  const history=useQuery({
    queryKey:['employee-history',employee.id,cursor,receipt],
    enabled:open, retry:false, gcTime:0, refetchOnWindowFocus:false,
    queryFn:async({signal})=>{
      const page=await api<AuditPage>(base+'employees/'+employee.id+'/events'+
        (cursor?'/before/'+cursor:''),{signal});
      if (page.employeeId!==employee.id) throw Error('Invalid employee');
      return page;
    }
  });
  const next=history.data?.before;
  return <section className="card divide-y divide-slate-200 dark:divide-slate-700">
    <div className={line}>
      <button className="btn btn-outline" aria-expanded={open} onClick={()=>setOpen(!open)}>
        {open?'Hide':'Show'} lifecycle history
      </button>
      {open && <button className="btn btn-ghost" onClick={()=>{if(cursor)setPages([]);else void history.refetch();}}>Refresh latest</button>}
    </div>
    {open && <>
      <p className={'p-4 '+caption}>{employee.label} · Employee #{employee.id} · Mobile lifecycle only · UTC</p>
      {history.isError ? <p className="p-4" role="alert">History unavailable. Refresh to retry.</p> :
        !history.data ? <p className="p-4" role="status">Loading history…</p> :
        !history.data.events.length ? <p className="p-4">No recorded lifecycle events.</p> :
        history.data.events.map(event=><article key={event.event_id} className="p-4 space-y-1">
          <div className="flex flex-wrap justify-between gap-2">
            <strong>{event.subject_kind} #{event.subject_id} · {event.action_name} · Revision {event.revision}</strong>
            <span className={caption}>{event.occurred_at} UTC</span>
          </div>
          <p>{event.before_state ?? '—'} → {event.after_state}</p>
          <p className={caption}>Actor · {event.actor_kind ?? 'Not recorded'}{event.actor_id!=null?' #'+event.actor_id:''} · Reason · {event.reason_code}</p>
          <p className={caption+' break-all'}>Correlation · {event.correlation_id}</p>
        </article>)}
      <div className={line}>
        <button className="btn btn-outline" disabled={!cursor} onClick={()=>setPages(p=>p.slice(0,-1))}>Newer</button>
        <span className={caption}>Page {pages.length+1}</span>
        <button className="btn btn-outline" disabled={!next || history.isError} onClick={()=>next&&setPages(p=>[...p,next])}>Older</button>
      </div>
    </>}
  </section>;
}

export default function MobileLab({ enrollment }: { enrollment: boolean }) {
  const [selected, select] = useState(0);
  const [change, setChange] = useState<Change>();
  const [code,setCode] = useState('');
  useEffect(()=>{
    if (!code) return;
    const dismiss = () => setCode('');
    const timer = window.setTimeout(dismiss, 120000);
    document.addEventListener('visibilitychange',dismiss);
    return ()=>{window.clearTimeout(timer);document.removeEventListener('visibilitychange',dismiss);};
  },[code]);
  const [receipt, setReceipt] = useState('');
  const query = useQuery({ queryKey:['m54','employees'], queryFn:() => api<Data>(base+'employees'), retry:false, refetchInterval:preview?false:15000 });
  const data = query.data;
  if (query.isError || (data && data.enforcement !== false)) return <p role="alert">Lab unavailable.
    <button className="btn btn-outline" onClick={() => query.refetch()}>Refresh</button></p>;
  if (!data) return <p>Loading employees…</p>;
  const person = data.employees.find(e => e.id === selected) ?? data.employees[0];
  const mine = (row:Row) => row.employee_id === person?.id;
  const devices = data.devices.filter(mine);
  const credentials = data.credentials.filter(mine);
  const invites = data.enrollments.filter(mine);
  const available = devices.filter(d => d.state==='bound' && !credentials.some(c =>
    c.device_id===d.id && ['active','suspended'].includes(c.state)));
  const action = (title:string, details:Omit<Change,'title'>, danger=false) =>
    <button className={'btn btn-sm ' + (danger ? 'btn-ghost !text-red-600 dark:!text-red-300' : 'btn-outline')}
      onClick={() => setChange({title,...details})}>{title}</button>;
  const warning = person?.activeCards ? (person.activeCards === 1 ? '1 physical card remains active.' : person.activeCards + ' physical cards remain active.') + ' Review physical access separately.' : '';
  return <div className="space-y-4 text-slate-900 dark:text-slate-100">
    <div className="card">
      <div className={line}>
        <div className="flex items-center gap-3"><Users className="text-teal-600 dark:text-teal-300"/>
          <label className="text-sm">Employee
            <select className="input mt-1 max-w-[14rem]" value={person?.id ?? ''} onChange={e => { select(Number(e.target.value)); setReceipt(''); setCode(''); }}>
              {data.employees.map(e => <option key={e.id} value={e.id}>{e.label} · #{e.id}</option>)}</select></label>
          {person && badge(person.enabled ? 'enabled':'disabled')}</div>
        <div className="flex flex-wrap gap-2">
          {action('Add employee',{path:'employees',reasons:['onboarding']})}
          {person && (person.enabled ? action('Deactivate',{path:'employees/'+person.id+'/deactivate',
            revision:person.revision,reasons:['offboarding'],warning:'Cancel pending invitations and retire all mobile devices and credentials. '+warning},true)
            : action('Reactivate',{path:'employees/'+person.id+'/reactivate',revision:person.revision,reasons:['return'],
              warning:'Only new enrollment is enabled. Retired devices and credentials stay retired.'}))}
        </div>
      </div>
      {warning && <div className="bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-100">
        <b>Offboarding reminder</b> · {warning}</div>}
    </div>
    {code && <section className="card p-4 space-y-2">
      <b>One-time invitation · valid for 15 minutes</b>
      <p>Hand this code privately to the fictional employee. It disappears in two minutes or when leaving this page.</p>
      <code className="block select-all break-all">{code}</code>
      <button type="button" className="btn btn-outline" onClick={()=>setCode('')}>Dismiss</button>
    </section>}
    {receipt && <p role="status" className={caption}>Operation receipt {receipt.slice(0,10)} · Historical record only. No authorization.</p>}
    {person && (enrollment ? <article className="card divide-y divide-slate-200 dark:divide-slate-700">
      <div className={line}><h2 className="font-semibold">Enrollment invitations</h2>
        {!!person.enabled && !invites.some(i=>i.state==='pending') && action('Invite employee',{
          path:'employees/'+person.id+'/enrollments',revision:person.revision,expiry:preview,reasons:['onboarding','replacement']})}</div>
      {!invites.length && <p className="p-4">No invitations yet.</p>}
      {invites.map(i=><div className={line} key={i.id}><div>Invitation {i.id} {badge(i.state)}
        <p className={caption}>Expires {i.expires_at} UTC</p></div>
        {i.state==='pending' && action('Cancel invitation',{path:'enrollments/'+i.id+'/cancel',revision:i.revision,reasons:['withdrawn']},true)}</div>)}
    </article> : <>
      <article className="card divide-y divide-slate-200 dark:divide-slate-700">
        <h2 className="flex items-center gap-2 p-4 font-semibold"><Smartphone size={19}/> Devices</h2>
        {!devices.length && <p className="p-4">No bound devices. Start in Enrollment.</p>}
        {devices.map(d=><div className={line} key={d.id}>
          <div>Device {d.id} {badge(d.state)}</div><div className="flex flex-wrap gap-2">
          {!!person.enabled && available.includes(d) && action('Issue credential',{path:'devices/'+d.id+'/credentials',revision:d.revision,expiry:true,reasons:['onboarding']})}
          {d.state==='bound' && action('Revoke device',{path:'devices/'+d.id+'/revoke',revision:d.revision,reasons:['lost','retired'],
            warning:'Device '+d.id+' and its live credentials will be retired permanently.'},true)}</div></div>)}
      </article>
      <article className="card divide-y divide-slate-200 dark:divide-slate-700">
        <h2 className="flex items-center gap-2 p-4 font-semibold"><ShieldCheck size={19}/> Mobile credentials</h2>
        {!credentials.length && <p className="p-4">No mobile credentials.</p>}
        {credentials.map(c=>{
          const path='credentials/'+c.id+'/';
          const revision=c.revision;
          const active=c.state==='active';
          return <div className={line} key={c.id}>
            <div><strong className="block">{person.label} · Employee #{c.employee_id}</strong>Credential {c.id} {badge(c.state)}
              <p className={caption}>Device {c.device_id} · Expires {c.expires_at.slice(0,10)}{c.replaces_id && ' · Replaces '+c.replaces_id}</p></div>
            {!!person.enabled && <div className="flex flex-wrap gap-2">
              {active && action('Suspend',{path:path+'suspend',revision,reasons:['review','lost']})}
              {c.state==='suspended' && action('Reinstate',{path:path+'reinstate',revision,reasons:['reviewed']})}
              {(active || c.state==='suspended') && action('Revoke',{path:path+'revoke',revision,reasons:['retired','lost'],warning:'Credential '+c.id+' will remain retired.'},true)}
              {['expired','revoked'].includes(c.state) && available.length>0 && !credentials.some(other=>other.replaces_id===c.id) &&
                action('Replace',{path:path+'reissue',revision,reasons:['replacement'],expiry:true,destinations:available,
                  warning:'Creates a new credential. The previous credential stays retired. Review permissions separately.'})}
            </div>}
          </div>})}
      </article>
    </>)}
    {!preview && person && <History key={person.id+'-'+receipt} employee={person} receipt={receipt}/>}
    <p className={caption}>{preview?'Lab clock · 1 January 2030 UTC · No invitations are sent.':'Synthetic only · No door access. If a code is lost, cancel and invite again. Refresh after acceptance.'}</p>
    {change && <Confirm change={change} close={()=>{setChange(undefined); void query.refetch();}}
      done={async (id,token)=>{setCode(token??''); setReceipt(id); setChange(undefined); await query.refetch();}}/>}
  </div>;
}
