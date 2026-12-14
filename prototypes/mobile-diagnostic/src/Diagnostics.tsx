import React, { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { NativeAdapter } from './native';
import { Session } from './session';
import { Dashboard } from './Dashboard';

export function Diagnostics() {
  const [adapter] = useState(() => new NativeAdapter());
  const [session] = useState(() => new Session(adapter));
  useEffect(() => {
    const sub = AppState.addEventListener('change', state => {
      if (state === 'background') session.reset();
    });
    return () => { sub.remove(); session.reset(); adapter.dispose(); };
  }, [adapter, session]);
  return <Dashboard session={session} />;
}
