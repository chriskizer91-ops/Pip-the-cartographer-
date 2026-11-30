# Room file format (version 1)

A room is one small text file (JSON) ending in `.room.json`. The level builder writes it and the game reads it, both through the same code in `shared/room.js`, so a room plays exactly the way it was built.

**Units:** one grid square is one metre, the same unit the models use (Pip stands about 2.5 squares tall to his ear tips, an oak about 4). `x` runs left to right, `z` runs top to bottom on the builder's map. Positions are in squares and can have decimals (`12.5` is the middle of square 12).

## A whole room

```json
{
  "format": "pip-room",
  "version": 1,
  "id": "meadow-01",
  "name": "Clover Meadow",
  "type": "clover_meadow",
  "size": [48, 48],
  "ground": [
    "gggggggggggggggggggggggggggggggggggggggggggggggg",
    "ggggggggggggggggddddgggggggggggggggggggggggggggg",
    "... one line of letters per row of squares ..."
  ],
  "walls": [
    "........###########.....",
    "........#.....x....#....",
    "... one line per row: . nothing, # wall, - low wall, x cracked wall ..."
  ],
  "height": [],
  "shapes": [],
  "props":  [ { "k": "oak", "x": 12.5, "z": 8.5, "rot": 90, "s": 1.0, "seed": 101 } ],
  "foes":   [ { "k": "thornbug", "x": 30.5, "z": 20.5, "patrol": [26, 16, 10, 10] } ],
  "items":  [ { "k": "coin", "x": 14, "z": 37.5 }, { "k": "star_compass", "x": 11, "z": 38, "hidden": true } ],
  "chests": [ { "x": 35.5, "z": 11.5, "rot": 0, "holds": "ember_acorn" } ],
  "traps":  [ { "k": "spikes", "x": 22.5, "z": 26.5 } ],
  "secrets": [],
  "start":  { "x": 24.5, "z": 40.5, "face": 180 },
  "exits":  []
}
```

| Field | What it means |
|---|---|
| `type` | The room type. It picks the sky, the far mountains, the near hills and the fog colour. One of `clover_meadow`, `mirror_creek`, `amber_woods`, `glowcap_hollow`, `windmill_ridge`. |
| `size` | Width and depth in squares. 16 to 128 each. New rooms are 48 × 48. |
| `ground` | The map itself: one line per row, one letter per square, so the file reads like a picture of the room. |
| `props` | Scenery. `k` is the kind, `rot` is the turn in degrees, `s` is the size (1 = normal), `seed` makes each tree's shape a little different. |
| `foes` | Enemies. `patrol` is the box it wanders in: left, top, width, depth, in squares. |
| `walls` | Walls, drawn the same way as the ground: one line per row, one letter per square. `.` nothing, `#` wall (3 squares high), `-` low wall (1 square high), `x` cracked wall. A cracked wall looks like a wall with cracks and breaks after three sword swings, so it's the way to hide a secret room. Walls go see-through near Pip, so they never hide him from the camera. |
| `items` | Treasure to pick up: `coin`, `ember_acorn`, `gale_feather`, `glowcap_lantern`, `thistle_shield`, `star_compass`. `"hidden": true` keeps it invisible until Pip comes within about 2½ squares. |
| `chests` | `holds` is `coins` (5 coins) or one of the findables. Swing at a chest to open it. A chest can be `hidden` too. |
| `traps` | `spikes`: one square of floor spikes that come up for one second in every three. Pip loses a heart if he's standing on them, unless he's rolling. |
| `start` | Where Pip appears, and which way he faces in degrees (0 = towards the top of the map, 180 = towards the camera). |

**Ground letters:** `g` grass, `d` dirt, `c` cobblestone, `b` creek bank, `p` planks, `l` autumn leaves, `m` mushroom soil, `w` water.

**Prop kinds:** `oak`, `pine`, then later `bush`, `rock`, `fence`, `signpost`, `mushroom` (bounce), `torch`, `windmill`.

## Filled in by later steps (empty lists until then)

| Field | Will hold |
|---|---|
| `height` | Raised ground: one line per row, one digit per square, each step half a square high (`0` flat, `4` two squares up). Cliffs are where neighbouring digits jump by 2 or more. |
| `shapes` | Boxes and outlines drawn on the grid (`raise`, `cliff`, `pond`, `path`). The builder turns them into the `ground` and `height` letters, and keeps them so you can still drag and resize them. |
| `secrets` | Cracked boulders out in the open: `{ "x", "z", "hides": "gale_feather" }`. (Cracked walls already cover secret rooms.) |
| `exits` | `{ "x", "z", "w", "d", "to": "creek-01", "arrive": "west" }`: a box Pip walks into, the room it leads to, and which entry point he arrives at. |

## The world map file

The branching map of rooms is a second file, `world.json`:

```json
{
  "format": "pip-world",
  "version": 1,
  "start": "meadow-01",
  "rooms": [ { "id": "meadow-01", "file": "rooms/meadow-01.room.json", "at": [0, 0] } ],
  "links": [ ["meadow-01", "east", "creek-01", "west"] ]
}
```

`at` is where the room's card sits on the room-map screen. Each link joins an exit of one room to an entry point of another.

## Rules the loader enforces

- Missing lists count as empty, and unknown letters count as grass, so an older or hand-edited file still loads.
- A newer `version` than the game knows is refused with a plain message, not a crash.
- Anything placed outside the room is pulled back inside the edge.
