# Clover Hill museum (reference only)

Christopher's earlier Pip game: a walk through game-graphics history in four zones (billboards, PS1, cel-shaded, modern 3D). This is the newest copy he has (with sound); the older copy and its build tools are in the public repo `chriskizer91-ops/Clover-hill-Historical-center-`.

**It is reference, not part of Pip the Cartographer.** Christopher doesn't want its animation style or its cartoon (cel-shaded) look for Pip. What's worth studying is how zones 3 and 4 are *built*:

- **Zone 3 (Cel-Shaded Seaside):** flat-topped grassy land on sheer rock walls, a winding creek and sea with white foam rings (foam drawn from a map of how far each bit of water is from land) and sliding wave lines, stepping stones, sand spits, palms, a lighthouse islet, flowers that spring up in Pip's footsteps, grass that parts as he runs, puffy smoke, wind lines. Code: section `Zone 3: Cel-Shaded Pillars` in `index.html`. 95,000–250,000 triangles drawn, 120–370 draw calls.
- **Zone 4 (Real 3D Hilltop):** a 150 × 150 valley on a height grid with the path and streams carved in through distance maps, a lake, a waterfall, an old forest, ruins and the windmill hill. Plants, rocks and trees are instanced (one model drawn many times), swap to simpler versions with distance, and the furthest trees turn into pictures of themselves (impostors); every instanced batch is switched off when it's out of view (`CULL`, `seesBox`), and a budget keeps about 1.5 million triangles drawn per frame (too heavy for a Pip room: the ceiling there is 1,000,000). Pip is sent back to the last dry spot he stood on if he walks into deep water (`SAFE`). Code: sections `Zone 4: Real 3D Hilltop` and `land4()`.

To run it: serve this folder (`python3 -m http.server`) and open `index.html`. It loads three.js r128 from cdnjs. The test hook `window.__clover` can move Pip (`__clover.P`), turn the camera (`setYaw`) and report triangles (`info()`).
