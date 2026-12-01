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
  "height": [
    "000000000022222222000000",
    "... one digit per square: 0 flat, each step half a square up ..."
  ],
  "shapes": [],
  "props":  [ { "k": "oak", "x": 12.5, "z": 8.5, "rot": 90, "s": 1.0, "seed": 101 } ],
  "foes":   [ { "k": "thornbug", "x": 30.5, "z": 20.5, "patrol": [26, 16, 10, 10] } ],
  "items":  [ { "k": "coin", "x": 14, "z": 37.5 }, { "k": "star_compass", "x": 11, "z": 38, "hidden": true } ],
  "chests": [ { "x": 35.5, "z": 11.5, "rot": 0, "holds": "ember_acorn" } ],
  "traps":  [ { "k": "spikes", "x": 22.5, "z": 26.5 } ],
  "secrets": [],
  "start":  { "x": 24.5, "z": 40.5, "face": 180 },
  "exits":  [ { "side": "e", "at": 22, "w": 4 } ]
}
```

| Field | What it means |
|---|---|
| `type` | The room type. It picks the sky, the far mountains, the near hills and the fog colour. One of `clover_meadow`, `mirror_creek`, `amber_woods`, `glowcap_hollow`, `windmill_ridge`. |
| `size` | Width and depth in squares. 16 to 128 each. New rooms are 48 × 48. |
| `ground` | The map itself: one line per row, one letter per square, so the file reads like a picture of the room. |
| `props` | Scenery. `k` is the kind, `rot` is the turn in degrees, `s` is the size (1 = normal), `seed` makes each tree's shape a little different. A `sign` also has `text`, which Pip reads when he walks up to it. |
| `height` | Raised ground: one line per row, one digit per square. Each step is half a square high (`0` flat, `4` two squares up). Pip walks up 1 step, jumps up 2, and a bounce mushroom throws him up to about 6. |
| `exits` | Paths out of the room, at most one per edge. `side` is `n`, `s`, `e` or `w`; `at` is how many squares from the left (north and south edges) or the top (east and west) the gap starts; `w` is how wide it is (2 to 10). |
| `foes` | Enemies. `patrol` is the box it wanders in: left, top, width, depth, in squares. |
| `walls` | Walls, drawn the same way as the ground: one line per row, one letter per square. `.` nothing, `#` wall (3 squares high), `-` low wall (1 square high), `x` cracked wall. A cracked wall looks like a wall with cracks and breaks after three sword swings, so it's the way to hide a secret room. Walls go see-through near Pip, so they never hide him from the camera. |
| `items` | Treasure to pick up: `coin`, `ember_acorn`, `gale_feather`, `glowcap_lantern`, `thistle_shield`, `star_compass`. `"hidden": true` keeps it invisible until Pip comes within about 2½ squares. |
| `chests` | `holds` is `coins` (5 coins) or one of the findables. Swing at a chest to open it. A chest can be `hidden` too. |
| `traps` | `spikes`: one square of floor spikes that come up for one second in every three. Pip loses a heart if he's standing on them, unless he's rolling. |
| `start` | Where Pip appears, and which way he faces in degrees (0 = towards the top of the map, 180 = towards the bottom, where the camera starts; the player can turn the camera after that). |

**Ground letters:** `g` grass, `d` dirt, `c` cobblestone, `b` creek bank, `p` planks, `l` autumn leaves, `m` mushroom soil, `w` water.

**Prop kinds:** `oak`, `pine`, `bush`, `rock`, `mushroom` (bounce), `fence`, `sign`, `torch`, `windmill`.

**Water** (`w`) sits a little below its bank and can't be walked in. Paint planks (`p`) across it to make a bridge.

## Filled in by later steps (empty lists until then)

| Field | Will hold |
|---|---|
| `shapes` | Boxes and outlines drawn on the grid (`raise`, `cliff`, `pond`, `path`). The builder turns them into the `ground` and `height` letters, and keeps them so you can still drag and resize them. |
| `secrets` | Cracked boulders out in the open: `{ "x", "z", "hides": "gale_feather" }`. (Cracked walls already cover secret rooms.) |

## The world map file

The whole branching map is one file, `*.world.json`. Rooms sit on a grid of map squares, like pages of an atlas:

```json
{
  "format": "pip-world",
  "version": 1,
  "name": "Pip's World",
  "start": "meadow-1",
  "rooms": [
    { "id": "meadow-1", "at": [0, 0], "room": { "format": "pip-room", "...": "the whole room file" } },
    { "id": "mirror-creek", "at": [1, 0], "room": { "...": "..." } }
  ]
}
```

- `at` is the room's map square: `[column, row]`. Up to 20 rooms.
- Two rooms side by side are joined when both have an exit on the edges that face each other (east of one, west of the other). Walk out of one and Pip walks into the other, arriving just inside its matching exit. There is no separate list of links to keep in step.
- `start` is the room the journey begins in.
- Each room is a complete room file, so a room can still be saved and opened on its own.

## Rules the loader enforces

- Missing lists count as empty, and unknown letters count as grass, so an older or hand-edited file still loads.
- A newer `version` than the game knows is refused with a plain message, not a crash.
- Anything placed outside the room is pulled back inside the edge.
