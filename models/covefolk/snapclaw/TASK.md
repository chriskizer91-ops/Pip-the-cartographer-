# Task card: Snapclaw, sandstone hermit crab (foe)

- Group: `covefolk` (helpers: `covefolkInit`, `makeCovefolkMat`, `covefolkMesh`, `covefolkPivot`, ...)
- Folder: `models/covefolk/snapclaw/` (work only here)
- Key: `snapclaw`   Make function: `makeSnapclaw()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF.md (creatures)
- Picture: `art/reference/epic/C2_snapclaw.png` — top row = five views left to right (front, front three-quarter, side facing left, back three-quarter, back); bottom centre = the TUCKED pose (only the block shows)
- Size: the shell block is about 1.2 m wide; legs out it stands about 1.1 m tall. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 1,500 (ceiling 2,000)
- Atlas tile: 512 x 512
- Moves and parts: tucked (a pose: legs, claws and eyes pulled inside so it looks EXACTLY like a plain sandstone block; it hides among real 1 m sandstone blocks, so compare it with the stepping block in K2_cove_structures_kit.png bottom row, second from left, and match its colours), one-shots popout, pinch, hurt; walk = scuttle SIDEWAYS (moving = true, along x); setFlash for the hit flash. userData.setTucked(bool) for instant switching. Shell, body, each claw, each leg, eyes are separate pieces.
- Closest finished examples: models/thornbug (legs, gait, hit flash), models/bramblehog (curl into a shape)
