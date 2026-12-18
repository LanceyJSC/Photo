import { useEffect, useMemo, useRef } from 'react';
import * as Haptics from 'expo-haptics';
import { LatLng, distance, fmtDistance, snapToLine } from './geo';
import { showTurnAlert, speak } from './background';
import { Route, Step, announce } from './routing';
import { Fix } from './useLocation';

export type Progress = {
  snapped: LatLng;
  segment: number;
  along: number;
  remaining: number;
  remainingTime: number;
  next: Step | null;
  nextIndex: number;
  then: Step | null;
  distToNext: number;
  offRoute: number;
  arrived: boolean;
};

/** When to speak, by mode: [early heads-up, prepare, now] in metres before the turn. */
const CUES = {
  walk: [150, 40, 12],
  bike: [300, 80, 20],
  drive: [1000, 300, 40],
};
/** How far from the line counts as off the route. */
const OFF_ROUTE = { walk: 35, bike: 45, drive: 60 };

export function useNavigator(opts: {
  route: Route | null;
  destination: LatLng | null;
  fix: Fix | null;
  active: boolean;
  voice: boolean;
  onReroute: () => void;
  onArrive: () => void;
}): Progress | null {
  const { route, destination, fix, active, voice, onReroute, onArrive } = opts;
  const segRef = useRef(0);
  const offCount = useRef(0);
  const lastReroute = useRef(0);
  const spoken = useRef(new Set<string>());
  const arrivedRef = useRef(false);

  // New route: start again from the top.
  useEffect(() => {
    segRef.current = 0;
    offCount.current = 0;
    spoken.current = new Set();
    arrivedRef.current = false;
  }, [route]);

  const progress = useMemo<Progress | null>(() => {
    if (!route || !fix || !destination) return null;
    const toDest = distance(fix, destination);
    // Compass mode (no street route): only the straight-line distance matters.
    if (route.straight) {
      const last = route.steps[route.steps.length - 1];
      return {
        snapped: fix,
        segment: 0,
        along: Math.max(0, route.distance - toDest),
        remaining: toDest,
        remainingTime: route.distance > 0 ? (route.duration * toDest) / route.distance : 0,
        next: last,
        nextIndex: route.steps.length - 1,
        then: null,
        distToNext: toDest,
        offRoute: 0,
        arrived: toDest < Math.max(20, Math.min(fix.accuracy, 40)),
      };
    }
    // segRef is only a hint for where to start searching (so a route that doubles back doesn't
    // make us jump ahead); every value gives a valid snap, so reading it here is safe.
    // eslint-disable-next-line react-hooks/refs
    const snap = snapToLine(fix, route.line, route.cum, segRef.current);
    const remainingLine = Math.max(0, route.distance - snap.along);
    const arrived = toDest < Math.max(20, Math.min(fix.accuracy, 40)) || (remainingLine < 12 && snap.offRoute < 30);
    // The manoeuvre we're heading to: the first one still ahead of us.
    let nextIndex = route.steps.findIndex((s, i) => i > 0 && s.at > snap.along + 3);
    if (nextIndex < 0) nextIndex = route.steps.length - 1;
    const next = route.steps[nextIndex] ?? null;
    const then = route.steps[nextIndex + 1] ?? null;
    return {
      snapped: snap.snapped,
      segment: snap.index,
      along: snap.along,
      remaining: remainingLine,
      remainingTime: route.distance > 0 ? (route.duration * remainingLine) / route.distance : 0,
      next,
      nextIndex,
      then,
      distToNext: next ? Math.max(0, next.at - snap.along) : 0,
      offRoute: snap.offRoute,
      arrived,
    };
  }, [route, fix, destination]);

  useEffect(() => {
    if (!progress || !route || !fix || !active) return;
    segRef.current = progress.segment;

    if (progress.arrived) {
      if (!arrivedRef.current) {
        arrivedRef.current = true;
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
        if (voice) speak('You have arrived.');
        showTurnAlert('🏁 You have arrived', 'Open Nearby to finish.', !voice);
        onArrive();
      }
      return;
    }

    // Off the route for a few readings in a row (one bad GPS fix isn't enough), and the fix is
    // good enough to trust: ask for a fresh route from here, at most every 12 seconds.
    const limit = OFF_ROUTE[route.mode];
    if (progress.offRoute > limit && fix.accuracy < limit * 1.5) offCount.current++;
    else offCount.current = 0;
    if (offCount.current >= 3 && Date.now() - lastReroute.current > 12000) {
      offCount.current = 0;
      lastReroute.current = Date.now();
      if (voice) speak('Rerouting.');
      onReroute();
      return;
    }

    const { next, nextIndex, distToNext } = progress;
    if (!next) return;
    const [early, prep, now] = CUES[route.mode];
    const say = (key: string, text: string, buzz: boolean) => {
      const k = `${nextIndex}:${key}`;
      if (spoken.current.has(k)) return;
      spoken.current.add(k);
      // Mark the earlier cues as done too, so we don't read them out after the fact.
      if (key === 'now') spoken.current.add(`${nextIndex}:prep`).add(`${nextIndex}:early`);
      if (key === 'prep') spoken.current.add(`${nextIndex}:early`);
      if (buzz) Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => {});
      if (voice) speak(text);
      // With the phone locked or another app open, also put the turn on the lock screen.
      showTurnAlert(
        `${next.arrow}  ${next.text}`,
        key === 'now' ? 'Now' : `In ${fmtDistance(distToNext)}`,
        !voice,
      );
    };
    if (distToNext <= now) say('now', announce(next, 0), true);
    else if (distToNext <= prep) say('prep', announce(next, distToNext), false);
    else if (distToNext <= early && distToNext > prep * 1.5) say('early', announce(next, distToNext), false);
  }, [progress, route, fix, active, voice, onReroute, onArrive]);

  return progress;
}
