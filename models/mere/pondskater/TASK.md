# Task card: Pondskater (foe)

- Group: `mere` (helpers: `mereInit`, `makeMereMat`, `mereMesh`, `merePivot`, ...)
- Folder: `models/mere/pondskater/` (work only here)
- Key: `pondskater`   Make function: `makePondskater()`
- Method brief: `tools/epic/BRIEF_EPIC.md` (read its "Lessons from Batch 1"), then tools/BRIEF.md (creatures)
- Picture: `art/reference/epic/C5_pondskater.png` — four views: top-left front, top-right three-quarter, bottom-left side, bottom-right top-down
- Size: 1.5 m across the feet. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m. Follow the drawing's proportions; if they disagree with this size, say which you kept.
- Triangle aim: 1,000 (ceiling 1,500)
- Atlas tile: 512 x 512
- Moves and parts: skate glide on water (moving = true: the legs push in pairs and the body glides; feet stay on y = 0, which the level puts on the water surface), one-shots bump (a lunge forward), hurt; setFlash for the hit flash. Legs are separate pieces with knees; the foot pads are flat discs.
- Closest finished examples: models/covefolk/snapclaw (legs, foe), models/thornbug
