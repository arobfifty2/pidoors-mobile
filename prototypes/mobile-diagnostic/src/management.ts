// Local fixtures only. Days are integers, independent of device time and time zones.
export type Profile = Readonly<{ holder: string; organization: string; group: string }>;
export type Invitation = Profile & Readonly<{ id: string; expires: number }>;
export type Credential = Profile & Readonly<{
  serial: number; issued: number; expires: number; status: 'Active';
}>;
export type Enrollment = Readonly<{
  day: number; pending: Invitation | null; current: Credential | null;
}>;
export interface EnrollmentService {
  invitations(): readonly Invitation[];
  begin(id: string): void;
  cancel(): void;
  issue(): void;
}
export interface SimulationClock {
  advance(days: number): void;
}
export interface Simulation extends EnrollmentService, SimulationClock {
  snapshot(): Enrollment;
  subscribe(listener: () => void): () => void;
  reset(): void;
  loadDemo(): void;
}
const organization = 'Harbor Studio';
const invitations: Invitation[] = [
  { id: 'team', holder: 'Alex Morgan', organization, group: 'Team members', expires: 31 },
  { id: 'research', holder: 'Jordan Lee', organization, group: 'Research staff', expires: 15 },
  { id: 'contract', holder: 'Casey Taylor', organization, group: 'Contractors', expires: 8 },
  { id: 'visit', holder: 'Morgan Ellis', organization, group: 'Visitors', expires: 1 },
];
function createEnrollment(): Simulation {
  const listeners = new Set<() => void>();
  let state: Enrollment = Object.freeze({ day: 1, pending: null, current: null });
  function update(next: Enrollment) {
    state = Object.freeze(next);
    listeners.forEach(listener => listener());
  }
  function issue() {
    const { pending, day } = state;
    if (!pending || day >= pending.expires) throw new Error('Select a valid invitation.');
    const { holder, group, organization } = pending;
    const current: Credential = Object.freeze({
      holder, group, organization, serial: 1, issued: day, expires: day + 30, status: 'Active',
    });
    update({ day, pending: null, current });
  }
  function begin(id: string) {
    if (state.current || state.pending) throw new Error('Enrollment already started.');
    const invite = invitations.find(i => i.id === id);
    if (!invite || state.day >= invite.expires) throw new Error('Invitation unavailable.');
    update({ ...state, pending: Object.freeze({ ...invite }) });
  }
  function reset() {
    update({ day: 1, pending: null, current: null });
  }
  function loadDemo() {
    reset();
    begin('team');
    issue();
  }
  loadDemo();
  return {
    snapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    invitations: () => invitations.map(i => ({ ...i })),
    begin, issue, reset, loadDemo,
    cancel() {
      if (!state.pending) throw new Error('No pending invitation.');
      update({ ...state, pending: null });
    },
    advance(days) {
      if (!Number.isSafeInteger(days) || days <= 0 || state.day + days > 100000)
        throw new Error('Choose a valid simulation interval.');
      if (state.current) throw new Error('Reset before testing invitation expiry.');
      update({ ...state, day: state.day + days });
    },
  };
}

export type Door = Readonly<{ id: string; name: string; location: string; zone: string }>;
export type Outcome = 'Granted' | 'Denied';
export type Entry = Readonly<{
  id: string; doorId: string; time: string; outcome: Outcome; reason: string;
}>;
export type Management = {
  simulation: Simulation;
  credential(): Credential | null;
  doors(): readonly Door[];
  history(outcome?: Outcome): readonly Entry[];
};

export function createSimulator(): Management {
  const simulation = createEnrollment();
  const doors: Door[] = [
    { id: 'lobby', name: 'Main entrance', location: 'Ground floor', zone: 'Common areas' },
    { id: 'studio', name: 'Design studio', location: 'Level 2', zone: 'Team members' },
    { id: 'lab', name: 'Research lab', location: 'Level 3', zone: 'Research staff' },
  ];
  const history: Entry[] = [
    { id: 'a', doorId: 'studio', time: '14:32', outcome: 'Granted', reason: 'Team member' },
    { id: 'b', doorId: 'lab', time: '13:15', outcome: 'Denied', reason: 'Research staff only' },
    { id: 'c', doorId: 'lobby', time: '12:48', outcome: 'Granted', reason: 'Common area' },
    { id: 'd', doorId: 'studio', time: '09:08', outcome: 'Granted', reason: 'Team member' },
    { id: 'e', doorId: 'lobby', time: '08:56', outcome: 'Granted', reason: 'Common area' },
  ];
  return {
    simulation,
    credential() {
      const { current } = simulation.snapshot();
      return current && { ...current };
    },
    doors: () => doors.map(d => ({ ...d })),
    history: outcome => history.filter(e => !outcome || e.outcome === outcome).map(e => ({ ...e })),
  };
}
