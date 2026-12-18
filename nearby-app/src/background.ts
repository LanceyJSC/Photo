/**
 * Keeps navigation going when the phone is locked or you switch apps.
 *
 * While navigating we ask iOS (or an Android foreground service) for location updates through a
 * background task instead of a normal foreground watch. iOS keeps the app running and shows the
 * blue location pill; the updates arrive here and are passed on to whoever is listening (the
 * navigation screen), so turn prompts, re-routing and arrival keep working with the screen off.
 *
 * This file must be imported before the app renders: iOS can deliver updates the moment the app
 * starts, and the task has to be defined by then.
 */
import { AppState, Platform } from 'react-native';
import * as Location from 'expo-location';
import * as TaskManager from 'expo-task-manager';
import * as Notifications from 'expo-notifications';
import { AndroidImportance } from 'expo-notifications';
import * as Speech from 'expo-speech';
import Constants, { ExecutionEnvironment } from 'expo-constants';

export const NAV_TASK = 'nearby-navigation-location';

export type BgFix = {
  latitude: number;
  longitude: number;
  accuracy: number;
  heading: number | null;
  speed: number | null;
  time: number;
};

type Listener = (fix: BgFix) => void;
const listeners = new Set<Listener>();

TaskManager.defineTask<{ locations: Location.LocationObject[] }>(NAV_TASK, async ({ data, error }) => {
  if (error || !data?.locations?.length) return;
  // Several fixes can arrive at once after a pause; the newest is what matters.
  const p = data.locations[data.locations.length - 1];
  const fix: BgFix = {
    latitude: p.coords.latitude,
    longitude: p.coords.longitude,
    accuracy: p.coords.accuracy ?? 50,
    heading: p.coords.heading ?? null,
    speed: p.coords.speed ?? null,
    time: p.timestamp,
  };
  listeners.forEach((l) => l(fix));
});

export function onBackgroundFix(l: Listener): () => void {
  listeners.add(l);
  return () => listeners.delete(l);
}

/**
 * Expo Go can't run location in the background (it isn't built with the background location
 * mode); an installed build of this app can.
 */
export const isExpoGo = Constants.executionEnvironment === ExecutionEnvironment.StoreClient;

/**
 * Start background updates for a navigation session. Resolves to false if the platform or build
 * can't do it, in which case the caller keeps using the normal foreground watch.
 */
export async function startBackgroundNavigation(destination: string, drive: boolean): Promise<boolean> {
  if (isExpoGo || Platform.OS === 'web') return false;
  try {
    if (!(await TaskManager.isAvailableAsync())) return false;
    await stopBackgroundNavigation();
    await Location.startLocationUpdatesAsync(NAV_TASK, {
      accuracy: Location.Accuracy.BestForNavigation,
      distanceInterval: 3,
      timeInterval: 1000,
      activityType: drive ? Location.ActivityType.AutomotiveNavigation : Location.ActivityType.OtherNavigation,
      pausesUpdatesAutomatically: false,
      showsBackgroundLocationIndicator: true,
      // Android: a foreground service with an ongoing notification is how Android allows this.
      foregroundService: {
        notificationTitle: `Navigating to ${destination}`,
        notificationBody: 'Nearby is guiding you. Open the app to see the route.',
        notificationColor: '#0E7A57',
        killServiceOnDestroy: true,
      },
    });
    return true;
  } catch {
    return false;
  }
}

export async function stopBackgroundNavigation(): Promise<void> {
  try {
    if (await Location.hasStartedLocationUpdatesAsync(NAV_TASK)) await Location.stopLocationUpdatesAsync(NAV_TASK);
  } catch {
    // not running
  }
}

// ------------------------------------------------------------------ lock-screen turn alerts

const TURN_ID = 'nearby-turn';
let notificationsReady: Promise<boolean> | null = null;

// While the app is on screen the banner and voice already say everything; don't double up.
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: false,
    shouldShowList: false,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});

/** Ask (once) to show turn alerts on the lock screen. Called when navigation starts. */
export function prepareTurnAlerts(): Promise<boolean> {
  if (!notificationsReady) {
    notificationsReady = (async () => {
      try {
        if (Platform.OS === 'android') {
          await Notifications.setNotificationChannelAsync('navigation', {
            name: 'Turn-by-turn directions',
            importance: AndroidImportance.HIGH,
            vibrationPattern: [0, 200],
          });
        }
        const cur = await Notifications.getPermissionsAsync();
        if (cur.granted) return true;
        if (!cur.canAskAgain) return false;
        const res = await Notifications.requestPermissionsAsync({
          ios: { allowAlert: true, allowSound: true, allowBadge: false },
        });
        return res.granted;
      } catch {
        return false;
      }
    })();
  }
  return notificationsReady;
}

/**
 * Show the next instruction on the lock screen. Each one replaces the last, so you only ever see
 * the current turn. Skipped while the app is open (the on-screen banner covers it).
 */
export async function showTurnAlert(title: string, body: string, withSound: boolean) {
  if (AppState.currentState === 'active') return;
  if (!(await prepareTurnAlerts())) return;
  try {
    await Notifications.dismissNotificationAsync(TURN_ID).catch(() => {});
    await Notifications.scheduleNotificationAsync({
      identifier: TURN_ID,
      content: {
        title,
        body,
        sound: withSound ? 'default' : undefined,
        ...(Platform.OS === 'android' ? { priority: Notifications.AndroidNotificationPriority.HIGH } : {}),
      },
      trigger: Platform.OS === 'android' ? { channelId: 'navigation' } : null,
    });
  } catch {
    // Notifications are a bonus; voice and the app itself still work.
  }
}

export async function clearTurnAlerts() {
  try {
    await Notifications.dismissNotificationAsync(TURN_ID);
  } catch {
    // nothing to clear
  }
}

// ------------------------------------------------------------------ voice

/**
 * Speak a prompt. On iOS the system manages the audio session for speech, which lets it play with
 * the screen locked and briefly lowers any music or podcast, the way Apple Maps does.
 */
export function speak(text: string) {
  Speech.stop().catch(() => {});
  Speech.speak(text, { rate: 1.0, useApplicationAudioSession: false });
}

export function stopSpeaking() {
  Speech.stop().catch(() => {});
}
