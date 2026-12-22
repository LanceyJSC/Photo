# Frontline Command

A modern-day military card game, being rebuilt as a downloadable game in C++ and Unreal Engine.

| Folder | What it is | State |
| --- | --- | --- |
| `Unreal/Source/FrontlineCommand/Rules` | The full game rules and computer opponent in plain C++ | Done, tested |
| `Tests` | Replays 400 games to check the C++ rules against the original version. Run `Tests/run.sh` | Done |
| `Blender` | Scripts that build the table, battlefield, HQs, cards and unit plates | In progress |
| `Art` | Card photos, flags, font, and photo credits | In progress |
| Unreal project | Board, camera, input, effects, menus, packaging | Not started |

## Design rules

- It is a card game first. Units on the board are their photo cards; 3D vehicles appear only while units fight.
- Card photos are real photographs, credited in `Art/photos/credits.json`.
- All 3D models are built for this game in Blender, from reference photos.
- Sounds are real recordings matched to the unit: a tank gun for a tank, rotor and cannon for an attack helicopter, and so on. The game has its own music.
- New cards and factions are added as data, not code.

## Sounds

`Tools/build_sounds.py` builds `Art/sounds` from real recordings (CC0 or CC BY); every clip is credited in `Art/sounds/credits.json`.
