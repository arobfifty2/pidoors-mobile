import { registerRootComponent } from 'expo';
import App from './App';
if (!__DEV__) throw new Error('The simulator is development only.');
registerRootComponent(App);
