import { fetch as nativeFetch } from 'expo/fetch';
import React from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { Connected } from './src/Connected';
import { Diagnostics } from './src/Diagnostics';

export default function EmployeeApp() {
  return <SafeAreaProvider>
    <Connected transport={nativeFetch} origin={process.env.EXPO_PUBLIC_LAB_ORIGIN ?? ''} diagnostics={<Diagnostics/>}/>
  </SafeAreaProvider>;
}
