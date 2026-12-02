# Task card: Sluice gate with crank

- Group: `coveworks` (helpers: `coveworksInit`, `makeCoveworksMat`, `coveworksMesh`, `coveworksPivot`, ...)
- Folder: `models/coveworks/sluice/` (work only here)
- Key: `sluice`   Make function: `makeSluiceGate()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K2_cove_structures_kit.png` — middle row, LEFT object
- Size: 3 m wide. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 600
- Atlas tile: 256 x 256
- Moves and parts: the gate is its own piece and slides up and down (userData.setGate(0..1), 1 = fully up); the crank wheel is its own piece and turns as the gate moves. play("open") / play("close") run it over about 2 s.
- Closest finished examples: models/builds
