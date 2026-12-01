# Task card: Leaning palm

- Group: `palms` (helpers: `palmsInit`, `makePalmsMat`, `palmsMesh`, `palmsPivot`, ...)
- Folder: `models/palms/leaningpalm/` (work only here)
- Key: `leaningpalm`   Make function: `makeLeaningPalm()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K1_tropical_plant_kit.png` — top row, MIDDLE
- Size: about 6 m tall, leaning about 5 m out. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 400
- Atlas tile: 256 x 256
- Moves and parts: fronds sway; the trunk top is a walkable ramp: userData.line = { a: [x,y,z] base end, b: [x,y,z] crown end, w: walkable width } along the trunk top. Coconuts a separate piece.
- Closest finished examples: models/flora
