export type State = {
  id: number; label: string; invitation: 'pending'|'accepted'|'expired'|'canceled'; deadline: string;
  device: number | null; deviceState: 'bound'|'revoked'|null; enforcement: false;
  credential: null | { id: number; state: 'active'|'suspended'|'expired'|'revoked'; revision: number; expires: string };
};

export class Refused extends Error {}

export function client(origin: string, profile: string, preview = false, transport = fetch) {
  // Native entry never opts into the browser-only loopback exception.
  if (!(preview && /^http:\/\/127\.0\.0\.1:\d+$/.test(origin)) &&
      !/^https:\/\/[a-zA-Z0-9.-]+(:[0-9]+)?$/.test(origin)) throw Error('A verified HTTPS lab endpoint is required.');
  if (!/^[a-f0-9]{48}$/.test(profile)) throw Error('Enter the profile from the lab console.');
  async function request(path: string, method: 'GET'|'POST'): Promise<State> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await transport(origin + '/api/v1/me/' + path, {
        method, headers: { Authorization: 'Bearer ' + profile },
        credentials: 'omit', redirect: 'error', signal: controller.signal,
      });
      if (response.redirected || [401,403,404].includes(response.status)) {
        throw new Refused('Profile no longer available.');
      }
      if (!response.ok) throw Error(response.status === 409
        ? 'Invitation changed. Refresh to check its status.' : 'Profile unavailable. Check the lab session.');
      const {sessionProfile, ...s}: State & {sessionProfile?:string} = await response.json();
      if (!Number.isSafeInteger(s.id) || s.enforcement !== false || typeof s.label !== 'string' ||
          !['pending','accepted','expired','canceled'].includes(s.invitation) ||
          ![null,'bound','revoked'].includes(s.deviceState) ||
          (s.credential !== null && (!Number.isInteger(s.credential?.id) ||
            !['active','suspended','expired','revoked'].includes(s.credential.state)))) {
        throw new Refused('Unexpected lab response.');
      }
      if (method === 'POST' && origin === 'https://192.168.0.195' && sessionProfile === undefined) {
        throw new Refused('Missing enrollment session.');
      }
      if (sessionProfile !== undefined) {
        if (method !== 'POST' || s.invitation !== 'accepted' || s.id < 1 ||
            path !== 'enrollments/'+s.id+'/accept' || typeof sessionProfile !== 'string' ||
            !/^[a-f0-9]{48}$/.test(sessionProfile) || sessionProfile===profile) {
          throw new Refused('Invalid enrollment response.');
        }
        profile = sessionProfile;
      }
      return s;
    } finally { clearTimeout(timer); }
  }
  return {
    refresh: () => request('state','GET'),
    accept: (id: number) => {
      if (!Number.isSafeInteger(id) || id < 1) throw Error('Invalid invitation.');
      return request('enrollments/' + id + '/accept','POST');
    },
  };
}
