import React, { ReactNode, useEffect, useRef, useState } from 'react';
import { Animated, GestureResponderEvent, StyleSheet, View } from 'react-native';
import { Theme } from '../theme';

/**
 * A bottom sheet that snaps between a few heights. Only the header area drags the sheet, so
 * the list inside can scroll normally, and a sideways swipe on the chips still scrolls them.
 */
export function Sheet(props: {
  theme: Theme;
  /** Visible heights, smallest first. */
  snaps: number[];
  index: number;
  onIndex: (i: number) => void;
  header: ReactNode;
  children: ReactNode;
}) {
  const { theme, snaps, index, onIndex, header, children } = props;
  const maxH = snaps[snaps.length - 1];
  const offsetFor = (i: number) => maxH - snaps[i];

  const [y] = useState(() => new Animated.Value(maxH - snaps[index]));
  const current = useRef(maxH - snaps[index]);
  // Drag bookkeeping: where the finger went down, where the sheet was, and recent samples
  // for working out how fast it was flicked.
  const drag = useRef({ x0: 0, y0: 0, from: 0, lastY: 0, lastT: 0, v: 0 });

  useEffect(() => {
    const id = y.addListener(({ value }) => (current.current = value));
    return () => y.removeListener(id);
  }, [y]);

  useEffect(() => {
    Animated.spring(y, { toValue: maxH - snaps[index], useNativeDriver: true, bounciness: 2, speed: 16 }).start();
  }, [y, index, maxH, snaps]);

  const springTo = (i: number) =>
    Animated.spring(y, { toValue: offsetFor(i), useNativeDriver: true, bounciness: 2, speed: 16 }).start();

  const onTouchStart = (e: GestureResponderEvent) => {
    drag.current.x0 = e.nativeEvent.pageX;
    drag.current.y0 = e.nativeEvent.pageY;
  };
  const wantsDrag = (e: GestureResponderEvent) => {
    const dx = e.nativeEvent.pageX - drag.current.x0;
    const dy = e.nativeEvent.pageY - drag.current.y0;
    return Math.abs(dy) > 6 && Math.abs(dy) > Math.abs(dx);
  };
  const onGrant = (e: GestureResponderEvent) => {
    y.stopAnimation();
    const d = drag.current;
    d.from = current.current - (e.nativeEvent.pageY - d.y0);
    d.lastY = e.nativeEvent.pageY;
    d.lastT = e.nativeEvent.timestamp;
    d.v = 0;
  };
  const onMove = (e: GestureResponderEvent) => {
    const d = drag.current;
    const { pageY, timestamp } = e.nativeEvent;
    const dt = timestamp - d.lastT;
    if (dt > 0) d.v = 0.7 * ((pageY - d.lastY) / dt) + 0.3 * d.v; // px per ms, smoothed
    d.lastY = pageY;
    d.lastT = timestamp;
    y.setValue(Math.max(0, Math.min(offsetFor(0), d.from + (pageY - d.y0))));
  };
  const onRelease = () => {
    // Project the fling a little so a quick flick moves one step even if it's short.
    const projected = maxH - (current.current + drag.current.v * 120);
    let best = 0;
    snaps.forEach((h, i) => {
      if (Math.abs(h - projected) < Math.abs(snaps[best] - projected)) best = i;
    });
    springTo(best);
    onIndex(best);
  };

  return (
    <Animated.View
      style={[
        styles.sheet,
        { height: maxH, backgroundColor: theme.card, shadowColor: theme.shadow, transform: [{ translateY: y }] },
      ]}
    >
      <View
        onTouchStart={onTouchStart}
        onMoveShouldSetResponderCapture={wantsDrag}
        onMoveShouldSetResponder={wantsDrag}
        onResponderGrant={onGrant}
        onResponderMove={onMove}
        onResponderRelease={onRelease}
        onResponderTerminationRequest={() => false}
        onResponderTerminate={() => springTo(index)}
      >
        <View style={styles.grabZone}>
          <View style={[styles.grabber, { backgroundColor: theme.line }]} />
        </View>
        {header}
      </View>
      <View style={{ flex: 1 }}>{children}</View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  sheet: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    borderTopLeftRadius: 18,
    borderTopRightRadius: 18,
    shadowOpacity: 0.18,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: -2 },
    elevation: 12,
    overflow: 'hidden',
  },
  grabZone: { alignItems: 'center', paddingTop: 8, paddingBottom: 6 },
  grabber: { width: 40, height: 5, borderRadius: 3 },
});
