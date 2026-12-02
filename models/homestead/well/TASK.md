# Task card: Stone well

- Group: `homestead` (helpers: `homesteadInit`, `makeHomesteadMat`, `homesteadMesh`, `homesteadPivot`, ...)
- Folder: `models/homestead/well/` (work only here)
- Key: `well`   Make function: `makeStoneWell()`
- Method brief: `tools/epic/BRIEF_EPIC.md` (read its "Lessons from Batch 1"), then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K3_farm_kit.png` — top row, SECOND (tiled roof, crank, bucket)
- Size: 2 m. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m. Follow the drawing's proportions; if they disagree with this size, say which you kept.
- Triangle aim: 400
- Atlas tile: 256 x 256
- Moves and parts: the shaft is HOLLOW (an open ring of stones with a dark inside) so Pip can jump down it: report userData.shaft = { r (inside radius), y (rim top) }. The crank turns and the bucket is its own piece (play("crank") lowers and raises it).
- Closest finished examples: models/coveworks/sluice (crank), models/coveworks/blockstack (stones)
