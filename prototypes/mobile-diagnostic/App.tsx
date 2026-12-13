import React, { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { NativeAdapter } from './src/native';
import { Session } from './src/session';
import { Dashboard } from './src/Dashboard';

import { Mobile } from './src/Mobile';
import { createSimulator } from './src/management';

export default function App() {
  const [management] = useState(createSimulator);
  return <SafeAreaProvider>
    <Mobile management={management} diagnostics={<Diagnostics />} />
  </SafeAreaProvider>;
}

function Diagnostics() {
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
