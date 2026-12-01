# Task card: Watermill

- Group: `coveworks` (helpers: `coveworksInit`, `makeCoveworksMat`, `coveworksMesh`, `coveworksPivot`, ...)
- Folder: `models/coveworks/watermill/` (work only here)
- Key: `watermill`   Make function: `makeWatermill()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/H1_watermill.png` — four views: top-left front, top-right side with the wheel, bottom-left back, bottom-right three-quarter
- Size: 9 x 7 m footprint, 8 m tall to the ridge (the weathervane sits above). Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 4,000 (ceiling 8,000)
- Atlas tile: 1024 x 1024
- Moves and parts: the waterwheel is its own piece on its axle (turns; userData.wheelSpeed in radians per second, set by the level, default 0.6); lit windows glow; the front door is its own piece on a hinge pivot (play("open") / play("close")); the little weathervane balcony on the ridge is a floor Pip stands on (userData.floor). The falling water drawn on the sheet is an optional separate light piece "water" (fx), so the level can show or hide it. The rooster weathervane can turn slowly.
- Closest finished examples: models/builds (the windmill: sails on a pivot, glowing windows)
