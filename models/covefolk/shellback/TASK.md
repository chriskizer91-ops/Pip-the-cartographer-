# Task card: Shellback, ferry turtle (friendly)

- Group: `covefolk` (helpers: `covefolkInit`, `makeCovefolkMat`, `covefolkMesh`, `covefolkPivot`, ...)
- Folder: `models/covefolk/shellback/` (work only here)
- Key: `shellback`   Make function: `makeShellback()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF.md (creatures)
- Picture: `art/reference/epic/C3_shellback.png` — four views: top-left front, top-right three-quarter, bottom-left side (facing left), bottom-right top-down (plan view)
- Size: about 3.5 m long nose to tail; shell top deck a little over Pip's height off its belly. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 2,500 (ceiling 4,000)
- Atlas tile: 512 x 512
- Moves and parts: idle in water, swim (moving = true: a slow flipper paddle), one-shots surface and dive (it sinks until only the deck is just under the waterline, then comes back). The round plank deck on its shell is a FLAT floor Pip rides on: userData.floor = { y, r, part: "body" }. The lantern glass glows (atlas alpha + uGlow) and the lantern swings a little; the pennant flutters; crate, rolled blanket, rope rail, straps and buckles are painted from the art (buckles placed once). Flippers and head are separate pieces. The model's y = 0 is its belly bottom; also give userData.waterline (the height the level puts the water surface at while it swims, about mid-shell).
- Closest finished examples: models/mosslug and models/rootback (big shelled creature, things on its back), models/glimmerwing (glow)
