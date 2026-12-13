import React, { useEffect, useState } from 'react';
import { AppState, StatusBar } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { NativeAdapter } from './src/native';
import { Session } from './src/session';
import { Dashboard } from './src/Dashboard';

export default function App() {
  const [adapter] = useState(() => new NativeAdapter());
  const [session] = useState(() => new Session(adapter));
  useEffect(() => {
    const sub = AppState.addEventListener('change', state => {
      if (state === 'background') session.reset();
    });
    return () => { sub.remove(); session.reset(); adapter.dispose(); };
  }, [adapter, session]);
  return <SafeAreaProvider>
    <StatusBar barStyle="dark-content" />
    <SafeAreaView style={{ flex: 1, backgroundColor: '#F3F6FA' }}>
      <Dashboard session={session} />
    </SafeAreaView>
  </SafeAreaProvider>;
}
