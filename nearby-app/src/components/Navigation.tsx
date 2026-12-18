import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { compassWord, fmtClock, fmtDistance, fmtDuration } from '../geo';
import { Place } from '../places';
import { Progress } from '../useNavigator';
import { Theme } from '../theme';
import { useNow } from '../useNow';

export function NavBanner(props: {
  theme: Theme;
  progress: Progress | null;
  /** Compass mode (no street route): bearing to the destination and the way we're facing. */
  straight: { bearing: number; heading: number | null } | null;
  rerouting: boolean;
  topInset: number;
}) {
  const { theme: t, progress: p } = props;
  let arrow = '↑', rotate = 0, dist = '', text = 'Getting your position…', then: string | null = null;

  if (props.rerouting) {
    arrow = '↻';
    text = 'Finding a new route…';
  } else if (p && props.straight) {
    const { bearing, heading } = props.straight;
    rotate = heading == null ? 0 : bearing - heading;
    dist = fmtDistance(p.remaining);
    text = heading == null ? `Head ${compassWord(bearing)}` : 'Follow the arrow';
  } else if (p && p.next) {
    arrow = p.next.arrow;
    dist = fmtDistance(p.distToNext);
    text = p.next.text;
    if (p.then && p.then.at - p.next.at < 120) then = `Then ${p.then.arrow}  ${p.then.road || ''}`.trim();
  }

  return (
    <View style={[styles.banner, { backgroundColor: t.nav, paddingTop: props.topInset + 10 }]}>
      <View style={styles.bannerRow}>
        <Text style={[styles.arrow, { transform: [{ rotate: `${rotate}deg` }] }]}>{arrow}</Text>
        <View style={{ flex: 1 }}>
          {dist ? <Text style={styles.dist}>{dist}</Text> : null}
          <Text style={styles.instr} numberOfLines={3}>
            {text}
          </Text>
        </View>
      </View>
      {then ? (
        <View style={styles.then}>
          <Text style={styles.thenText} numberOfLines={1}>
            {then}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

export function NavFooter(props: {
  theme: Theme;
  progress: Progress | null;
  voice: boolean;
  onVoice: () => void;
  onOverview: () => void;
  onEnd: () => void;
  /** Whether guidance carries on with the phone locked, and if not, why. */
  locked: 'yes' | 'expo-go' | 'no';
  bottomInset: number;
}) {
  const { theme: t, progress: p } = props;
  const now = useNow();
  const lockedText =
    props.locked === 'yes' ? '🔒 Keeps guiding when locked'
    : props.locked === 'expo-go' ? 'Keep the app open (Expo Go stops when locked)'
    : 'Keep the app open to keep guiding';
  const eta = p ? fmtClock(new Date(now + p.remainingTime * 1000)) : '–';
  return (
    <View style={[styles.footer, { backgroundColor: t.card, paddingBottom: 12 + props.bottomInset, shadowColor: t.shadow }]}>
      <Round t={t} label={props.voice ? '🔊' : '🔇'} onPress={props.onVoice} a11y={props.voice ? 'Mute voice' : 'Unmute voice'} />
      <Pressable style={styles.stats} onPress={props.onOverview} accessibilityLabel="Show whole route">
        <Text style={[styles.eta, { color: t.text }]}>{eta}</Text>
        <Text style={[styles.statSub, { color: t.sub }]}>
          {p ? `${fmtDuration(p.remainingTime)} · ${fmtDistance(p.remaining)}` : ''}
        </Text>
        <Text style={[styles.locked, { color: t.sub }]} numberOfLines={1}>
          {lockedText}
        </Text>
      </Pressable>
      <Pressable onPress={props.onEnd} style={[styles.end, { backgroundColor: t.danger }]} accessibilityRole="button">
        <Text style={styles.endText}>End</Text>
      </Pressable>
    </View>
  );
}

export function ArrivedCard(props: { theme: Theme; place: Place; onDone: () => void; bottomInset: number }) {
  const t = props.theme;
  return (
    <View style={[styles.arrived, { backgroundColor: t.card, paddingBottom: 16 + props.bottomInset, shadowColor: t.shadow }]}>
      <Text style={{ fontSize: 40 }}>🏁</Text>
      <Text style={[styles.arrivedTitle, { color: t.text }]}>{"You've arrived"}</Text>
      <Text style={[styles.statSub, { color: t.sub, textAlign: 'center' }]}>{props.place.name}</Text>
      <Pressable onPress={props.onDone} style={[styles.done, { backgroundColor: t.accent }]}>
        <Text style={styles.endText}>Done</Text>
      </Pressable>
    </View>
  );
}

export function Round(p: { t: Theme; label: string; onPress: () => void; a11y: string }) {
  return (
    <Pressable
      onPress={p.onPress}
      accessibilityLabel={p.a11y}
      accessibilityRole="button"
      style={({ pressed }) => [styles.round, { backgroundColor: p.t.card, shadowColor: p.t.shadow, opacity: pressed ? 0.75 : 1 }]}
    >
      <Text style={[styles.roundText, { color: p.t.accent }]}>{p.label}</Text>
    </Pressable>
  );
}

const shadow = { shadowOpacity: 0.2, shadowRadius: 10, shadowOffset: { width: 0, height: 2 }, elevation: 8 };

const styles = StyleSheet.create({
  banner: { position: 'absolute', top: 0, left: 0, right: 0, paddingHorizontal: 16, paddingBottom: 14, borderBottomLeftRadius: 18, borderBottomRightRadius: 18, ...shadow },
  bannerRow: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  arrow: { color: '#fff', fontSize: 46, fontWeight: '800', width: 56, textAlign: 'center' },
  dist: { color: '#fff', fontSize: 30, fontWeight: '800' },
  instr: { color: '#fff', fontSize: 19, fontWeight: '600', marginTop: 1 },
  then: { marginTop: 10, alignSelf: 'flex-start', backgroundColor: 'rgba(0,0,0,0.22)', borderRadius: 10, paddingHorizontal: 10, paddingVertical: 5 },
  thenText: { color: '#fff', fontSize: 15, fontWeight: '600' },
  footer: { position: 'absolute', left: 0, right: 0, bottom: 0, flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 16, paddingTop: 12, borderTopLeftRadius: 18, borderTopRightRadius: 18, ...shadow },
  stats: { flex: 1, alignItems: 'center' },
  eta: { fontSize: 24, fontWeight: '800' },
  statSub: { fontSize: 14, marginTop: 1 },
  locked: { fontSize: 11, marginTop: 2 },
  end: { height: 46, paddingHorizontal: 22, borderRadius: 23, justifyContent: 'center' },
  endText: { color: '#fff', fontSize: 17, fontWeight: '700' },
  round: { width: 46, height: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center', ...shadow },
  roundText: { fontSize: 20 },
  arrived: { position: 'absolute', left: 0, right: 0, bottom: 0, alignItems: 'center', padding: 20, gap: 4, borderTopLeftRadius: 18, borderTopRightRadius: 18, ...shadow },
  arrivedTitle: { fontSize: 24, fontWeight: '800' },
  done: { marginTop: 14, height: 50, alignSelf: 'stretch', borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
});
