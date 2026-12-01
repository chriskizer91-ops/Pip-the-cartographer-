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
  ('bramblehog', 'makeBramblehog', 'Bramblehog', .75, 7.2, 1800, ['telegraph', 'curl', 'roll', 'uncurl', 'hurt'],
   'Sculpted to your Bramblehog turnaround (2.4 million triangles), painted from the art, baked onto this game model (standing body plus the rolling ball). Walk is its trot.'),
  ('rootback', 'makeRootback', 'Old Rootback', 3.6, 24, 5000, ['stomp', 'retreat', 'emerge', 'hurt'],
   'Mini-boss. Sculpted to your two-view Old Rootback sheet (2 million triangles), painted from the art, baked onto this game model. Walk is its heavy plod; Stomp shakes the ground.'),
  ('bramble', 'makeBramble', 'Bramble', 1.75, 12.5, 5000, ['wave', 'talk', 'stop', 'nod'],
   'Shopkeeper NPC. Sculpted to your Bramble turnaround (2.24 million triangles), painted from the art, baked onto this game model. Walk is his waddle; the lantern glows and swings.'),
  ('mosslug', 'makeMosslug', 'Mosslug', 1.1, 8.5, 2200, ['guard', 'unguard', 'hurt'],
   'Sculpted to your Mosslug turnaround (1.64 million triangles), painted from the art, baked onto this game model. Walk is its slow crawl; Guard pulls it into its shell.'),
]
DONE = {'thornbug', 'puffcap', 'glimmerwing', 'bramblehog', 'mosslug', 'rootback', 'bramble'}  # only creatures whose helper reported back and were checked
ready = [c for c in CREATURES if c[0] in DONE and os.path.exists(f'{W}models/{c[0]}/{c[0]}.js') and os.path.exists(f'{W}models/{c[0]}/{c[0]}.tex.json')]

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

if any(c[0] == 'bramblehog' for c in ready):
    # Clover Hill: one bramblehog near (5, 0, -4), a charger
    rep("world = { g, occluders, solids, pip, bug,", "const hog = makeBramblehog(); hog.position.set(5, 0, -4); g.add(hog);\n  world = { g, occluders, solids, pip, bug, hog, hogHome: new V3(5, 0, -4), hogAI: 'wander', hogT: 0, hogCD: 0, hogGoal: new V3(5, 0, -4),")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  bug.userData.anim(bug, t, bm, dt);
      { // Bramblehog (charger): wander; when Pip is near, telegraph, curl, roll at where Pip stood, uncurl, rest
        const h = W.hog, hu = h.userData, to = new V3().subVectors(pip.position, h.position).setY(0), dh = to.length(); let hm = false, hf = null;
        W.hogT -= dt; W.hogCD = Math.max(0, W.hogCD - dt);
        if (W.hogAI === 'wander') {
          if (dh < 7 && W.hogCD <= 0) { W.hogAI = 'tele'; W.hogT = .7; hu.play('telegraph'); }
          else { const gg = new V3().subVectors(W.hogGoal, h.position).setY(0); if (gg.length() < .3) { if (W.hogT <= 0) { const r = Math.random() * 6.28; W.hogGoal.set(W.hogHome.x + Math.cos(r) * 4, 0, W.hogHome.z + Math.sin(r) * 4); W.hogT = 1 + Math.random() * 2; } } else { h.position.addScaledVector(gg.normalize(), 1.3 * dt); hf = gg; hm = true; } }
        } else if (W.hogAI === 'tele') { hf = to; if (W.hogT <= 0) { W.hogAI = 'curl'; W.hogT = .35; W.hogDir = to.clone().normalize(); hu.play('roll'); } }
        else if (W.hogAI === 'curl') { if (W.hogT <= 0) { W.hogAI = 'roll'; W.hogT = Math.min(1.6, (dh + 2) / hu.rollSpeed); } }
        else if (W.hogAI === 'roll') { h.position.addScaledVector(W.hogDir, hu.rollSpeed * dt); for (const [x, z, r] of W.solids) if (Math.hypot(h.position.x - x, h.position.z - z) < r + .7) W.hogT = 0;
          if (W.hogT <= 0) { W.hogAI = 'uncurl'; W.hogT = .45; hu.play('uncurl'); } }
        else if (W.hogAI === 'uncurl') { if (W.hogT <= 0) { W.hogAI = 'wander'; W.hogCD = 2.2; W.hogT = 1; W.hogGoal.copy(h.position); } }
        h.position.x = THREE.MathUtils.clamp(h.position.x, -23, 23); h.position.z = THREE.MathUtils.clamp(h.position.z, -23, 23);
        if (hf) { const want = Math.atan2(hf.x, hf.z); h.rotation.y += Math.atan2(Math.sin(want - h.rotation.y), Math.cos(want - h.rotation.y)) * Math.min(1, dt * 6); }
        hu.anim(h, t, hm, dt);
      }""")
    rep("if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {", """{ const dh = new V3().subVectors(W.hog.position, pip.position).setY(0); if (dh.length() < 2.9 && dh.clone().normalize().dot(f) > .2) { W.hog.userData.play('hurt'); W.hogFlash = .18; } }
        if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {""")
    rep("W.flash = Math.max(0, (W.flash || 0) - dt);", "W.hogFlash = Math.max(0, (W.hogFlash || 0) - dt); W.hog.userData.setFlash(W.hogFlash > 0 ? 1 : 0); W.flash = Math.max(0, (W.flash || 0) - dt);")

if any(c[0] == 'mosslug' for c in ready):  # a Mosslug crawls slowly toward Pip and hides in its shell when he is close
    rep("world = { g, occluders, solids, pip, bug,", "const slug = makeMosslug(); slug.position.set(-8, 0, 9); g.add(slug);\n  world = { g, occluders, solids, pip, bug, slug, slugGuard: false,")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  { const sl = W.slug, d = new V3().subVectors(pip.position, sl.position).setY(0), dist = d.length(); let mv = false;
    if (dist < 3.2 && !W.slugGuard) { sl.userData.play('guard'); W.slugGuard = true; }
    else if (dist > 5.5 && W.slugGuard) { sl.userData.play('unguard'); W.slugGuard = false; }
    if (!W.slugGuard && dist < 14 && dist > 3.4) { sl.position.addScaledVector(d.normalize(), .45 * dt); mv = true;
      sl.rotation.y += Math.atan2(Math.sin(Math.atan2(d.x, d.z) - sl.rotation.y), Math.cos(Math.atan2(d.x, d.z) - sl.rotation.y)) * Math.min(1, dt * 1.5); }
    sl.userData.anim(sl, t, mv, dt); }
  bug.userData.anim(bug, t, bm, dt);""")
    rep("if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {", """{ const ds = new V3().subVectors(W.slug.position, pip.position).setY(0); if (ds.length() < 3.4 && ds.clone().normalize().dot(f) > .2) W.slug.userData.play('hurt'); }
    if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {""")

if any(c[0] == 'rootback' for c in ready):
    # Clover Hill: one rootback near (10, 0, -10)
    rep("world = { g, occluders, solids, pip, bug,", "const rb = makeRootback(); rb.position.set(10, 0, -10); g.add(rb);\n  world = { g, occluders, solids, pip, bug, rb, rbHome: new V3(10, 0, -10), rbGoal: new V3(10, 0, -10), rbT: 0, rbCD: 2, shake: 0,")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  bug.userData.anim(bug, t, bm, dt);
      { // Rootback (mini-boss): plod about its spot; when Pip is near, turn, close in slowly, stomp every few seconds
        const R = W.rb, ru = R.userData; if (!ru.onStomp) ru.onStomp = () => { W.shake = .45; };
        const to = new V3().subVectors(pip.position, R.position).setY(0), dr = to.length(); let rm = false, rf = null;
        W.rbT -= dt; W.rbCD = Math.max(0, W.rbCD - dt);
        if (!ru.act) {
          if (dr < 10) { rf = to; if (dr > 6.5) { R.position.addScaledVector(to.clone().normalize(), .9 * dt); rm = true; } else if (W.rbCD <= 0) { ru.play('stomp'); W.rbCD = 3.2; } }
          else { const gg = new V3().subVectors(W.rbGoal, R.position).setY(0); if (gg.length() < .4) { if (W.rbT <= 0) { const r = Math.random() * 6.28; W.rbGoal.set(W.rbHome.x + Math.cos(r) * 4, 0, W.rbHome.z + Math.sin(r) * 4); W.rbT = 2 + Math.random() * 2; } } else { R.position.addScaledVector(gg.normalize(), .9 * dt); rf = gg; rm = true; } }
        }
        if (rf) { const want = Math.atan2(rf.x, rf.z); R.rotation.y += Math.atan2(Math.sin(want - R.rotation.y), Math.cos(want - R.rotation.y)) * Math.min(1, dt * 1.5); }
        ru.anim(R, t, rm, dt);
        const dp2 = new V3().subVectors(pip.position, R.position).setY(0), L2 = dp2.length(); if (L2 < 3.6 && L2 > 0) pip.position.copy(R.position).addScaledVector(dp2.multiplyScalar(1 / L2), 3.6);
      }""")
    rep("if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {", """{ const dr = new V3().subVectors(W.rb.position, pip.position).setY(0); if (dr.length() < 5.2 && dr.clone().normalize().dot(f) > .2) { W.rb.userData.play('hurt'); W.rbFlash = .18; } }
        if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {""")
    rep("W.flash = Math.max(0, (W.flash || 0) - dt);", "W.rbFlash = Math.max(0, (W.rbFlash || 0) - dt); W.rb.userData.setFlash(W.rbFlash > 0 ? 1 : 0); W.flash = Math.max(0, (W.flash || 0) - dt);")
    rep("camera.position.copy(W.camPos).add(CAM_OFF); camera.lookAt(W.camPos.x, W.camPos.y + 1, W.camPos.z);",
        "camera.position.copy(W.camPos).add(CAM_OFF); camera.lookAt(W.camPos.x, W.camPos.y + 1, W.camPos.z);\n  if (W.shake > 0) { W.shake = Math.max(0, W.shake - dt); const a = W.shake * .5; camera.position.x += (Math.random() - .5) * a; camera.position.y += (Math.random() - .5) * a; }")

if any(c[0] == 'bramble' for c in ready):
    # Clover Hill: Bramble stands by the path at (-3.2, 0, -1.2), a solid Pip walks round
    rep("world = { g, occluders, solids, pip, bug,", "const npc = makeBramble(); npc.position.set(-3.2, 0, -1.2); npc.rotation.y = .5; g.add(npc); solids.push([-3.2, -1.2, .85]);\n  world = { g, occluders, solids, pip, bug, npc, npcNear: false,")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  bug.userData.anim(bug, t, bm, dt);
      { // Bramble (shopkeeper NPC): faces Pip when near, waves once as Pip arrives, then talks while Pip stays close
        const n = W.npc, nu = n.userData, to = new V3().subVectors(pip.position, n.position).setY(0), dn = to.length(), near = dn < 4.2;
        if (near && !W.npcNear) { nu.play('wave'); W.npcTalkIn = 2.3; }
        if (!near && W.npcNear) nu.play('stop');
        W.npcNear = near;
        if (W.npcTalkIn !== undefined) { W.npcTalkIn -= dt; if (W.npcTalkIn <= 0) { W.npcTalkIn = undefined; if (W.npcNear) nu.play('talk'); } }
        const want = near ? Math.atan2(to.x, to.z) : .5; n.rotation.y += Math.atan2(Math.sin(want - n.rotation.y), Math.cos(want - n.rotation.y)) * Math.min(1, dt * 3);
        nu.anim(n, t, false, dt);
      }""")

# ---- item and prop groups: one tab each, with a picker (keeps the screen uncluttered) ----
GROUPS = [  # folder, list name, tab label, {object key: [move buttons]}, note
  ('gear', 'GEAR_LIST', 'Items', None, None),
  ('charms', 'CHARMS_LIST', None, None, None),
  ('relics', 'RELICS_LIST', None, None, None),
  ('finds', 'FINDS_LIST', 'Findables', None, None),
  ('flora', 'FLORA_LIST', 'Trees & rocks', None, None),
  ('builds', 'BUILDS_LIST', 'Props', None, None),
]
GDONE = {'gear', 'charms', 'relics', 'finds', 'flora', 'builds'}
gready = [gr for gr in GROUPS if gr[0] in GDONE and os.path.exists(f'{W}models/{gr[0]}/{gr[0]}.js')]
if gready:
    rep('/* ======================= TREES + PROPS', '\n'.join(open(f'{W}models/{gr[0]}/{gr[0]}.js').read() for gr in gready) + '\n/* ======================= TREES + PROPS')
    for gr in gready:
        d = json.load(open(f'{W}models/{gr[0]}/{gr[0]}.tex.json')); assert not set(d) & set(tj), gr[0]; tj.update(d)
    # tabs: consecutive groups without their own label join the tab before them
    tabs = []
    for gr in gready:
        if gr[2] or not tabs: tabs.append([gr[2] or gr[0].title(), [gr[1]]])
        else: tabs[-1][1].append(gr[1])
    MOVES = {'cloverblade': ['glint'], 'starcompass': ['open', 'close'], 'emberacorn': ['throw'], 'galefeather': ['gust'], 'glowcaplantern': ['reveal'], 'thistleshield': ['block'],
             'chest': ['open', 'close'], 'treasurechest': ['open', 'close'], 'sparklering': ['collect'], 'crackedboulder': ['break'], 'boulder': ['break'], 'windmill': [], 'torch': []}
    ent = ''
    for i, (label, lists) in enumerate(tabs):
        ent += f"  group{i}: {{ label: '{label}', group: [].concat({', '.join(lists)}), target: .4, dist: 3, budget: 1000, note: '' }},\n"
    rep("  oak: {", ent + "  oak: {")
    js_moves = json.dumps(MOVES)
    # setMode: a group tab builds the picked object; a picker row lists its objects
    rep("    current = info.make();", """    if (info.group) { info.pick = info.pick || 0; const it = info.group[info.pick]; const obj = it.make();
      current = new THREE.Group(); current.add(obj); current.userData = { tris: obj.userData.tris, pieces: obj.userData.pieces, play: n => obj.userData.play && obj.userData.play(n),
        anim: (r, t, mv, dt) => obj.userData.anim && obj.userData.anim(obj, t, mv, dt) };
      { const b0 = new THREE.Box3().setFromObject(obj); obj.position.y = .06 - b0.min.y; }
      const bb = new THREE.Box3().setFromObject(current), sz = bb.getSize(new V3()), c = bb.getCenter(new V3()), h = Math.max(sz.x, sz.y, sz.z);
      info.target = c.y; info.dist = Math.max(1.6, h * 2.6); info.budget = h > 3 ? 1000 : 900;
      info.note = it.note || (it.label + ': sculpted from your sheet, painted from the art and baked onto this game model.');
      const mk = it.key.toLowerCase().replace(/[^a-z]/g, ''); const mv = it.acts || window.__ITEM_MOVES[mk] || [];
      info.acts = mv.length ? mv : null; }
    else current = info.make();""")
    rep("  const ar = document.getElementById('actRow');", """  { let pk = document.getElementById('pickRow'); if (!pk) { pk = document.createElement('div'); pk.className = 'row'; pk.id = 'pickRow'; document.getElementById('tabs').after(pk);
      pk.onclick = e => { const b = e.target.closest('button'); if (!b) return; MODELS[mode].pick = +b.dataset.i; setMode(mode); }; }
    pk.hidden = !(MODELS[m] && MODELS[m].group);
    pk.innerHTML = MODELS[m] && MODELS[m].group ? MODELS[m].group.map((it, i) => `<button data-i="${i}" aria-pressed="${i === MODELS[m].pick}">${it.label}</button>`).join('') : ''; }
  const ar = document.getElementById('actRow');""")
    rep("  name.textContent = MODELS[mode].label;", "  name.textContent = MODELS[mode].group ? MODELS[mode].group[MODELS[mode].pick || 0].label : MODELS[mode].label;")
    rep("const TEX = window.__TEX;", "const TEX = window.__TEX;\nwindow.__ITEM_MOVES = " + js_moves + ";")
    # stats: count the picked object's triangles
    rep("  const d = current.userData.tris ?? current.userData.tris;", "  let d = current.userData.tris; if (d === undefined) { d = 0; current.traverse(o => { if (o.isMesh && o.geometry) d += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; }); d = Math.round(d); }")
    rep("${current.userData.pieces} piece${current.userData.pieces > 1 ? 's' : ''}", "${current.userData.pieces || 1} piece${(current.userData.pieces || 1) > 1 ? 's' : ''}")
if 'flora' in GDONE:  # the new trees, rocks and bush replace the old hand-made ones in Clover Hill; old Oak and Pine tabs go
    exec(open(W + 'flora_scene.py').read())
    rep("  oak: { label: 'Oak', make: () => makeOak(4), target: 2, dist: 10.5, budget: 1000, note: 'Six jittered icosphere blobs make the canopy. Upward faces get lit leaf colours.' },\n", "")
    rep("  pine: { label: 'Pine', make: () => makePine(9), target: 1.9, dist: 10, budget: 300, note: 'Four stacked cones. Cheap enough to plant hundreds of them.' },\n", "")
if 'finds' in GDONE and 'charms' in GDONE and 'gear' in GDONE:  # Clover Hill: a chest, a pedestal with the Ember Acorn, a cracked boulder hiding the Star Compass; walk up and swing to open/break
    rep("world = { g, occluders, solids, pip, bug,", """const finds = [];
  { const ch = makeTreasureChest(); ch.position.set(3, 0, -7); ch.rotation.y = .4; g.add(ch); finds.push({ o: ch, kind: 'chest', done: false }); solids.push([3, -7, .5]); }
  { const pd = makePedestal(); pd.position.set(-6, 0, -9); g.add(pd); const ac = makeEmberAcorn(); pd.userData.itemAnchor.add(ac); finds.push({ o: pd, kind: 'pedestal', item: ac, done: false }); solids.push([-6, -9, .5]); }
  { const bd = makeCrackedBoulder(); bd.position.set(9, 0, 4); g.add(bd); const sc = makeStarCompass({ open: false }); sc.visible = false; sc.position.y = .45; bd.add(sc); finds.push({ o: bd, kind: 'boulder', item: sc, done: false }); solids.push([9, 4, .7]); }
  { const rg = makeSparkleRing(); rg.position.set(-1, 0, 8); g.add(rg); finds.push({ o: rg, kind: 'ring', done: false }); }
  world = { g, occluders, solids, pip, bug, finds,""")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  for (const f of W.finds) { const ud = f.o.userData; ud.anim && ud.anim(f.o, t, false, dt); if (f.item && f.item.userData.anim) f.item.userData.anim(f.item, t, false, dt);
    const dd = new V3().subVectors(f.o.position, pip.position).setY(0).length();
    if (!f.done && f.kind === 'ring' && dd < 1.1) { ud.play('collect'); f.done = true; }
    if (!f.done && f.kind === 'pedestal' && dd < 1.6 && f.item) { f.item.visible = false; f.done = true; pipPlay(pip, 'victory'); } }
  bug.userData.anim(bug, t, bm, dt);""")
    rep("if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {", """for (const fd of W.finds) { const dv = new V3().subVectors(fd.o.position, pip.position).setY(0); if (fd.done || dv.length() > 2.6 || dv.clone().normalize().dot(f) < .2) continue;
      if (fd.kind === 'chest') { fd.o.userData.play('open'); fd.done = true; } if (fd.kind === 'boulder') { fd.o.userData.play('break'); fd.item.visible = true; fd.item.userData.play('open'); fd.done = true; W.solids = W.solids.filter(q => q[0] !== 9 || q[1] !== 4); } }
    if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) {""")
if 'builds' in GDONE:  # Clover Hill: a windmill on the far side, a fence row, a signpost, two torches, a bounce mushroom Pip can hop on
    rep("world = { g, occluders, solids, pip, bug,", """const builds = [];
  { const wm = makeWindmill(); wm.position.set(-15, 0, -15); wm.rotation.y = .7; g.add(wm); builds.push(wm); solids.push([-15, -15, 2.2]); }
  for (let i = 0; i < 6; i++) { const fc = makeFence(); fc.position.set(-11 + i * 1.6, 0, -9.5); g.add(fc); builds.push(fc); }
  { const sp = makeSignpost(); sp.position.set(1.5, 0, 2.5); sp.rotation.y = -.5; g.add(sp); builds.push(sp); solids.push([1.5, 2.5, .25]); }
  for (const [x, z] of [[-4.6, -2.4], [4, -8.4]]) { const tc = makeTorch(); tc.position.set(x, 0, z); g.add(tc); builds.push(tc); solids.push([x, z, .25]); }
  const shroom = makeBounceMushroom(); shroom.position.set(5.5, 0, 1.5); g.add(shroom); builds.push(shroom);
  world = { g, occluders, solids, pip, bug, builds, shroom, shroomCD: 0,""")
    rep("  bug.userData.anim(bug, t, bm, dt);", """  for (const bo of W.builds) bo.userData.anim && bo.userData.anim(bo, t, false, dt);
  W.shroomCD = Math.max(0, W.shroomCD - dt);
  if (W.shroomCD <= 0 && new V3().subVectors(W.shroom.position, pip.position).setY(0).length() < .8) { W.shroom.userData.play('bounce'); if (!pip.userData.act) pipPlay(pip, 'jump'); W.shroomCD = 1.1; }
  bug.userData.anim(bug, t, bm, dt);""")
    for c in [(-11 + i * 1.6, -9.5) for i in range(7)]: pass

if 'gear' in GDONE:  # the new Clover Blade replaces the old sword in Pip's hand and in the tab
    rep("const sword = makeSword(); sword.rotation.set(1.0, 0, 0);", "const sword = makeCloverBlade(); sword.rotation.set(1.0, 0, 0);")
    rep("  blade: { label: 'Clover Blade', make: () => { pipInit(); return makeSword(); }, target: .2, dist: 2.3, budget: 400, note: 'Leaf blade with a green edge, clover-heart guard, wrapped grip and emerald pommel.' },\n", "")
    rep("tris: tris + sword.userData.tris,", "tris: tris + (sword.userData.tris || 0),")

os.makedirs(W + 'game', exist_ok=True)
open(W + 'game/app.js', 'w').write(js); json.dump(tj, open(W + 'game/tex.json', 'w'))
s = open(W + 'shell.html').read().replace('__TEXJSON__', json.dumps(tj)).replace('__THREEURL__', URL)
if 'vendor' in URL: js = js.replace("setMode('pip'); resize(); tick();", "window.__dbg = { orbit, setMode, cur: () => current, scene, backdrop, bigGround, disc, camera, world: () => world }; setMode('pip'); resize(); tick();")
s = s.replace('__APPJS__', js)
open(OUT, 'w').write(s)
print(OUT, len(s) // 1024, 'KB; creatures:', ', '.join(c[0] for c in ready))
