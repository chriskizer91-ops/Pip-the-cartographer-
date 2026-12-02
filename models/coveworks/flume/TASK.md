# Task card: Water flume section

- Group: `coveworks` (helpers: `coveworksInit`, `makeCoveworksMat`, `coveworksMesh`, `coveworksPivot`, ...)
- Folder: `models/coveworks/flume/` (work only here)
- Key: `flume`   Make function: `makeFlume()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K2_cove_structures_kit.png` — middle row, MIDDLE object (a raised wooden trough on trestles)
- Size: 4 m long; sections tile end to end along z. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 400
- Atlas tile: 256 x 256
- Moves and parts: open top so the level can run water in it: report userData.channel = { y (inside floor height), w (inside width) }. The trough must tile seamlessly end to end (ends flush at z = -2 and +2). The drawn water spilling out of the end is an optional separate fx piece "spill" the level can show at the last section.
- Closest finished examples: models/builds
