# Frontline Command

A modern-day military card game, being rebuilt as a downloadable game in C++ and Unreal Engine.

| Folder | What it is | State |
| --- | --- | --- |
| `Unreal/Source/FrontlineCommand/Rules` | The full game rules and computer opponent in plain C++ | Done, tested |
| `Tests` | Replays 400 games to check the C++ rules against the original version. Run `Tests/run.sh` | Done |
| `Blender` | Scripts that build the table, battlefield, HQs, cards and unit plates | In progress |
| `Art` | Card photos, flags, font, and credits for photos and models | In progress |
| Unreal project | Board, camera, input, effects, menus, packaging | Not started |

`Blender/assets.py` downloads the third-party vehicle models listed in `Art/model_credits.json`; they are not stored here.
`Blender/vehicles.py` holds the earlier hand-built vehicles.
