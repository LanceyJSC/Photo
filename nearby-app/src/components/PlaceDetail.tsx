import React from 'react';
import { ActivityIndicator, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { compassWord, fmtClock, fmtDistance, fmtDuration } from '../geo';
import { CATEGORY, Place, addressOf, phoneOf, websiteOf } from '../places';
import { MODES, Mode, Route } from '../routing';
import { Theme } from '../theme';
import { useNow } from '../useNow';

export function openInAppleMaps(place: Place, mode: Mode) {
  const flag = mode === 'walk' ? 'w' : mode === 'drive' ? 'd' : 'c';
  const { latitude, longitude } = place.coord;
  const url = `https://maps.apple.com/?daddr=${latitude},${longitude}&q=${encodeURIComponent(place.name)}&dirflg=${flag}`;
  Linking.openURL(url).catch(() => {});
}

export function ModePicker(props: { theme: Theme; mode: Mode; onMode: (m: Mode) => void }) {
  const t = props.theme;
  return (
    <View style={[styles.segment, { backgroundColor: t.chip }]}>
      {MODES.map((m) => {
        const on = m.id === props.mode;
        return (
          <Pressable
            key={m.id}
            onPress={() => props.onMode(m.id)}
            style={[styles.segBtn, on && { backgroundColor: t.card, shadowColor: t.shadow }, on && styles.segOn]}
            accessibilityRole="button"
            accessibilityState={{ selected: on }}
          >
            <Text style={[styles.segText, { color: t.text }]}>
              {m.emoji} {m.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export function PlaceDetail(props: {
  theme: Theme;
  place: Place;
  dist: number | null;
  bearing: number | null;
  mode: Mode;
  onMode: (m: Mode) => void;
  onDirections: () => void;
  onClose: () => void;
  bottomPad: number;
}) {
  const { theme: t, place } = props;
  const c = CATEGORY[place.category];
  const addr = addressOf(place);
  const phone = phoneOf(place);
  const web = websiteOf(place);
  const hours = place.tags.opening_hours;
  const extra = [
    place.tags.cuisine && `Cuisine: ${place.tags.cuisine.replace(/_/g, ' ').replace(/;/g, ', ')}`,
    place.tags.wheelchair === 'yes' && 'Wheelchair accessible',
    place.tags.outdoor_seating === 'yes' && 'Outdoor seating',
    place.tags.takeaway === 'yes' && 'Takeaway',
    place.tags.delivery === 'yes' && 'Delivery',
    place.tags.brand && place.tags.brand !== place.name && place.tags.brand,
  ].filter(Boolean) as string[];

  return (
    <ScrollView contentContainerStyle={{ paddingHorizontal: 16, paddingBottom: props.bottomPad }} keyboardShouldPersistTaps="handled">
      <View style={styles.head}>
        <View style={[styles.icon, { backgroundColor: c.color }]}>
          <Text style={{ fontSize: 26 }}>{place.emoji}</Text>
        </View>
        <View style={{ flex: 1 }}>
          <Text style={[styles.name, { color: t.text }]} numberOfLines={2}>
            {place.name}
          </Text>
          <Text style={[styles.sub, { color: t.sub }]}>
            {place.kind}
            {props.dist != null ? ` · ${fmtDistance(props.dist)}` : ''}
            {props.bearing != null ? ` ${compassWord(props.bearing)}` : ''}
          </Text>
        </View>
        <Pressable onPress={props.onClose} hitSlop={12} style={[styles.close, { backgroundColor: t.chip }]} accessibilityLabel="Close">
          <Text style={{ color: t.sub, fontSize: 15, fontWeight: '700' }}>✕</Text>
        </Pressable>
      </View>

      <ModePicker theme={t} mode={props.mode} onMode={props.onMode} />

      <Pressable
        onPress={props.onDirections}
        style={({ pressed }) => [styles.primary, { backgroundColor: t.accent, opacity: pressed ? 0.8 : 1 }]}
        accessibilityRole="button"
      >
        <Text style={[styles.primaryText, { color: t.accentText }]}>Directions</Text>
      </Pressable>

      <View style={styles.actions}>
        {phone ? <Action t={t} label="📞 Call" onPress={() => Linking.openURL(`tel:${phone.split(/[;,]/)[0].replace(/[^\d+]/g, '')}`)} /> : null}
        {web ? <Action t={t} label="🌐 Website" onPress={() => Linking.openURL(web.startsWith('http') ? web : `https://${web}`)} /> : null}
        <Action t={t} label="🗺️ Apple Maps" onPress={() => openInAppleMaps(place, props.mode)} />
      </View>

      {addr || hours || extra.length ? (
        <View style={[styles.info, { backgroundColor: t.chip }]}>
          {addr ? <InfoLine t={t} label="Address" value={addr} /> : null}
          {hours ? <InfoLine t={t} label="Hours" value={hours.replace(/;\s*/g, '\n')} /> : null}
          {extra.length ? <InfoLine t={t} label="Details" value={extra.join(' · ')} /> : null}
        </View>
      ) : null}
      <Text style={[styles.credit, { color: t.sub }]}>Place data © OpenStreetMap contributors</Text>
    </ScrollView>
  );
}

function Action(p: { t: Theme; label: string; onPress: () => void }) {
  return (
    <Pressable onPress={p.onPress} style={({ pressed }) => [styles.action, { backgroundColor: p.t.chip, opacity: pressed ? 0.7 : 1 }]}>
      <Text style={[styles.actionText, { color: p.t.text }]}>{p.label}</Text>
    </Pressable>
  );
}

function InfoLine(p: { t: Theme; label: string; value: string }) {
  return (
    <View style={styles.infoLine}>
      <Text style={[styles.infoLabel, { color: p.t.sub }]}>{p.label}</Text>
      <Text style={[styles.infoValue, { color: p.t.text }]}>{p.value}</Text>
    </View>
  );
}

/** Card shown over the map once a route is ready, before you set off. */
export function RoutePreview(props: {
  theme: Theme;
  place: Place;
  route: Route | null;
  loading: boolean;
  error: string | null;
  straight: boolean;
  mode: Mode;
  onMode: (m: Mode) => void;
  onStart: () => void;
  onStraight: () => void;
  onCancel: () => void;
  bottomInset: number;
}) {
  const { theme: t, route } = props;
  const now = useNow();
  return (
    <View style={[styles.card, { backgroundColor: t.card, paddingBottom: 16 + props.bottomInset, shadowColor: t.shadow }]}>
      <View style={styles.previewHead}>
        <View style={{ flex: 1 }}>
          <Text style={[styles.sub, { color: t.sub }]} numberOfLines={1}>
            To {props.place.name}
          </Text>
          {props.loading ? (
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 4 }}>
              <ActivityIndicator color={t.sub} />
              <Text style={[styles.big, { color: t.text }]}>Finding a route…</Text>
            </View>
          ) : route ? (
            <>
              <Text style={[styles.big, { color: t.text }]}>
                {fmtDuration(route.duration)} <Text style={{ color: t.sub, fontWeight: '500' }}>· {fmtDistance(route.distance)}</Text>
              </Text>
              <Text style={[styles.sub, { color: t.sub }]}>
                {props.straight ? 'As the crow flies (no street route available)' : `Arrive around ${fmtClock(new Date(now + route.duration * 1000))}`}
              </Text>
            </>
          ) : (
            <Text style={[styles.err, { color: t.danger }]}>{props.error ?? 'No route found'}</Text>
          )}
        </View>
        <Pressable onPress={props.onCancel} hitSlop={12} style={[styles.close, { backgroundColor: t.chip }]} accessibilityLabel="Cancel">
          <Text style={{ color: t.sub, fontSize: 15, fontWeight: '700' }}>✕</Text>
        </Pressable>
      </View>
      <ModePicker theme={t} mode={props.mode} onMode={props.onMode} />
      {route ? (
        <Pressable onPress={props.onStart} style={({ pressed }) => [styles.primary, { backgroundColor: t.nav, opacity: pressed ? 0.85 : 1 }]}>
          <Text style={[styles.primaryText, { color: '#fff' }]}>Go</Text>
        </Pressable>
      ) : !props.loading ? (
        <View style={styles.actions}>
          <Action t={t} label="🧭 Follow a compass arrow" onPress={props.onStraight} />
          <Action t={t} label="🗺️ Apple Maps" onPress={() => openInAppleMaps(props.place, props.mode)} />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  head: { flexDirection: 'row', alignItems: 'center', gap: 12, marginBottom: 14 },
  icon: { width: 52, height: 52, borderRadius: 26, alignItems: 'center', justifyContent: 'center' },
  name: { fontSize: 21, fontWeight: '700' },
  sub: { fontSize: 14, marginTop: 2 },
  close: { width: 30, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  segment: { flexDirection: 'row', borderRadius: 10, padding: 3 },
  segBtn: { flex: 1, height: 34, alignItems: 'center', justifyContent: 'center', borderRadius: 8 },
  segOn: { shadowOpacity: 0.12, shadowRadius: 3, shadowOffset: { width: 0, height: 1 }, elevation: 2 },
  segText: { fontSize: 14, fontWeight: '600' },
  primary: { height: 50, borderRadius: 13, alignItems: 'center', justifyContent: 'center', marginTop: 12 },
  primaryText: { fontSize: 17, fontWeight: '700' },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 },
  action: { paddingHorizontal: 14, height: 38, borderRadius: 10, justifyContent: 'center' },
  actionText: { fontSize: 14, fontWeight: '600' },
  info: { borderRadius: 12, padding: 12, marginTop: 14, gap: 10 },
  infoLine: { gap: 2 },
  infoLabel: { fontSize: 12, fontWeight: '600', textTransform: 'uppercase', letterSpacing: 0.4 },
  infoValue: { fontSize: 15, lineHeight: 20 },
  credit: { fontSize: 11, marginTop: 14, textAlign: 'center' },
  card: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    borderTopLeftRadius: 18,
    borderTopRightRadius: 18,
    padding: 16,
    shadowOpacity: 0.2,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: -2 },
    elevation: 12,
  },
  previewHead: { flexDirection: 'row', alignItems: 'flex-start', gap: 12, marginBottom: 12 },
  big: { fontSize: 24, fontWeight: '700', marginTop: 2 },
  err: { fontSize: 15, marginTop: 4 },
});
