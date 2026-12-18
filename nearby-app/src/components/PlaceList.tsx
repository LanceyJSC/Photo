import React, { memo } from 'react';
import { ActivityIndicator, FlatList, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { fmtDistance, fmtDuration } from '../geo';
import { CATEGORIES, CATEGORY, CategoryId, Place } from '../places';
import { Theme } from '../theme';

export type Row = { place: Place; dist: number; bearing: number };

export const RADII = [250, 500, 1000, 2000];

export function ListHeader(props: {
  theme: Theme;
  query: string;
  onQuery: (q: string) => void;
  radius: number;
  onRadius: (r: number) => void;
  category: CategoryId | null;
  onCategory: (c: CategoryId | null) => void;
  counts: Partial<Record<CategoryId, number>>;
  total: number;
  shown: number;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onFocusSearch: () => void;
}) {
  const t = props.theme;
  const cats = CATEGORIES.filter((c) => (props.counts[c.id] ?? 0) > 0 || c.id === props.category);
  return (
    <View>
      <View style={styles.titleRow}>
        <Text style={[styles.title, { color: t.text }]}>Nearby</Text>
        <View style={styles.status}>
          {props.loading ? <ActivityIndicator size="small" color={t.sub} /> : null}
          <Text style={[styles.count, { color: t.sub }]}>
            {props.loading && !props.total ? 'Looking around…' : `${props.shown} within ${fmtDistance(props.radius)}`}
          </Text>
        </View>
      </View>

      <View style={[styles.search, { backgroundColor: t.chip }]}>
        <Text style={{ color: t.sub, fontSize: 15 }}>🔍</Text>
        <TextInput
          value={props.query}
          onChangeText={props.onQuery}
          onFocus={props.onFocusSearch}
          placeholder="Search nearby: pizza, pharmacy, coffee…"
          placeholderTextColor={t.sub}
          style={[styles.searchInput, { color: t.text }]}
          returnKeyType="search"
          clearButtonMode="while-editing"
          autoCorrect={false}
        />
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips} keyboardShouldPersistTaps="handled">
        {RADII.map((r) => {
          const on = r === props.radius;
          return (
            <Pressable
              key={r}
              onPress={() => props.onRadius(r)}
              style={[styles.chip, { backgroundColor: on ? t.accent : t.chip }]}
              accessibilityRole="button"
              accessibilityState={{ selected: on }}
            >
              <Text style={[styles.chipText, { color: on ? t.accentText : t.text }]}>{fmtDistance(r)}</Text>
            </Pressable>
          );
        })}
        <View style={[styles.divider, { backgroundColor: t.line }]} />
        <Chip t={t} on={props.category == null} label="All" onPress={() => props.onCategory(null)} />
        {cats.map((c) => (
          <Chip
            key={c.id}
            t={t}
            on={props.category === c.id}
            label={`${c.emoji} ${c.label}`}
            badge={props.counts[c.id]}
            onPress={() => props.onCategory(props.category === c.id ? null : c.id)}
          />
        ))}
      </ScrollView>

      {props.error ? (
        <Pressable onPress={props.onRetry} style={[styles.error, { backgroundColor: t.chip }]}>
          <Text style={{ color: t.text, flex: 1 }}>{`Couldn't load places: ${props.error}`}</Text>
          <Text style={{ color: t.accent, fontWeight: '600' }}>Retry</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

function Chip(p: { t: Theme; on: boolean; label: string; badge?: number; onPress: () => void }) {
  return (
    <Pressable
      onPress={p.onPress}
      style={[styles.chip, { backgroundColor: p.on ? p.t.chipOn : p.t.chip }]}
      accessibilityRole="button"
      accessibilityState={{ selected: p.on }}
    >
      <Text style={[styles.chipText, { color: p.on ? p.t.chipOnText : p.t.text }]}>
        {p.label}
        {p.badge ? <Text style={{ opacity: 0.55 }}>{`  ${p.badge}`}</Text> : null}
      </Text>
    </Pressable>
  );
}

/** Walking time, used in the list so you can judge "is it worth it" at a glance. */
const walkTime = (m: number) => fmtDuration(m / 1.35);

const PlaceRow = memo(function PlaceRow(props: { row: Row; theme: Theme; heading: number | null; onPress: (p: Place) => void }) {
  const { row, theme: t, heading, onPress } = props;
  const c = CATEGORY[row.place.category];
  // Arrow pointing towards the place, relative to the way the phone is facing.
  const rel = heading == null ? row.bearing : row.bearing - heading;
  return (
    <Pressable
      onPress={() => onPress(row.place)}
      style={({ pressed }) => [styles.row, { backgroundColor: pressed ? t.chip : 'transparent' }]}
      accessibilityLabel={`${row.place.name}, ${row.place.kind}, ${fmtDistance(row.dist)} away`}
    >
      <View style={[styles.icon, { backgroundColor: c.color }]}>
        <Text style={{ fontSize: 18 }}>{row.place.emoji}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={[styles.name, { color: t.text }]} numberOfLines={1}>
          {row.place.name}
        </Text>
        <Text style={[styles.kind, { color: t.sub }]} numberOfLines={1}>
          {row.place.kind}
          {row.place.tags.opening_hours === '24/7' ? ' · Open 24 hours' : ''}
        </Text>
      </View>
      <View style={styles.right}>
        <Text style={[styles.dist, { color: t.text }]}>{fmtDistance(row.dist)}</Text>
        <View style={styles.walk}>
          <Text style={[styles.arrow, { color: t.accent, transform: [{ rotate: `${rel}deg` }] }]}>↑</Text>
          <Text style={[styles.kind, { color: t.sub }]}>{walkTime(row.dist)}</Text>
        </View>
      </View>
    </Pressable>
  );
});

export function PlaceList(props: {
  rows: Row[];
  theme: Theme;
  heading: number | null;
  onPress: (p: Place) => void;
  bottomPad: number;
  empty: string;
}) {
  const t = props.theme;
  return (
    <FlatList
      data={props.rows}
      keyExtractor={(r) => r.place.id}
      renderItem={({ item }) => <PlaceRow row={item} theme={t} heading={props.heading} onPress={props.onPress} />}
      ItemSeparatorComponent={() => <View style={[styles.sep, { backgroundColor: t.line }]} />}
      contentContainerStyle={{ paddingBottom: props.bottomPad }}
      keyboardShouldPersistTaps="handled"
      keyboardDismissMode="on-drag"
      initialNumToRender={14}
      windowSize={7}
      ListEmptyComponent={<Text style={[styles.empty, { color: t.sub }]}>{props.empty}</Text>}
    />
  );
}

const styles = StyleSheet.create({
  titleRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 16, marginBottom: 8 },
  title: { fontSize: 24, fontWeight: '700' },
  status: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  count: { fontSize: 13 },
  search: { flexDirection: 'row', alignItems: 'center', marginHorizontal: 16, borderRadius: 11, paddingHorizontal: 10, gap: 6 },
  searchInput: { flex: 1, height: 38, fontSize: 16 },
  chips: { paddingHorizontal: 16, paddingVertical: 10, gap: 8, alignItems: 'center' },
  chip: { paddingHorizontal: 12, height: 32, borderRadius: 16, justifyContent: 'center' },
  chipText: { fontSize: 14, fontWeight: '600' },
  divider: { width: 1, height: 22, marginHorizontal: 2 },
  error: { flexDirection: 'row', marginHorizontal: 16, marginBottom: 8, padding: 10, borderRadius: 10, gap: 8 },
  row: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 16, paddingVertical: 10, gap: 12 },
  icon: { width: 38, height: 38, borderRadius: 19, alignItems: 'center', justifyContent: 'center' },
  name: { fontSize: 16, fontWeight: '600' },
  kind: { fontSize: 13, marginTop: 1 },
  right: { alignItems: 'flex-end' },
  dist: { fontSize: 15, fontWeight: '600' },
  walk: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  arrow: { fontSize: 13, fontWeight: '800' },
  sep: { height: StyleSheet.hairlineWidth, marginLeft: 66 },
  empty: { textAlign: 'center', padding: 24, fontSize: 15 },
});
