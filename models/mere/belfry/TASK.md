# Task card: The Sunken Belfry, two states

- Group: `mere` (helpers: `mereInit`, `makeMereMat`, `mereMesh`, `merePivot`, ...)
- Folder: `models/mere/belfry/` (work only here)
- Key: `belfry`   Make function: `makeSunkenBelfry()`
- Method brief: `tools/epic/BRIEF_EPIC.md` (read its "Lessons from Batch 1"), then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/H3_the_sunken_belfry.png` — top row = LEANING half-sunk version (front, side), bottom row = STRAIGHT whole version (front, side)
- Size: 5 m wide, 12 m tall when whole. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m. Follow the drawing's proportions; if they disagree with this size, say which you kept.
- Triangle aim: 4,000 each (ceiling 6,000)
- Atlas tile: 1024 x 1024
- Moves and parts: ONE make function with { state: "sunk" | "whole" } giving two meshes matched in size (the whole one is shown upside down as the lake's reflection, so its proportions must match the sunk one where they overlap). Bell is its own piece and swings (whole one); the round window glows on the whole one; the door is drawn on both. Water at the sunk one's foot is NOT part of the model (the level has the lake). Report both triangle counts and the sunk tower's lean angle and waterline height.
- Closest finished examples: models/coveworks/watermill
