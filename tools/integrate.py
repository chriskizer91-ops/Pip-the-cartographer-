# Builds the full viewer: Pip v5 app + every finished creature in models/<name>/.
# Writes game/app.js, game/tex.json, and the page (arg 2) using the three.js URL (arg 1).
import json, os, sys
W = '/home/claude/work/'
URL = sys.argv[1] if len(sys.argv) > 1 else './vendor/three.module.js'
OUT = sys.argv[2] if len(sys.argv) > 2 else W + 'test.html'

# name, function, tab label, camera target y, camera distance, triangle budget, action buttons, note
CREATURES = [
  ('thornbug', 'makeThornbug2', 'Thornbug', .85, 7.2, 1800, ['lunge', 'hurt'],
   'Sculpted to your Thornbug turnaround (2.1 million triangles), painted from the art, baked onto this game model. Walk uses a tripod gait.'),
  ('puffcap', 'makePuffcap', 'Puffcap', .8, 5.6, 1500, ['lob', 'hurt'],
   'Sculpted to your Puffcap turnaround (1.76 million triangles), painted from the art, baked onto this game model. Lob throws a spore.'),
  ('glimmerwing', 'makeGlimmerwing', 'Glimmerwing', .95, 7.8, 1800, ['flash', 'hurt'],
   'Sculpted to your Glimmerwing sheet (1.84 million triangles), painted from the art, baked onto this game model. Walk switches to the fast flee flutter; Flash lights the wing eye-spots.'),
  ('mosslug', 'makeMosslug', 'Mosslug', 1.2, 8.5, 2200, ['guard', 'unguard', 'hurt'],
   'Sculpted to your Mosslug turnaround, painted from the art, baked onto this game model.'),
]
ready = [c for c in CREATURES if os.path.exists(f'{W}models/{c[0]}/{c[0]}.js') and os.path.exists(f'{W}models/{c[0]}/{c[0]}.tex.json')]

js = open(W + 'app_pip_v5.js').read()
tj = json.load(open(W + 'tex_pip_v5.json'))
def rep(a, b):
    global js
    assert a in js, 'missing: ' + a[:70]
    js = js.replace(a, b, 1)

code = '\n'.join(open(f'{W}models/{c[0]}/{c[0]}.js').read() for c in ready)
rep('/* ======================= TREES + PROPS', code + '\n/* ======================= TREES + PROPS')
for c in ready:
    d = json.load(open(f'{W}models/{c[0]}/{c[0]}.tex.json'))
    assert not set(d) & set(tj), c[0]; tj.update(d)

entries = ''.join(f"  {c[0]}: {{ label: '{c[2]}', make: {c[1]}, target: {c[3]}, dist: {c[4]}, budget: {c[5]}, walk: true, acts: {json.dumps(c[6])}, note: '{c[7]}' }},\n" for c in ready)
has_bug = any(c[0] == 'thornbug' for c in ready)
if has_bug:  # the new Thornbug replaces the old hand-built one, in its tab and in Clover Hill
    old_line = js[js.index("  bug: { label: 'Thornbug'"):]
    old_line = old_line[:old_line.index('\n') + 1]
    rep(old_line, entries)
else:
    rep("  oak: {", entries + "  oak: {")

rep("document.getElementById('walkBtn').hidden = m !== 'bug';",
    "document.getElementById('walkBtn').hidden = !(MODELS[m] && MODELS[m].walk);\n  const ar = document.getElementById('actRow'); ar.hidden = !(MODELS[m] && MODELS[m].acts);\n  ar.innerHTML = (MODELS[m] && MODELS[m].acts || []).map(a => `<button data-act=\"${a}\">${a[0].toUpperCase() + a.slice(1)}</button>`).join('');")
rep("setMode('pip'); resize(); tick();", """{ const r = document.createElement('div'); r.className = 'row'; r.id = 'actRow'; r.hidden = true;
  document.getElementById('animRow').after(r);
  r.onclick = e => { const b = e.target.closest('button'); if (!b || !current || !current.userData.play) return; current.userData.play(b.dataset.act); }; }
setMode('pip'); resize(); tick();""")

if has_bug:
    rep("const bug = makeThornbug(); bug.position.set(-4, 0, -3); bug.scale.setScalar(1.15);", "const bug = makeThornbug2(); bug.position.set(-4, 0, -3);")
    rep("bug.scale.setScalar(Math.max(.01, 1.15 * W.poof / .35))", "bug.scale.setScalar(Math.max(.01, W.poof / .35))")
    rep("bug.scale.setScalar(1.15); bug.visible = true;", "bug.scale.setScalar(1); bug.visible = true;")
    rep("W.bugVel = d.normalize().multiplyScalar(7); W.flash = .18;", "W.bugVel = d.normalize().multiplyScalar(7); W.flash = .18; bug.userData.play('hurt');")
    rep("MAT.bug.emissive.setRGB(", "bug.userData.setFlash(W.flash > 0 ? 1 : 0); MAT.bug.emissive.setRGB(")
    rep("if (dp > 2.4) { bug.position.addScaledVector(toPip.clone().normalize(), 1.4 * dt); bm = true; } }",
        "if (dp > 2.4) { bug.position.addScaledVector(toPip.clone().normalize(), 1.4 * dt); bm = true; } else if (!bug.userData.act && (W.lungeCD = (W.lungeCD || 0) - dt) < 0) { bug.userData.play('lunge'); W.lungeCD = 1.6; } }")
if any(c[0] == 'puffcap' for c in ready):  # two Puffcaps wander the meadow in Clover Hill
    rep("world = { g, occluders, solids, pip, bug,", "const puffs = [[5, 6], [-7, 4]].map(([x, z]) => { const p = makePuffcap(); p.position.set(x, 0, z); p.rotation.y = Math.random() * 6; g.add(p); return p; });\n  world = { g, occluders, solids, pip, bug, puffs,")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  for (const p of W.puffs) { const d = new V3().subVectors(pip.position, p.position).setY(0);
    p.rotation.y += Math.atan2(Math.sin(Math.atan2(d.x, d.z) - p.rotation.y), Math.cos(Math.atan2(d.x, d.z) - p.rotation.y)) * Math.min(1, dt * 3);
    if (d.length() < 8 && !p.userData.act && (p.userData.cd = (p.userData.cd || 2 + Math.random() * 2) - dt) < 0) { p.userData.play('lob'); p.userData.cd = 3 + Math.random() * 2; }
    p.userData.anim(p, t, false, dt); }
  bug.userData.anim(bug, t, bm, dt);""")

if any(c[0] == 'glimmerwing' for c in ready):  # one Glimmerwing hovers near the trees; it flashes and flees when Pip gets close
    rep("world = { g, occluders, solids, pip, bug,", "const glim = makeGlimmerwing(); glim.position.set(7, 0, -5); g.add(glim);\n  world = { g, occluders, solids, pip, bug, glim, glimHome: new V3(7, 0, -5), glimFlee: 0,")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  { const gw = W.glim, d = new V3().subVectors(gw.position, pip.position).setY(0), dist = d.length(); let mv = false;
    if (W.glimFlee > 0) { W.glimFlee -= dt; if (dist > .01) { gw.position.addScaledVector(d.normalize(), 3.2 * dt); gw.rotation.y = Math.atan2(d.x, d.z); } mv = true; }
    else if (dist < 4.5) { gw.userData.play('flash'); W.glimFlee = 2.6; }
    else { const h = new V3().subVectors(W.glimHome, gw.position).setY(0); if (h.length() > .3) { gw.position.addScaledVector(h.normalize(), .9 * dt); } gw.rotation.y += Math.atan2(Math.sin(Math.atan2(-d.x, -d.z) - gw.rotation.y), Math.cos(Math.atan2(-d.x, -d.z) - gw.rotation.y)) * Math.min(1, dt * 2); }
    gw.position.x = THREE.MathUtils.clamp(gw.position.x, -22, 22); gw.position.z = THREE.MathUtils.clamp(gw.position.z, -22, 22);
    gw.userData.anim(gw, t, mv, dt); }
  bug.userData.anim(bug, t, bm, dt);""")

os.makedirs(W + 'game', exist_ok=True)
open(W + 'game/app.js', 'w').write(js); json.dump(tj, open(W + 'game/tex.json', 'w'))
s = open(W + 'shell.html').read().replace('__TEXJSON__', json.dumps(tj)).replace('__THREEURL__', URL)
if 'vendor' in URL: js = js.replace("setMode('pip'); resize(); tick();", "window.__dbg = { orbit, setMode, cur: () => current, scene, backdrop, bigGround, disc, camera, world: () => world }; setMode('pip'); resize(); tick();")
s = s.replace('__APPJS__', js)
open(OUT, 'w').write(s)
print(OUT, len(s) // 1024, 'KB; creatures:', ', '.join(c[0] for c in ready))
