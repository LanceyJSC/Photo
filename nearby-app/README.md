# Nearby (iPhone + Android)

Expo / React Native app that shows what's around you (restaurants, cafés, bars, shops, groceries, sights, parks, pharmacies, ATMs, hotels…) within a short radius. The list and map update as you move. Tap a place for details, then **Directions → Go** for live turn-by-turn guidance on foot, by bike or by car.

## Run it on your iPhone

There are two ways. **Expo Go** is the quick way to try the app, but it stops guiding when the phone locks. **Installing the app itself** keeps guidance going with the phone locked or in your pocket.

### Quick try with Expo Go (stops when the phone locks)

1. Install **Expo Go** from the App Store.
2. On a computer: `cd nearby-app && npm install && npx expo start`
3. Scan the QR code with the iPhone Camera app. Allow location access when asked.

Your phone and computer need to be on the same Wi-Fi. If they aren't, use `npx expo start --tunnel`.

### Install the app itself (keeps guiding when locked)

Apple only lets apps run in the background when they're installed as their own app, not inside Expo Go. Pick one:

**A. No Mac needed, using a paid Apple Developer account ($99/year).** The build runs in Expo's cloud:

```bash
cd nearby-app && npm install
npx eas-cli@latest login                 # free Expo account
npx eas-cli@latest device:create         # register your iPhone: open the link it shows on the phone
npx eas-cli@latest build --profile preview --platform ios
```

When the build finishes, open the link or QR code it gives you on your iPhone to install Nearby. On iOS 16 and later, turn on **Settings › Privacy & Security › Developer Mode** the first time.

**B. With a Mac and Xcode, using a free Apple ID.** Plug the iPhone into the Mac, then:

```bash
cd nearby-app && npm install
npx expo run:ios --device --configuration Release
```

With a free Apple ID, Apple makes the app stop opening after 7 days. Run the command again to reinstall it.

Before either build, change `ios.bundleIdentifier` in `app.json` from `com.example.nearby` to something of your own, e.g. `com.yourname.nearby`.

## What it does

- **Live position**: the map follows you and keeps the search circle (250 m / 500 m / 1 km / 2 km) framed. Places are fetched again once you've walked a good part of the radius, so the list stays current while you walk.
- **Nearby list**: sorted by distance, with walking time and a small arrow that points towards each place from the way your phone is facing. Filter by category or search by name, type or cuisine.
- **Place details**: type, cuisine, address, opening hours, phone and website when they're known, plus a button to open the place in Apple Maps.
- **Navigation**: the route is drawn on the map, and the map turns to face your direction of travel. A banner shows the next turn and its distance, and a bar shows your arrival time and the distance left. Turns are spoken aloud and buzz the phone; the 🔊 button mutes the voice. If you go off the route, it re-plans from where you are. The screen stays on, and it tells you when you've arrived.
- **With the phone locked** (installed app only): you keep getting spoken turns (music is briefly lowered, like Apple Maps), and each turn appears as a notification on the lock screen. Re-routing and arrival still work. iOS shows a blue location pill at the top of the screen while this runs; tap it to come back to the map. Tracking stops as soon as you arrive or tap End. The bar at the bottom says **🔒 Keeps guiding when locked** when this is active.
- **No route available?** Choose **Follow a compass arrow**: an arrow that always points at the place.

## Where the data comes from

- **Places**: [OpenStreetMap](https://www.openstreetmap.org) through the public Overpass API, with two backup servers in case the first is busy.
- **Routes**: OSRM routing servers run by FOSSGIS (the ones openstreetmap.org uses), with separate walking, cycling and driving profiles.

Both are free and need no API key. They're community servers meant for light personal use. If you publish the app to many users, move to a paid or self-hosted provider.

## Limits

- In Expo Go, guidance stops when the phone locks (see above for installing the app itself).
- How complete the places are depends on OpenStreetMap coverage in your area. City centres are usually very good; opening hours and phone numbers are patchier.
- The lock screen shows notifications for turns, not a live-updating card like Apple Maps. That kind of card (a Live Activity) needs a separate native iOS widget written in Swift.

## Code

| File | What it does |
|---|---|
| `App.tsx` | Screens (browse → details → route preview → navigating → arrived), map and camera |
| `src/useLocation.ts` | Permission, live GPS position and compass |
| `src/background.ts` | Background location task for navigation, lock-screen turn alerts, voice |
| `src/places.ts` | Overpass query, categories, parsing |
| `src/routing.ts` | Route fetching, turn instructions |
| `src/useNavigator.ts` | Progress along the route, next turn, voice prompts, re-routing, arrival |
| `src/geo.ts` | Distances, bearings, snapping to the route, units (miles in the US/UK, metres elsewhere) |
| `src/components/` | Bottom sheet, list, place card, navigation banner and footer |

Checks: `npx tsc --noEmit` and `npx expo lint`.
