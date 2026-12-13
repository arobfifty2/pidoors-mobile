// Fixture-only read model. No transport, native SDK, authorization or actuator.
export type Credential = Readonly<{
  holder: string; organization: string; group: string; status: 'Active' | 'Suspended';
}>;
export type Door = Readonly<{ id: string; name: string; location: string; zone: string }>;
export type Outcome = 'Granted' | 'Denied';
export type Entry = Readonly<{
  id: string; doorId: string; time: string; outcome: Outcome; reason: string;
}>;
export type Management = {
  credential(): Credential;
  doors(): readonly Door[];
  history(outcome?: Outcome): readonly Entry[];
};

export function createSimulator(): Management {
  const pass: Credential = { holder: 'Alex Morgan', organization: 'Harbor Studio', group: 'Team members', status: 'Active' };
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
    credential: () => ({ ...pass }),
    doors: () => doors.map(d => ({ ...d })),
    history: outcome => history.filter(e => !outcome || e.outcome === outcome).map(e => ({ ...e })),
  };
}
