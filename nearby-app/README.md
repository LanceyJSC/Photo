# Nearby (iPhone + Android)

Expo / React Native app that shows what's around you (restaurants, cafés, bars, shops, groceries, sights, parks, pharmacies, ATMs, hotels…) within a short radius. The list and map update as you move. Tap a place for details, then **Directions → Go** for live turn-by-turn guidance on foot, by bike or by car.

## Run it on your iPhone

1. Install **Expo Go** from the App Store.
2. On a computer: `cd nearby-app && npm install && npx expo start`
3. Scan the QR code with the iPhone Camera app. Allow location access when asked.

Your phone and computer need to be on the same Wi-Fi. If they aren't, use `npx expo start --tunnel`.

## What it does

- **Live position**: the map follows you and keeps the search circle (250 m / 500 m / 1 km / 2 km) framed. Places are fetched again once you've walked a good part of the radius, so the list stays current while you walk.
- **Nearby list**: sorted by distance, with walking time and a small arrow that points towards each place from the way your phone is facing. Filter by category or search by name, type or cuisine.
- **Place details**: type, cuisine, address, opening hours, phone and website when they're known, plus a button to open the place in Apple Maps.
- **Navigation**: the route is drawn on the map, and the map turns to face your direction of travel. A banner shows the next turn and its distance, and a bar shows your arrival time and the distance left. Turns are spoken aloud and buzz the phone; the 🔊 button mutes the voice. If you go off the route, it re-plans from where you are. The screen stays on, and it tells you when you've arrived.
- **No route available?** Choose **Follow a compass arrow**: an arrow that always points at the place.

## Where the data comes from

- **Places**: [OpenStreetMap](https://www.openstreetmap.org) through the public Overpass API, with two backup servers in case the first is busy.
- **Routes**: OSRM routing servers run by FOSSGIS (the ones openstreetmap.org uses), with separate walking, cycling and driving profiles.

Both are free and need no API key. They're community servers meant for light personal use. If you publish the app to many users, move to a paid or self-hosted provider.

## Limits

- Guidance runs while the app is open (the screen stays on during navigation). Guidance with the phone locked needs background location, which Expo Go can't do. It would need a development build (`eas build`) and the `isIosBackgroundLocationEnabled` option of the `expo-location` plugin.
- How complete the places are depends on OpenStreetMap coverage in your area. City centres are usually very good; opening hours and phone numbers are patchier.

## Code

| File | What it does |
|---|---|
| `App.tsx` | Screens (browse → details → route preview → navigating → arrived), map and camera |
| `src/useLocation.ts` | Permission, live GPS position and compass |
| `src/places.ts` | Overpass query, categories, parsing |
| `src/routing.ts` | Route fetching, turn instructions |
| `src/useNavigator.ts` | Progress along the route, next turn, voice prompts, re-routing, arrival |
| `src/geo.ts` | Distances, bearings, snapping to the route, units (miles in the US/UK, metres elsewhere) |
| `src/components/` | Bottom sheet, list, place card, navigation banner and footer |

Checks: `npx tsc --noEmit` and `npx expo lint`.
