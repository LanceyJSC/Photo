import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState } from 'react-native';
import * as Location from 'expo-location';
import { LatLng } from './geo';
import { BgFix, onBackgroundFix, startBackgroundNavigation, stopBackgroundNavigation } from './background';

export type Fix = LatLng & {
  accuracy: number;
  /** Direction of travel from GPS, degrees; null when standing still. */
  course: number | null;
  /** m/s; null if unknown. */
  speed: number | null;
  time: number;
};

export type Permission = 'checking' | 'granted' | 'denied' | 'off';

/**
 * Live position + compass. `precise` switches to navigation-grade GPS (more battery) and
 * reports every few metres; otherwise we settle for updates every ~10 m.
 *
 * `navigatingTo` (a destination name) asks for updates that carry on when the phone is locked.
 * That needs an installed build; in Expo Go it quietly falls back to the foreground watch, and
 * `lockedOk` tells the screen which one it got.
 */
export function useLocation(precise: boolean, navigatingTo: string | null = null, drive = false) {
  const [permission, setPermission] = useState<Permission>('checking');
  const [fix, setFix] = useState<Fix | null>(null);
  const [compass, setCompass] = useState<number | null>(null);
  const lastCompass = useRef<number | null>(null);
  const bgKey = navigatingTo != null ? `${drive ? 'drive' : 'other'}|${navigatingTo}` : null;
  const [bgFor, setBgFor] = useState<string | null>(null);

  // If the app was closed mid-navigation, don't leave background GPS running.
  useEffect(() => {
    stopBackgroundNavigation();
  }, []);

  const retry = useCallback(() => {
    checkPermission().then(setPermission);
  }, []);

  useEffect(() => {
    let alive = true;
    const check = () =>
      checkPermission().then((p) => {
        if (alive) setPermission(p);
      });
    check();
    // Coming back from Settings after granting access: check again.
    const sub = AppState.addEventListener('change', (s) => {
      if (s === 'active') check();
    });
    return () => {
      alive = false;
      sub.remove();
    };
  }, []);

  // A quick first position so the map isn't empty while GPS warms up.
  useEffect(() => {
    if (permission !== 'granted') return;
    Location.getLastKnownPositionAsync({ maxAge: 5 * 60 * 1000 })
      .then((p) => {
        if (p) setFix((cur) => cur ?? toFix(p));
      })
      .catch(() => {});
  }, [permission]);

  useEffect(() => {
    if (permission !== 'granted') return;
    let sub: Location.LocationSubscription | null = null;
    let unlisten: (() => void) | null = null;
    let cancelled = false;
    const watchForeground = () =>
      Location.watchPositionAsync(
        precise
          ? { accuracy: Location.Accuracy.BestForNavigation, distanceInterval: 3, timeInterval: 1000 }
          : { accuracy: Location.Accuracy.High, distanceInterval: 10, timeInterval: 3000 },
        (p) => setFix(toFix(p)),
      )
        .then((s) => {
          if (cancelled) s.remove();
          else sub = s;
        })
        .catch(() => {});

    if (bgKey) {
      const [mode, ...name] = bgKey.split('|');
      startBackgroundNavigation(name.join('|'), mode === 'drive').then((ok) => {
        if (cancelled) {
          if (ok) stopBackgroundNavigation();
          return;
        }
        setBgFor(ok ? bgKey : null);
        if (ok) unlisten = onBackgroundFix((f) => setFix(bgToFix(f)));
        else watchForeground();
      });
    } else {
      watchForeground();
    }
    return () => {
      cancelled = true;
      sub?.remove();
      unlisten?.();
      if (bgKey) stopBackgroundNavigation();
    };
  }, [permission, precise, bgKey]);

  useEffect(() => {
    if (permission !== 'granted') return;
    let sub: Location.LocationSubscription | null = null;
    let cancelled = false;
    Location.watchHeadingAsync((h) => {
      const v = h.trueHeading >= 0 ? h.trueHeading : h.magHeading;
      if (v < 0 || !isFinite(v)) return;
      // Ignore jitter: only re-render when the heading moves by a few degrees.
      const prev = lastCompass.current;
      if (prev == null || Math.abs(((v - prev + 540) % 360) - 180) > 4) {
        lastCompass.current = v;
        setCompass(v);
      }
    })
      .then((s) => {
        if (cancelled) s.remove();
        else sub = s;
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      sub?.remove();
    };
  }, [permission]);

  return { permission, fix, compass, retry, lockedOk: bgKey != null && bgFor === bgKey };
}

async function checkPermission(): Promise<Permission> {
  try {
    if (!(await Location.hasServicesEnabledAsync())) return 'off';
    const res = await Location.requestForegroundPermissionsAsync();
    return res.status === 'granted' ? 'granted' : 'denied';
  } catch {
    return 'denied';
  }
}

function bgToFix(f: BgFix): Fix {
  const moving = f.speed != null && f.speed > 0.8;
  return {
    latitude: f.latitude,
    longitude: f.longitude,
    accuracy: f.accuracy,
    course: moving && f.heading != null && f.heading >= 0 ? f.heading : null,
    speed: f.speed != null && f.speed >= 0 ? f.speed : null,
    time: f.time,
  };
}

function toFix(p: Location.LocationObject): Fix {
  const { latitude, longitude, accuracy, heading, speed } = p.coords;
  const moving = speed != null && speed > 0.8;
  return {
    latitude,
    longitude,
    accuracy: accuracy ?? 50,
    course: moving && heading != null && heading >= 0 ? heading : null,
    speed: speed != null && speed >= 0 ? speed : null,
    time: p.timestamp,
  };
}
