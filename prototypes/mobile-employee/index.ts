import { registerRootComponent } from 'expo';
import React from 'react';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import Employee from './Employee';

// The lab origin is build-time configuration, never an employee input.
function App() {
  const app = React.createElement(Employee,{origin: process.env.EXPO_PUBLIC_LAB_ORIGIN ?? ''});
  return React.createElement(SafeAreaProvider,{},React.createElement(SafeAreaView,{style:{flex:1}},app));
}
registerRootComponent(App);
