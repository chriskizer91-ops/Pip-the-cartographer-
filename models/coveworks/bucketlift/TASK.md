# Task card: Bucket lift cage

- Group: `coveworks` (helpers: `coveworksInit`, `makeCoveworksMat`, `coveworksMesh`, `coveworksPivot`, ...)
- Folder: `models/coveworks/bucketlift/` (work only here)
- Key: `bucketlift`   Make function: `makeBucketLift()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K2_cove_structures_kit.png` — middle row, RIGHT object (a gallows frame with a pulley and a hanging slatted cage)
- Size: cage about 2 x 2 m. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 500
- Atlas tile: 256 x 256
- Moves and parts: pieces: frame (post, beam, pulley), cage, ropes. The cage floor is a floor (userData.floor = { y, w, d, part: "cage" }). userData.setLift(h) raises the cage by h metres; userData.setTop(y) moves the pulley height for the level (the frame stretches its post, the ropes stretch to fit). Report both in the doc line.
- Closest finished examples: models/builds
