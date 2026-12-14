import { Refused, type State } from './client.ts';

export type Freshness = 'Current' | 'Stale' | 'Unavailable';
export type Update = { at: number; change: string; fingerprint: string };
export type Snapshot = {
  data?: State; at?: number; busy: boolean; freshness: Freshness; notice: string;
  history: Update[]; paired: boolean;
};
export type Reader = { refresh(): Promise<State>; accept(id:number): Promise<State> };

function empty(): Snapshot {
  return {busy:false, paired:false, freshness:'Unavailable', notice:'Connect a lab profile.',history:[]};
}

export function describe(data: State) {
  if (data.deviceState === 'revoked') return 'Device revoked';
  const card = data.credential;
  if (card) return card.state[0].toUpperCase() + card.state.slice(1);
  return {pending:'Invitation ready', accepted:'Awaiting issuance',
    canceled:'Invitation canceled', expired:'Invitation expired'}[data.invitation];
}

// No disk cache, grant evaluator, simulator or Bluetooth dependency.
export function connection(clock:()=>number = Date.now) {
  let state = empty();
  let api: Reader | undefined;
  let epoch = 0;
  const listeners = new Set<()=>void>();
  function publish(next: Snapshot) {
    state=next;
    listeners.forEach(fn=>fn());
  }
  function clear(notice = 'Connect a lab profile.') {
    epoch++;
    api=undefined;
    publish({...empty(),notice});
  }
  function age(force = false) {
    if (!state.data || state.at === undefined) return;
    const elapsed = clock()-state.at;
    if (elapsed < 0 || elapsed >= 120000) {
      publish({...state, freshness:'Unavailable', data:undefined, at:undefined,
        history:[],notice:'No recent status. Refresh to reconnect.'});
    } else if ((force || elapsed >= 30000) && state.freshness==='Current') {
      publish({...state, freshness:'Stale',notice:'Last known information only. Refresh required.'});
    }
  }
  async function sync(accept = false) {
    age();
    if (!api || state.busy) return;
    const current = state.data;
    if (accept && (state.freshness!=='Current' || current?.invitation!=='pending')) return;
    const request = ++epoch;
    publish({...state,busy:true});
    try {
      const data = await (accept && current ? api.accept(current.id) : api.refresh());
      if (request!==epoch) return;
      const card = data.credential;
      if ((current && current.id!==data.id) || !data.label.trim() ||
          (data.invitation==='accepted' ? !Number.isSafeInteger(data.device) || !data.deviceState :
            !!card || data.device!==null || data.deviceState!==null) ||
          (card && (!Number.isSafeInteger(card.revision) || card.revision<1 || typeof card.expires!=='string')) ||
          (card && current?.credential?.id===card.id && card.revision<current.credential.revision)) {
        throw new Refused('Invalid snapshot');
      }
      const at=clock();
      const event = {at, change:describe(data),fingerprint:JSON.stringify([
        data.id,data.invitation,data.deviceState,card?.id,card?.revision,card?.state])};
      const history = state.history[0]?.fingerprint===event.fingerprint ? state.history :
        [event,...state.history].slice(0,20);
      publish({data,at,history,paired:true,busy:false,freshness:'Current',notice:'Synced with the lab server.'});
    } catch (error) {
      if (request!==epoch) return;
      if (error instanceof Refused || error instanceof SyntaxError) {
        clear('Profile unavailable. Reconnect with a valid lab profile.');
        return;
      }
      age(true);
      publish({...state,busy:false,notice:state.data ? 'Refresh failed. Last known information only.' :
        'Cannot reach the lab. Check the connection and retry.'});
    }
  }
  return {
    snapshot:()=>state,
    subscribe(fn:()=>void) { listeners.add(fn); return ()=>{listeners.delete(fn);}; },
    attach(reader:Reader) {
      clear();
      api=reader;
      publish({...state,paired:true,notice:'Connecting to the lab…'});
      return sync();
    },
    leave:()=>clear(),
    background() {
      epoch++;
      age(true);
      if (state.busy) publish({...state,busy:false});
    },
    age:()=>age(),
    refresh:()=>sync(),
    accept:()=>sync(true),
  };
}
