# Live Training, version 2

Blender build of the Live Training area (plot 272 x 617 m, 11 numbered lanes on one straight gravel road). Every lane is a real kind of place with full floor plans. The training part around it (portals, start points, start panels, number walls, light lines, fences) is the same in every lane.

Status: concept. **Not approved, not exported, nothing in the game.** All blueprint files say `"approved": false`.

## What is where

| File | What it does |
|---|---|
| `plan.py` | rooms, doors, windows, stairs; checks the DVW rules |
| `buildings.py` | floor plans of lanes 2 to 11 |
| `town.py`, `town_plots.py`, `mock_town_plots.json` | house plans, streets and plots of the Mock Town (lane 1) |
| `build_plan.py`, `roofs.py`, `facades.py`, `furnish.py`, `props.py` | turn a plan into a building with roof, front, furniture |
| `lanes.py`, `town_lane.py` | everything that stands in each lane |
| `dvw.py`, `screens.py` | the DVW part: portals, start points, signs, lights, fences, start panel |
| `site_ground.py`, `site_smooth.py`, `nature.py` | gravel roads, ground, slabs, grass, stand-in trees |
| `kit.py`, `textures.py`, `coplanar.py` | mesh helper, materials, removal of overlapping surfaces |
| `render.py`, `shots.py` | light, camera and the list of pictures |
| `check_plans.py`, `check_build.py` | rule check of the plans, and check of the finished scene (names, glass, triangles, flicker, things that float) |
| `sheets.py`, `site_plan.py` | blueprint sheets (PNG, SVG, JSON) of every building, with its furniture, and of the whole area |
| `SOURCES.md` | real sizes with their sources, and what is unchecked |

## Run it

Needs Python with `bpy` 5.2, `numpy`, `opencv-python`, `pillow` and `shapely` 2.

```
python textures.py tex                             # makes every texture, once
python check_plans.py                              # door, stair and room rules on every plan
python sheets.py blueprints                        # one sheet per building; for the Mock Town a map and a book with all 129 buildings
python build.py --out out --save live_training.blend --check out/check.json      # also writes out/layout.json
python site_plan.py out/layout.json blueprints     # one sheet of the whole area
python build.py --out out --lanes 5 --shots 05_front,05_lobby --size 1600x900 --samples 40
```

Set `LT_TEX` to keep the textures in another folder than `tex`.

The saved file opens in daylight and has one camera for every picture (`cam_01_plaza` and so on). Keep the `tex` folder it writes beside it.

## For the game export

- Doors are `door_slot_*`: put the game door there, 1.00 x 2.30 m. Nothing else has "door" or "leaf" in its name.
- The collection `backdrop` (treetops and hills far away), the cameras and the sun are only there for the pictures. Do not export them.
- Trees in Blender are stand-ins. `blueprints/tree_spots.json` lists every tree position (`build.py` writes it to its out folder), so the game's own trees can go there.
- Colors in `kit.py` are plain daylight estimates of the picked materials. Colors set with `Material.SetColor` came out too strong in the game before, so check them there first.
- Run `check_build.py` through `--check` before any export. Flicker, name, glass and floating faults must be 0.
