import React, { useState } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { Diagnostics } from './src/Diagnostics';
import { Mobile } from './src/Mobile';
import { createSimulator } from './src/management';

export default function App() {
  const [management] = useState(createSimulator);
  return <SafeAreaProvider>
    <Mobile management={management} diagnostics={<Diagnostics />} />
  </SafeAreaProvider>;
}
