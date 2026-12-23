# Frontline Command

A modern-day military card game, being rebuilt as a downloadable game in C++ and Unreal Engine.

| Folder | What it is | State |
| --- | --- | --- |
| `Unreal/Source/FrontlineCommand/Rules` | The full game rules and computer opponent in plain C++ | Done, tested |
| `Tests` | `run.sh` replays 400 games to check the C++ rules against the original version; `fights/run.sh` checks the fight scenes | Done |
| `Blender` | Scripts that build the battlefield, HQs, vehicles, cards and unit plates | In progress |
| `Art` | Card photos, flags, font, and photo credits | In progress |
| `Unreal` | The game: battlefield, cards, camera, fights, effects, sound and menus | Runs on a Mac in Unreal 5.8, fight scenes included |
| `Progress` | Pictures taken from the running game | Up to date |

## Design rules

- It is a card game first. Units on the board are their photo cards; 3D vehicles appear only while units fight.
- Card photos are real photographs, credited in `Art/photos/credits.json`.
- All vehicles, aircraft and weapons are built for this game in Blender, from reference photos. Ground, rocks, plants and brick come from free CC0 scans; see `CREDITS.md`.
- Sounds are real recordings matched to the unit: a tank gun for a tank, rotor and cannon for an attack helicopter, and so on. The game has its own music.
- New cards and factions are added as data, not code.

## The battle film

Every match is written down as it is played (`FLReplay.h`: each card, move, hit and loss). During play a fight is only a quick hit on the cards. When the match is over the player can watch the battle that really happened, fought again on one life-size battlefield three kilometres across:

- `FLReplay` turns the record into a battle, step by step at 24 steps a second: vehicles find their way round houses, trees, wrecks and each other, soldiers run, kneel, fire, duck and fall, aircraft fly in and are shot down where the match says so. The same match and number always give the same battle.
- `FLTheatre` first plays the whole battle through unseen on a thread of its own, which takes a second or two. `FLDirector` then knows every hit in advance and plans the camera shots, with a new number for every showing, so no two showings are filmed alike. Nothing is rendered or stored: the film is played live.
- Three views, at any moment: Film (the director's shots), Command (from above, as in a strategy game) and Free (fly, turn and zoom anywhere).
- `FLLand` knows the ground, `FLMen` moves the soldiers' bones (`Content/Data/moves.bin`, made by `Blender/motion.py` from recorded human movement), `FLFx` draws fire and smoke.
- `Tests/battle/run.sh` fights battles without Unreal and looks for anything overlapping, stuck or out of the picture. `Blender/film_battle.py` pictures moments from one.
- Before the film starts, a second thread plays the whole battle through, plans the shots and rehearses them: every camera place is tried against what is about to happen, so that a loss is in the picture, nothing stands before the lens and the camera need not swing round. Losses are staged one after another where the battle allows it.
- `./build_mac.command demo -FLWatch -FLHits` takes three pictures of every vehicle and aircraft lost (`hit_*.png`; `-FLFor=60` for a minute only, `-FLMine=0..3 -FLTheirs=0..3` chooses the nations). Examples: `Docs/watch/losses`.
- `./build_mac.command demo -FLWatch` plays a match, then films its battle in all three views (`Unreal/Saved/Demo/watch_*.png`).

## Unreal project

`Unreal/FrontlineCommand.uproject` targets Unreal Engine 5.8. On a Mac with Unreal and Xcode installed:

```
cd frontline-command/Unreal
./build_mac.command          # compile, import the assets, then let the computer play itself and save pictures
./build_mac.command play     # play it
./build_mac.command package  # make a stand-alone app in Unreal/Packaged
```

- `code`, `assets` and `demo` run those steps one at a time. The demo pictures go to `Unreal/Saved/Demo`, with `speed.txt` saying how smoothly each kind of shot ran. `demo -FLShow` films a set list of staged fights and card scenes covering every kind of vehicle; adding `-FLNoShots` saves no pictures, which gives a fairer speed reading.
- `Import/import_assets.py` runs inside Unreal and makes everything under `Content/FL`, which is not stored in git. It checks the scale and direction of the models and ends with `FLIMPORT DONE` when all is well.
- The game starts in Unreal's empty map; the code builds the battlefield. `FLScene` is the landscape and light, `FLTable` runs the match, camera and fights, `FLCard` is a card, `FLFx` the smoke and explosions, `FLHud` the menus, and `Rules/` the rules.
- `FLUnits.h` says which model and sounds each unit uses in a fight.
- `FLFight` directs each fight, with `FLBattle` running the wider battle behind it (tank platoons, artillery, supplies, a gunship, wrecks): the camera shots, driving, aiming, firing and wrecks. `FLOrder` films cards that are not fights: supplies, fortifying, missile strikes, barrages, mines. `FLDoom` destroys vehicles: ammunition burning out, the blast, thrown turrets and parts. `FLFx` draws fire and smoke. `FLRig` moves a vehicle's turret, gun, wheels and tracks, using the `rig_*.txt` files that `Blender/export.py` writes.
- `Tests/fights/run.sh` plays hundreds of match-ups without Unreal. `Blender/film_fight.py` renders moments from one.

### Rebuilding the game files

- `Blender/export.py <name ...>` makes the models and textures in `Unreal/Import` and the grass, rock and tree positions in `Unreal/Content/Data`. `Blender/check_export.py` renders them back as a check.
- `Tools/get_scans.py <cache>` then `Blender/nature.py <cache> scans masks edge ruins trees grass bags scatter` builds the battlefield from scanned surfaces, with grass modelled blade by blade, woven sandbags and brick walls broken brick by brick. Run `scatter` again after `export.py props`, which writes the older layout.
- `Blender/uniform.py` drapes a real cloth uniform over a body (saved in `uniform.npz`); `Blender/soldier.py <MakeHuman data> all <us|uk|ru|cn>` dresses and poses each nation's infantry, and `at` makes the anti-tank teams.
- `Blender/rounds.py all Sky poles` makes shells, missiles, wreckage, the sky dome and the roadside poles. Run `poles` again after `nature.py scatter`.
- `Blender/command.py <us|uk|ru|cn>` builds each nation's field headquarters.
- `Blender/gamelook.py` pictures any exported model in daylight exactly as the game receives it. Use it to compare with photographs.
- `Tools/make_grain.py` draws the grain (`T_Grain_M`) that gives distant fields clumps and patches (`Land.usf`) and smoke its ragged edges (`Smoke.usf`).
- `Tools/make_pyro.py` simulates every fire, explosion, muzzle blast and smoke cloud in 3D and films them (`T_Pyro_*`), with separate light from each side so the game can light them by its own sun.
- `Blender/country.py <cache> land cards trees farm places` builds the 2.5 km of countryside round the battlefield: fields, woods, villages, pylons (`Content/Data/country.bin`).
- Vehicles: `abrams.py`, `t90.py`, `armour.py` (other tanks and guns), `carriers.py`, `launchers.py` (rocket and missile launchers, supply truck), `jets.py`, `helicopters.py`. `airparts.py` holds the cockpits, intakes and rotor heads aircraft share. Canopies are clear: they are exported as `SM_<name>_Glass` and drawn with `M_Canopy`.
- `Blender/parts.py` holds the hatches, sights, wheels, tools and stowage that the vehicle models share.
- `Blender/theatre.py`, `village.py` and `country.py` build the life-size battlefield: 36 pieces of land, river, village, woods and the hills beyond.
- `Blender/troops.py <MakeHuman data> make <us|uk|ru|cn><0|1>` makes each nation's soldiers with their skeletons, `arm <nation>` their weapons; `camo.py` draws the four camouflage patterns. `light.py` makes the lighter soldiers and trees for the distance, and the parachute.
- `Tests/import/check.py` runs the import script without Unreal to see that every model gets its paint, `Tests/import/shaders.sh` compiles the ground and water shaders, and `Tests/compile/run.sh` reads the table and film code with a compiler.
- `Tools/build_cards.py` paints the card faces from the card table and `Art/photos`.

## Sounds

`Tools/build_sounds.py` builds `Art/sounds` from real recordings (CC0 or CC BY); every clip is credited in `Art/sounds/credits.json`. `Art/music` holds the menu and battle music.
