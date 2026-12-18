import { registerRootComponent } from 'expo';

// Defines the background location task. It must exist before anything renders, because iOS can
// deliver navigation updates as soon as the app wakes up.
import './src/background';

import App from './App';

// registerRootComponent calls AppRegistry.registerComponent('main', () => App);
// It also ensures that whether you load the app in Expo Go or in a native build,
// the environment is set up appropriately
registerRootComponent(App);
