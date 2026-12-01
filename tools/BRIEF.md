# Creature model brief (shared by every model helper)

Goal: build ONE creature for the phone game "Pip the Cartographer" so it looks the same as the user's
faceted reference art, using the exact pipeline that just built Pip successfully:
segment the turnaround views -> measure -> sculpt a dense model (>= 1M triangles) fitted to the
silhouettes -> paint it from the existing art (depth-tested, |n·d|^4 blend, mirrored side view) ->
decimate + xatlas + bake onto a small game mesh with ONE atlas texture, nearest filtering.
The user's standing rule: "sculpt a highly detailed model (a million triangles or more), bake it onto
a simpler model, and paint the model from images that already exist." No invented textures where the
art shows the surface.

## Read first (read-only, do not modify)
- /home/claude/work/tools/*.py and run_all.sh — the Pip pipeline (seg.py, views.py, head_carve.py,
  body_parts.py, paint.py, lowbake.py, faces.py, pair.py, render.py). Copy what you need into YOUR folder.
- /home/claude/work/app.js — the viewer. See readPipMesh(), makePipBakeMat(), pipInit(), makePip(),
  animPip, and how the Clover Hill scene uses the Thornbug (search "bug" in runScene).
- /home/claude/work/docs or screens: /home/claude/work/cmp2_final.png shows the quality bar (Pip).

## Isolation rules (another helper runs at the same time)
- Work ONLY inside /home/claude/work/models/<name>/. Never edit /home/claude/work/app.js, tex.json,
  test.html, tools/, or another creature's folder.
- To test, copy app.js, shell.html, build.py into your folder and add your creature there; build to
  /home/claude/work/models/<name>/test.html. The shared server serves /home/claude/work on port 8765
  (start it if needed: cd /home/claude/work && (pgrep -f "http.server 8765" >/dev/null || (nohup python3 -m http.server 8765 >/dev/null 2>&1 &))),
  so your page is http://localhost:8765/models/<name>/test.html. Use ../../vendor/three.module.js.
  Copy and edit the screenshot scripts (shot2.py, cmp2.py, tools/pair.py) to point at your page.
- Memory is limited (7 GB shared, 2 CPUs). Keep the dense sculpt around 1–2M triangles, free big
  arrays when done, and don't run two heavy Python jobs at once.

## Deliverables (in /home/claude/work/models/<name>/)
1. <name>.js — self-contained code to paste into app.js: a function make<Name>() returning a
   THREE.Group with root.userData = { parts, tris, pieces, anim, setFlash }, where
   anim(root, t, moving, dt) animates it (idle when moving=false, walk/move cycle when true, plus the
   role move listed below via root.userData.play(name)), and setFlash(v) (0..1) tints it for the hit
   flash. Prefix every top-level name with the creature name (e.g. PUFFCAP_ATLAS) so files can be
   concatenated without clashes. Use the existing helpers tex(key) and window.__TEX; use a
   material like makePipBakeMat (copy and rename it) so the uFade dither fade still works.
   Feet at y=0, facing +z. Pip is about 2.7 units tall to the ear tips; scale your creature to the
   size given below.
2. <name>.tex.json — a dict of ONLY your new data URLs (atlas, mesh blob, rig json), keys prefixed
   with the creature name. Keep it under about 500 KB.
3. Proof images: <name>_cmp.png (model at the turnaround's angles, same scale, above the art),
   <name>_moves.png (frozen frames of each animation), and the triangle count.
4. tools/ — the scripts you used, and run_all.sh to rerun the whole pipeline.

## Report back (concise, plain words)
Triangle count, dense sculpt count, outline overlap (IoU) per view, page-size added, image paths,
and an honest list of what's still off against the art. Do not publish anything.
