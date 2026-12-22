# Adding ships

Not built yet. This is the plan, so nothing done now gets in its way.

## How ships would play
- New unit type **Ship**. It sits in a **sea lane**: a third row beside the land rows, with up to three slots a side.
- Ships never enter the frontline, so they can't hold it. They support the fight on land from the sea.
- Ships can attack any enemy ship, any unit in the frontline, or the enemy HQ when your side holds the frontline.
- Ships can be hit by aircraft, artillery, missiles and other ships. Tanks and infantry can't reach them.
- Submarines are hidden until they attack. Only destroyers, frigates and helicopters can attack a submarine.
- The sea lane is only there on **coastal battlefields**. In a match without one, ship cards can't be in the deck.

## What each part of the game needs
| Part | Change |
|---|---|
| `Rules/FLRules` | `EType::Ship`, a `Sea` list for each player, a deploy zone, and targeting in the places that now check for the frontline and support line |
| `Rules/FLCards.inl` | Ship cards. Same columns as now |
| `FLTable` | A third row of card positions, on the left of the board |
| `FLUnits` | `EFLMove::Sail`: rides the waves, leaves a wake, sinks by the bow when destroyed |
| `FLFight`, `FLOrder` | A sea stage next to the land stage. Both already ask for the ground height, so the sea can answer with its waves |
| `Blender` | Coast and sea terrain, and one model for each class of ship, built from reference photos |

## Order of work
1. Rules and tests, with ship cards playable on a plain sea lane.
2. Coastal battlefield and water.
3. Ship models: destroyer first, then frigate, carrier and submarine.
4. Fight scenes: naval gun, missile launch, torpedo, air attack on a ship.

To decide before step 1: whether every match has a sea lane, or only coastal battlefields.
