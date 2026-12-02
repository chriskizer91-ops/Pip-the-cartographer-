# Task card: Stone arch footbridge

- Group: `coveworks` (helpers: `coveworksInit`, `makeCoveworksMat`, `coveworksMesh`, `coveworksPivot`, ...)
- Folder: `models/coveworks/archbridge/` (work only here)
- Key: `archbridge`   Make function: `makeArchBridge()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K2_cove_structures_kit.png` — top row, MIDDLE object
- Size: 8 m span. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 1,500
- Atlas tile: 512 x 512
- Moves and parts: the deck is walkable: report its top as userData.floor = { profile: [[z, y], ...] (along the span, 8-12 points), w } since it arches; railings are part of it.
- Closest finished examples: models/builds
