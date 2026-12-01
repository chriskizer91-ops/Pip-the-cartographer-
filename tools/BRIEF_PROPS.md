# Item and prop model brief (shared by every item/prop helper)

You build a GROUP of small objects for the phone game "Pip the Cartographer" so each one looks the same
as the user's faceted reference art. Use the same pipeline that built Pip and the six creatures:
read the views -> measure -> sculpt a dense model (>= 1M triangles for the whole group; small objects
can be a few hundred thousand each) fitted to the drawn silhouettes -> paint it from the existing art
(depth-tested, |n·d|^4 blend) -> decimate + xatlas + bake onto small game meshes with ONE shared atlas
for the whole group, nearest filtering. The user's standing rule: "sculpt a highly detailed model (a
million triangles or more), bake it onto a simpler model, and paint the model from images that already
exist." No invented textures where the art shows the surface.

## Read first (read-only, do not modify)
- /home/claude/work/models/BRIEF.md — the creature brief. Its isolation rules, memory limits, local
  test-page setup and headless-Chrome tips all apply to you too.
- Finished examples: /home/claude/work/models/{thornbug,puffcap,glimmerwing,bramblehog,mosslug,rootback,bramble}/
  (their .js, tools/ and *_cmp.png). Glimmerwing stores a glow mask in the atlas alpha and raises it with a
  uGlow uniform; Bramble's lantern glass glows; reuse those ideas for anything that glows.
  thornbug/tools/page.py loads a page into headless Chrome from disk if the server won't start.
- /home/claude/work/game/app.js — the current full viewer with every creature (copy it as your test base).

## Most item and prop sheets show only one to three views
- Sheets with front / side / back views: fit the silhouettes like the creatures.
- Sheets with ONE three-quarter view (the environment kits): estimate the camera from the object's own
  geometry (ground ellipse, box edges, round shapes), then sculpt from that one outline plus sensible
  symmetry — round things are rotationally symmetric, boxes and posts are mirror-symmetric, trees and
  bushes get a believable depth about equal to their width. Paint the hidden back from the nearest
  painted surface of the same part facing the same way.
- When views disagree, follow the clearest view and say so in your report.
- Lessons from the creatures: place small marks (spots, flowers, rivets, studs, leaves) once in 3D and
  take their colours from the art instead of projecting them from several views (that doubles them);
  model distinct shapes (studs, buckles, gems, hinges, leaves) as faceted solids and paint them; don't
  add parts the art doesn't show.

## Isolation (another helper runs at the same time)
Work only inside your own folder /home/claude/work/models/<group>/. Never edit game/app.js, app.js,
tex.json, integrate.py, tools/, or anyone else's folder. Build your test page from your own copy.

## Deliverables (in /home/claude/work/models/<group>/)
1. <group>.js — self-contained code to paste into app.js. One make<Thing>() per object, each returning
   a THREE.Group with feet/base at y=0 (items: centred on their own grip or pivot as stated in your task),
   facing +z, and root.userData = { tris, pieces, anim, play, setFlash } where anim(root, t, moving, dt)
   runs the idle motion (pickups: slow spin and bob is handled by the scene, so only the object's own
   motion: flicker, sway, lid, sails...), and play(name) runs any one-shot listed in your task. Also
   export a list:  const <GROUP>_LIST = [{ key, label, make, tris }, ...]  so the viewer can show the
   group in one tab. Prefix every top-level name with the group name. Use a material like
   makePipBakeMat (copy and rename it) so the uFade dither fade still works, and use tex(key) and
   window.__TEX for your data.
2. <group>.tex.json — only your new data URLs (one atlas, the mesh blob, rig json), keys prefixed with
   the group name. Aim for under about 450 KB for the whole group.
3. Proof images: <group>_cmp.png (each object at its sheet angles, same scale, above the art) and
   <group>_moves.png if anything animates. Triangle count per object.
4. tools/ with the scripts and run_all.sh.

## Report back (concise, plain words)
Per object: triangles, outline overlap (IoU) per view. Dense sculpt total, page size added, image paths,
and an honest list of what's still off against the art. Do not publish anything.
