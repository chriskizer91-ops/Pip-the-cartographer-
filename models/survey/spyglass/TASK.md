# Task card: Surveyor's Spyglass (held item)

- Group: `survey` (helpers: `surveyInit`, `makeSurveyMat`, `surveyMesh`, `surveyPivot`, ...)
- Folder: `models/survey/spyglass/` (work only here)
- Key: `spyglass`   Make function: `makeSpyglass()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then tools/BRIEF_PROPS.md (items and props)
- Picture: `art/reference/epic/I1_key_items.png` — row 1, three views (left = three-quarter, middle = side, right = end with the star); the top-right picture shows Pip holding it to his eye
- Size: match Pip's paw in the right-hand picture (about 0.5 m long closed). Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: 500
- Atlas tile: 256 x 256
- Moves and parts: grip at Pip's paw like the Clover Blade (origin at the grip, see makePip and models/gear in src/app.js); the telescope extends: the draw tubes are separate pieces, play("extend") / play("retract").
- Closest finished examples: models/gear (held item, grip)
