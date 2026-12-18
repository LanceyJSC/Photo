import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Keyboard, Linking, Platform, Pressable, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import MapView, { Circle, Polyline } from 'react-native-maps';
import { activateKeepAwakeAsync, deactivateKeepAwake } from 'expo-keep-awake';

import { LatLng, bearing, distance, pointAlong } from './src/geo';
import { CategoryId, Place, fetchPlaces } from './src/places';
import { Mode, Route, fetchRoute, straightLine } from './src/routing';
import { useLocation } from './src/useLocation';
import { clearTurnAlerts, isExpoGo, prepareTurnAlerts, speak, stopSpeaking } from './src/background';
import { useNavigator } from './src/useNavigator';
import { useTheme } from './src/theme';
import { Sheet } from './src/components/Sheet';
import { ListHeader, PlaceList, Row } from './src/components/PlaceList';
import { DestinationMarker, PlaceMarker } from './src/components/PlaceMarker';
import { PlaceDetail, RoutePreview } from './src/components/PlaceDetail';
import { ArrivedCard, NavBanner, NavFooter, Round } from './src/components/Navigation';

type Screen = 'browse' | 'detail' | 'preview' | 'navigate' | 'arrived';

/** Pins drawn on the map at once; the list still shows everything. */
const MAX_PINS = 150;

export default function App() {
  return (
    <SafeAreaProvider>
      <Main />
    </SafeAreaProvider>
  );
}

function Main() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const { height: H } = useWindowDimensions();
  const mapRef = useRef<MapView>(null);
  const [mapReady, setMapReady] = useState(false);

  const [screen, setScreen] = useState<Screen>('browse');
  const navigating = screen === 'navigate' || screen === 'arrived';
  const [selected, setSelected] = useState<Place | null>(null);
  const [mode, setMode] = useState<Mode>('walk');
  const [route, setRoute] = useState<Route | null>(null);
  // While guiding, location comes from a background task so it keeps going when the phone locks.
  const { permission, fix, compass, retry, lockedOk } = useLocation(
    navigating || screen === 'preview',
    screen === 'navigate' && selected ? selected.name : null,
    route?.mode === 'drive',
  );

  // ---------------------------------------------------------------- places around you
  const [radius, setRadius] = useState(500);
  const [places, setPlaces] = useState<Place[]>([]);
  const [loading, setLoading] = useState(false);
  const [placesError, setPlacesError] = useState<string | null>(null);
  const fetched = useRef<{ center: LatLng | null; radius: number; at: number; req: number }>({ center: null, radius: 0, at: 0, req: 0 });

  const load = useCallback(async (center: LatLng, r: number) => {
    const req = fetched.current.req + 1;
    fetched.current = { center, radius: r, at: Date.now(), req };
    setLoading(true);
    setPlacesError(null);
    try {
      // Fetch a little past the radius so places don't blink in and out at the edge as you move.
      const res = await fetchPlaces(center, r * 1.3 + 100);
      if (req === fetched.current.req) setPlaces(res);
    } catch (e) {
      if (req === fetched.current.req) setPlacesError(e instanceof Error && e.name !== 'AbortError' ? e.message : 'timed out');
    } finally {
      if (req === fetched.current.req) setLoading(false);
    }
  }, []);

  // Re-fetch when you've moved a good part of the radius, or changed the radius.
  useEffect(() => {
    if (!fix || navigating) return;
    const f = fetched.current;
    const radiusChanged = f.radius !== radius;
    const moved = f.center ? distance(fix, f.center) : Infinity;
    if (!radiusChanged && moved < Math.max(75, radius * 0.3)) return;
    if (!radiusChanged && f.center && Date.now() - f.at < 15000) return; // go easy on the free servers
    load(fix, radius);
  }, [fix, radius, navigating, load]);

  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryId | null>(null);

  const nearby = useMemo<Row[]>(() => {
    if (!fix) return [];
    return places
      .map((p) => ({ place: p, dist: distance(fix, p.coord), bearing: bearing(fix, p.coord) }))
      .filter((r) => r.dist <= radius)
      .sort((a, b) => a.dist - b.dist);
  }, [places, fix, radius]);

  const counts = useMemo(() => {
    const c: Partial<Record<CategoryId, number>> = {};
    for (const r of nearby) c[r.place.category] = (c[r.place.category] ?? 0) + 1;
    return c;
  }, [nearby]);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return nearby.filter(
      (r) =>
        (!category || r.place.category === category) &&
        (!q ||
          r.place.name.toLowerCase().includes(q) ||
          r.place.kind.toLowerCase().includes(q) ||
          (r.place.tags.cuisine ?? '').toLowerCase().includes(q)),
    );
  }, [nearby, query, category]);

  // ---------------------------------------------------------------- map camera
  const [following, setFollowing] = useState(true);
  const touch = useRef<{ x: number; y: number } | null>(null);

  const snaps = useMemo(() => [150 + insets.bottom, Math.round(H * 0.46), Math.round(H - insets.top - 12)], [H, insets.top, insets.bottom]);
  const [sheetIndex, setSheetIndex] = useState(1);

  /** Height of whatever covers the bottom of the map right now. */
  const bottomCover =
    screen === 'navigate' ? 90 + insets.bottom
    : screen === 'preview' || screen === 'arrived' ? 250 + insets.bottom
    : snaps[Math.min(sheetIndex, 1)];
  const topCover = screen === 'navigate' ? insets.top + 120 : insets.top;

  // On iOS this mainly keeps Apple's legal label and compass clear of the panels. Camera moves
  // below pass their own padding, so nothing ends up hidden under the sheet either way.
  const mapPadding = useMemo(
    () => (Platform.OS === 'ios' ? { top: topCover, bottom: bottomCover, left: 0, right: 0 } : undefined),
    [topCover, bottomCover],
  );

  /** Show these coordinates in the part of the map that isn't covered by panels. */
  const fitBox = useCallback(
    (coords: LatLng[], top: number, bottom: number) => {
      if (!coords.length) return;
      mapRef.current?.fitToCoordinates(coords, {
        edgePadding: { top: top + 30, bottom: bottom + 30, left: 36, right: 36 },
        animated: true,
      });
    },
    [],
  );

  // ---------------------------------------------------------------- selection & directions
  const [routeLoading, setRouteLoading] = useState(false);
  const [routeError, setRouteError] = useState<string | null>(null);
  const [rerouting, setRerouting] = useState(false);
  const [voice, setVoice] = useState(true);
  const routeReq = useRef(0);

  // Latest values for callbacks that shouldn't re-create on every GPS fix.
  const latest = useRef({ fix, heading: null as number | null, selected, mode });
  useEffect(() => {
    latest.current = { fix, heading: fix?.course ?? compass, selected, mode };
  }, [fix, compass, selected, mode]);

  const select = useCallback(
    (p: Place) => {
      Keyboard.dismiss();
      setSelected(p);
      setScreen('detail');
      setSheetIndex(1);
      setFollowing(false);
      // Frame you and the place together, above the sheet.
      const here = latest.current.fix;
      fitBox(here && distance(here, p.coord) < 5000 ? [here, p.coord] : circleBox(p.coord, 80), insets.top, snaps[1]);
    },
    [fitBox, insets.top, snaps],
  );

  const closeDetail = useCallback(() => {
    setSelected(null);
    setScreen('browse');
    setFollowing(true);
  }, []);


  const getRoute = useCallback(
    async (m: Mode, reroute = false) => {
      const { fix: from, heading, selected: dest } = latest.current;
      if (!dest) return;
      if (!from) {
        setRouteError('Waiting for your location…');
        return;
      }
      const req = ++routeReq.current;
      if (reroute) setRerouting(true);
      else {
        setRouteLoading(true);
        setRouteError(null);
        setRoute(null);
      }
      try {
        const r = await fetchRoute(from, dest.coord, m, heading);
        if (req !== routeReq.current) return;
        setRoute(r);
        if (!reroute) fitBox([from, ...r.line], insets.top + 20, 260 + insets.bottom);
      } catch (e) {
        if (req !== routeReq.current) return;
        // While navigating, keep the old route rather than leaving you with nothing.
        if (!reroute) setRouteError(e instanceof Error && e.name !== 'AbortError' ? `Couldn't get directions (${e.message})` : "Couldn't get directions (timed out)");
      } finally {
        if (req === routeReq.current) {
          setRouteLoading(false);
          setRerouting(false);
        }
      }
    },
    [fitBox, insets.top, insets.bottom],
  );

  const directions = useCallback(() => {
    setScreen('preview');
    setFollowing(false);
    getRoute(latest.current.mode);
  }, [getRoute]);

  const changeMode = useCallback(
    (m: Mode) => {
      setMode(m);
      latest.current.mode = m;
      if (screen === 'preview') getRoute(m);
    },
    [screen, getRoute],
  );

  const followCompass = useCallback(() => {
    const { fix: from, selected: dest, mode: m } = latest.current;
    if (!from || !dest) return;
    setRouteError(null);
    setRoute(straightLine(from, dest.coord, m, distance(from, dest.coord)));
    fitBox([from, dest.coord], insets.top + 20, 260 + insets.bottom);
  }, [fitBox, insets.top, insets.bottom]);

  const start = useCallback(() => {
    setScreen('navigate');
    setFollowing(true);
    if (voice && route?.steps[0]) speak(route.steps[0].speech);
    if (!isExpoGo) prepareTurnAlerts(); // asks once, for turn alerts on the lock screen
  }, [voice, route]);

  const endNavigation = useCallback(() => {
    stopSpeaking();
    clearTurnAlerts();
    routeReq.current++;
    setRoute(null);
    setRerouting(false);
    setScreen(selected ? 'detail' : 'browse');
    setSheetIndex(1);
    setFollowing(true);
    mapRef.current?.animateCamera({ heading: 0, pitch: 0 }, { duration: 400 });
  }, [selected]);

  const finish = useCallback(() => {
    stopSpeaking();
    clearTurnAlerts();
    routeReq.current++;
    setRoute(null);
    setSelected(null);
    setScreen('browse');
    setFollowing(true);
    mapRef.current?.animateCamera({ heading: 0, pitch: 0 }, { duration: 400 });
  }, []);

  const onReroute = useCallback(() => getRoute(latest.current.mode, true), [getRoute]);
  const onArrive = useCallback(() => setScreen('arrived'), []);

  const progress = useNavigator({
    route: screen === 'navigate' || screen === 'arrived' ? route : null,
    destination: selected?.coord ?? null,
    fix,
    active: screen === 'navigate',
    voice,
    onReroute,
    onArrive,
  });

  // Keep the screen on while navigating.
  useEffect(() => {
    if (screen !== 'navigate') return;
    activateKeepAwakeAsync('nav').catch(() => {});
    return () => {
      deactivateKeepAwake('nav').catch(() => {});
    };
  }, [screen]);

  // Follow the user. Browsing: keep the search circle framed above the sheet. Navigating: the
  // map turns to face the way you're going, looking a little ahead so you sit low on screen.
  useEffect(() => {
    if (!fix || !following || !mapReady) return;
    const map = mapRef.current;
    if (!map) return;
    if (screen === 'navigate' && route) {
      const drive = route.mode === 'drive';
      const onLine = !route.straight && progress != null && progress.offRoute < 25;
      let heading: number | null = null;
      if (fix.course != null && (fix.speed ?? 0) > 2.5) heading = fix.course; // moving fast: GPS course is reliable
      else if (onLine) heading = bearing(progress.snapped, pointAlong(route.line, route.cum, progress.along + 30));
      else heading = fix.course ?? compass;
      const lookAhead = drive ? 90 : 30;
      const center = onLine
        ? pointAlong(route.line, route.cum, progress.along + lookAhead)
        : heading != null
          ? offset(fix, heading, lookAhead)
          : fix;
      map.animateCamera(
        { center, heading: heading ?? 0, pitch: drive ? 55 : 35, altitude: drive ? 700 : 350, zoom: drive ? 17 : 18 },
        { duration: 900 },
      );
    } else if (screen === 'browse') {
      fitBox(circleBox(fix, radius), insets.top, snaps[Math.min(sheetIndex, 1)]);
    } else if (screen === 'arrived') {
      map.animateCamera({ center: fix }, { duration: 600 });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fix, following, mapReady, screen, route, progress, radius, sheetIndex === 0]);

  const overview = useCallback(() => {
    if (!route || !progress) return;
    setFollowing(false);
    mapRef.current?.animateCamera({ heading: 0, pitch: 0 }, { duration: 300 });
    const rest = route.straight && fix && selected ? [fix as LatLng, selected.coord] : [progress.snapped, ...route.line.slice(progress.segment + 1)];
    setTimeout(() => fitBox(rest, insets.top + 120, 100 + insets.bottom), 320);
  }, [route, progress, fix, selected, fitBox, insets.top, insets.bottom]);

  // ---------------------------------------------------------------- what to draw
  const pins = useMemo(() => {
    const list = rows.slice(0, MAX_PINS).map((r) => r.place);
    if (selected && !list.some((p) => p.id === selected.id)) list.push(selected);
    return list;
  }, [rows, selected]);

  const routeLine = useMemo(() => {
    if (!route) return null;
    if (route.straight) return fix && selected ? [fix as LatLng, selected.coord] : route.line;
    if (navigating && progress) return [progress.snapped, ...route.line.slice(progress.segment + 1)];
    return route.line;
  }, [route, navigating, progress, fix, selected]);

  const selectedRow = selected && fix ? { dist: distance(fix, selected.coord), bearing: bearing(fix, selected.coord) } : null;

  // ---------------------------------------------------------------- permission states
  if (permission === 'denied' || permission === 'off') {
    return (
      <View style={[styles.center, { backgroundColor: t.bg, padding: 32 }]}>
        <StatusBar style="auto" />
        <Text style={{ fontSize: 56 }}>📍</Text>
        <Text style={[styles.h1, { color: t.text }]}>{permission === 'off' ? 'Location Services are off' : 'Location access needed'}</Text>
        <Text style={[styles.p, { color: t.sub }]}>
          {permission === 'off'
            ? 'Turn on Location Services in Settings › Privacy & Security › Location Services, then come back.'
            : 'Nearby uses your location to show shops, restaurants and places around you, and to guide you to them. It never leaves your phone except to ask the map servers what is nearby.'}
        </Text>
        <Pressable onPress={() => Linking.openSettings()} style={[styles.btn, { backgroundColor: t.accent }]}>
          <Text style={styles.btnText}>Open Settings</Text>
        </Pressable>
        <Pressable onPress={retry} style={{ padding: 14 }}>
          <Text style={{ color: t.accent, fontSize: 16, fontWeight: '600' }}>Try again</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <View style={[styles.fill, { backgroundColor: t.bg }]}>
      <StatusBar style={screen === 'navigate' ? 'light' : 'auto'} />
      <View
        style={styles.fill}
        onTouchStart={(e) => (touch.current = { x: e.nativeEvent.pageX, y: e.nativeEvent.pageY })}
        onTouchMove={(e) => {
          // A real drag or pinch on the map (not a tap on a pin) stops the camera following you.
          const s = touch.current;
          if (!s || !following) return;
          if (Math.hypot(e.nativeEvent.pageX - s.x, e.nativeEvent.pageY - s.y) > 12 || e.nativeEvent.touches.length > 1) setFollowing(false);
        }}
      >
        <MapView
          ref={mapRef}
          style={styles.fill}
          onMapReady={() => setMapReady(true)}
          showsUserLocation
          showsMyLocationButton={false}
          showsPointsOfInterests={false}
          showsCompass={!navigating}
          showsBuildings
          pitchEnabled
          rotateEnabled
          toolbarEnabled={false}
          userInterfaceStyle={t.dark ? 'dark' : 'light'}
          mapPadding={mapPadding}
        >
          {fix && !navigating && screen !== 'preview' ? (
            <Circle center={fix} radius={radius} strokeColor={t.accent + '66'} fillColor={t.accent + '0F'} strokeWidth={1.5} />
          ) : null}

          {routeLine ? (
            <Polyline
              coordinates={routeLine}
              strokeColor={route?.straight ? t.sub : t.accent}
              strokeWidth={route?.straight ? 3 : 7}
              lineDashPattern={route?.straight || route?.mode === 'walk' ? [1, 10] : undefined}
              lineCap="round"
              lineJoin="round"
            />
          ) : null}

          {screen === 'preview' || navigating
            ? selected && <DestinationMarker place={selected} />
            : pins.map((p) => <PlaceMarker key={p.id} place={p} selected={selected?.id === p.id} onPress={select} />)}
        </MapView>
      </View>

      {!fix ? (
        <View style={[styles.finding, { top: insets.top + 12, backgroundColor: t.card }]}>
          <ActivityIndicator color={t.sub} />
          <Text style={{ color: t.text, fontWeight: '600' }}>{permission === 'checking' ? 'Starting…' : 'Finding your location…'}</Text>
        </View>
      ) : null}

      {/* Recenter button, shown once you've moved the map yourself. */}
      {!following && fix && screen !== 'preview' ? (
        <View
          style={[
            styles.floating,
            { bottom: bottomCover + 12 },
          ]}
        >
          <Round
            t={t}
            label="➤"
            a11y="Re-centre on my location"
            onPress={() => {
              setFollowing(true);
              if (screen === 'detail' && selected) fitBox([fix, selected.coord], insets.top, snaps[1]);
            }}
          />
        </View>
      ) : null}

      {screen === 'browse' || screen === 'detail' ? (
        <Sheet
          theme={t}
          snaps={snaps}
          index={sheetIndex}
          onIndex={setSheetIndex}
          header={
            screen === 'browse' ? (
              <ListHeader
                theme={t}
                query={query}
                onQuery={setQuery}
                radius={radius}
                onRadius={setRadius}
                category={category}
                onCategory={setCategory}
                counts={counts}
                total={places.length}
                shown={rows.length}
                loading={loading}
                error={placesError}
                onRetry={() => fix && load(fix, radius)}
                onFocusSearch={() => setSheetIndex(2)}
              />
            ) : null
          }
        >
          {screen === 'detail' && selected ? (
            <PlaceDetail
              theme={t}
              place={selected}
              dist={selectedRow?.dist ?? null}
              bearing={selectedRow?.bearing ?? null}
              mode={mode}
              onMode={changeMode}
              onDirections={directions}
              onClose={closeDetail}
              bottomPad={snaps[2] - snaps[sheetIndex] + insets.bottom + 16}
            />
          ) : (
            <PlaceList
              rows={rows}
              theme={t}
              heading={compass}
              onPress={select}
              bottomPad={snaps[2] - snaps[sheetIndex] + insets.bottom + 16}
              empty={
                !fix
                  ? 'Waiting for your location…'
                  : loading
                    ? 'Looking around you…'
                    : query || category
                      ? 'Nothing matches here. Try a bigger radius.'
                      : 'Nothing found nearby. Try a bigger radius.'
              }
            />
          )}
        </Sheet>
      ) : null}

      {screen === 'preview' && selected ? (
        <RoutePreview
          theme={t}
          place={selected}
          route={route}
          loading={routeLoading}
          error={routeError}
          straight={!!route?.straight}
          mode={mode}
          onMode={changeMode}
          onStart={start}
          onStraight={followCompass}
          onCancel={() => {
            routeReq.current++;
            setRoute(null);
            setRouteLoading(false);
            setScreen('detail');
            fitBox(fix ? [fix, selected.coord] : circleBox(selected.coord, 80), insets.top, snaps[1]);
          }}
          bottomInset={insets.bottom}
        />
      ) : null}

      {screen === 'navigate' ? (
        <>
          <NavBanner
            theme={t}
            progress={progress}
            rerouting={rerouting}
            topInset={insets.top}
            straight={
              route?.straight && fix && selected
                ? { bearing: bearing(fix, selected.coord), heading: fix.course ?? compass }
                : null
            }
          />
          <NavFooter
            theme={t}
            progress={progress}
            voice={voice}
            onVoice={() => {
              if (voice) stopSpeaking();
              setVoice(!voice);
            }}
            onOverview={overview}
            onEnd={endNavigation}
            locked={lockedOk ? 'yes' : isExpoGo ? 'expo-go' : 'no'}
            bottomInset={insets.bottom}
          />
        </>
      ) : null}

      {screen === 'arrived' && selected ? <ArrivedCard theme={t} place={selected} onDone={finish} bottomInset={insets.bottom} /> : null}
    </View>
  );
}

/** The four compass points of a circle: fitting them frames the whole circle. */
function circleBox(c: LatLng, r: number): LatLng[] {
  const dLat = r / 111320;
  const dLon = r / (111320 * Math.cos((c.latitude * Math.PI) / 180));
  return [
    { latitude: c.latitude + dLat, longitude: c.longitude },
    { latitude: c.latitude - dLat, longitude: c.longitude },
    { latitude: c.latitude, longitude: c.longitude + dLon },
    { latitude: c.latitude, longitude: c.longitude - dLon },
  ];
}

/** Move a point `m` metres in direction `deg`. */
function offset(p: LatLng, deg: number, m: number): LatLng {
  const b = (deg * Math.PI) / 180;
  return {
    latitude: p.latitude + (m * Math.cos(b)) / 111320,
    longitude: p.longitude + (m * Math.sin(b)) / (111320 * Math.cos((p.latitude * Math.PI) / 180)),
  };
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  h1: { fontSize: 22, fontWeight: '700', marginTop: 12, textAlign: 'center' },
  p: { fontSize: 16, lineHeight: 22, textAlign: 'center', marginTop: 10 },
  btn: { marginTop: 24, height: 50, paddingHorizontal: 28, borderRadius: 13, justifyContent: 'center' },
  btnText: { color: '#fff', fontSize: 17, fontWeight: '700' },
  finding: {
    position: 'absolute',
    alignSelf: 'center',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingHorizontal: 16,
    height: 40,
    borderRadius: 20,
    shadowColor: '#000',
    shadowOpacity: 0.15,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 2 },
  },
  floating: { position: 'absolute', right: 16 },
});
