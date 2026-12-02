# Task card: Drawbridge

- Group: `homestead` (helpers: `homesteadInit`, `makeHomesteadMat`, `homesteadMesh`, `homesteadPivot`, ...)
- Folder: `models/homestead/drawbridge/` (work only here)
- Key: `drawbridge`   Make function: `makeDrawbridge()`
- Method brief: `tools/epic/BRIEF_EPIC.md` (read its "Lessons from Batch 1"), then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/K3_farm_kit.png` — bottom row: LEFT = raised, RIGHT = lowered (two drawings of the same bridge)
- Size: 4 m wide, 8 m long when down. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m. Follow the drawing's proportions; if they disagree with this size, say which you kept.
- Triangle aim: 800
- Atlas tile: 512 x 512
- Moves and parts: two stone towers with orange banners; the deck hinges at its near end: userData.setDeck(0..1) (0 = up, 1 = down), play("lower") / play("raise") over about 2.5 s; the chains stretch from the tower rings to the deck tip at every angle. The lowered deck is a walkable floor (userData.floor when down). Fit the raised and lowered drawings with the same mesh. The card says 8 m long; follow the drawing's proportions and report the length you get.
- Closest finished examples: models/coveworks/clam (one mesh, two drawings), models/coveworks/bucketlift (stretching ropes)
