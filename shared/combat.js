/* ======================= shared/combat.js =======================
   Fighting and items: Pip's combo, dodges and shield, every foe's way of acting, and the magic items that do things.
   shared/play.js owns moving, jumping and the picture; it calls in here at a few marked places.

   PIP
   - Attack, Attack, Attack: two quick cuts and a spinning finish that throws foes back. A press up to 0.4 s early is kept,
     and each cut turns him up to 60 degrees toward the best foe (or chest, or cracked wall) in reach, with a small step in.
   - Attack during a dash is the dash attack. So is Attack twice quickly when there is nothing near to cut.
   - Attack in the air drives straight down, sword first: it hits all round where he lands and cracks shut shells open.
   - Roll and dash slip through blows. Slip one at the very last moment and the world slows for half a second and the next
     hit lands twice as hard (a perfect dodge).
   - Hurt: thrown back, then half a second of blinking safety once he has his feet. At no hearts he faints gently and comes
     round at the last safe place that has no foe by it, with every heart back and nothing lost.
   - Landing on a foe's head still bounces him off it, and beats a small one.

   FOES
   Each one is always in one state (f.st): idle, alert, free, home, stagger, dizzy, or its own tell, strike and recover.
   When it is free it scores what it could do (attack, come closer, circle, back off, shut its shell) from how far Pip is,
   its health, how long since its last attack and how many others are attacking, and does the best. At most two attack at
   once, and never two in the same instant. Every attack shows itself for at least 0.45 s first and leaves the foe open
   after. A foe keeps to its own ground: its patrol box and a few steps round it, never off a ledge, never into water
   (the Pondskater the other way round). A beaten foe goes back to being ink, drops coins or a heart, and stays gone until
   the level is entered again or Pip has been far away for a minute.
     f: { k, m, home, patrol: [x, z, w, d], ... }   made by FOLK.foe and the kits; KIND below says how each kind acts.

   ITEMS (owned when the journey has item.<key>): cooldowns, never used up.
     ember_acorn      thrown in an arc, bursts: hurts foes, breaks cracked walls and boulders
     gale_feather     hold in the air to glide; on the ground a gust that throws foes and spores back
     glowcap_lantern  a warm glow for a while that lights caves and shows hidden things within 12 m
     thistle_shield   hold to block from the front; raise it just as the blow lands and the foe bounces off
     star_compass     points for a few seconds at the nearest unopened chest, unplanted pin or hidden thing

   For the other files:
     COMBAT.items() [{ k, name, hint, ready, cool, on, active }] · equip(k) · cycle() · use() · useEnd()
     COMBAT.blade() { k, name, power, reach, tint } · setBlade(k) · addBlade({ ... }) · blades()
     COMBAT.seek() { x, y, z, what }: the nearest chest, pin or hidden thing still to find (what the compass points at)
     COMBAT.KIND (how each foe acts) · COMBAT.fuse(model) (joins a model's moving parts into one draw)
     W.fighting: a foe has its eye on Pip · W.engaged: the nearest one */
const COMBAT = (() => {
  const V3 = THREE.Vector3, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, TAU = Math.PI * 2, sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  const angDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b)), rnd = (a, b) => a + Math.random() * (b - a);
  const jr = () => typeof J !== 'undefined' ? J : null;
  const SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
  const busy = () => typeof HUD !== 'undefined' && !!HUD.busy?.();
  let W = null, A = null, clk = 0;                       // the level, play.js's own helpers, and the game's clock
  const dv = new V3(), tv = new V3(), tv2 = new V3(), hiltV = new V3(), tipV = new V3();

  /* ====================== what Pip carries ====================== */
  const BLADES = [{ k: 'clover_blade', name: 'Clover Blade', power: 1, reach: 2.9, speed: 1, tint: 0x86e88a }];
  const ITEM = [
    { k: 'thistle_shield', name: 'Thistle Shield', make: 'makeThistleShield', cd: .25, hint: 'Hold to block. Raise it just in time and the foe bounces off!' },
    { k: 'gale_feather', name: 'Gale Feather', make: 'makeGaleFeather', cd: 1.1, hint: 'Hold in the air to glide. On the ground it blows foes back.' },
    { k: 'ember_acorn', name: 'Ember Acorn', make: 'makeEmberAcorn', cd: 2.4, hint: 'Throw it. It bursts, and breaks cracked walls.' },
    { k: 'glowcap_lantern', name: 'Glowcap Lantern', make: 'makeGlowcapLantern', cd: 3, hint: 'Its glow shows what is hidden nearby.' },
    { k: 'star_compass', name: 'Star Compass', make: 'makeStarCompass', cd: 2, hint: 'Its needle points to the nearest thing you missed.' }];
  for (const it of ITEM) Object.assign(it, { cool: 0, view: { k: it.k, name: it.name, hint: it.hint, ready: true, cool: 0, on: false, active: false } });
  const owned = k => { const j = jr(); return j ? j.has('item.' + k) : !!(W && W.found && W.found.includes(k)); };
  // one of a group is worn at a time; the journey remembers it by name
  const mem = {};
  function wear(group, k, list) { const j = jr(); if (!j) { mem[group] = k; return; } for (const o of list) { const n = 'equip.' + group + '.' + o.k, v = o.k === k ? 1 : 0; if (j.get(n) !== v) j.add(n, v - j.get(n)); } }
  const worn = (group, k) => { const j = jr(); return j ? j.get('equip.' + group + '.' + k) > 0 : mem[group] === k; };
  function equipped() { let first = null; for (const it of ITEM) if (owned(it.k)) { if (worn('item', it.k)) return it; first ||= it; } return first; }
  function equip(k) { const it = ITEM.find(i => i.k === k); if (!it || !owned(k)) return false; useEnd(); wear('item', k, ITEM); return true; }
  function cycle() { const have = ITEM.filter(i => owned(i.k)); if (have.length < 2) return have[0]?.k || null; const e = equipped(), n = have[(have.indexOf(e) + 1) % have.length]; equip(n.k); return n.k; }
  const list = [];
  function items() { list.length = 0; const e = equipped(); for (const it of ITEM) if (owned(it.k)) { const v = it.view; v.cool = clamp(it.cool / it.cd, 0, 1); v.ready = it.cool <= 0; v.on = it === e; v.active = isActive(it.k); list.push(v); } return list; }
  const ownsBlade = k => k === 'clover_blade' || (jr() ? jr().has('blade.' + k) : false);
  function blade() { for (const b of BLADES) if (worn('blade', b.k) && ownsBlade(b.k)) return b; return BLADES[0]; }
  function setBlade(k) { if (!BLADES.some(b => b.k === k) || !ownsBlade(k)) return false; wear('blade', k, BLADES); return true; }
  function addBlade(b) { if (!BLADES.some(o => o.k === b.k)) BLADES.push(Object.assign({ power: 1, reach: 2.9, tint: 0xeafff2 }, b)); }

  /* ====================== one draw for a model of many parts ======================
     A creature is 7 to 17 stiff parts, each its own draw: three Thornbugs were 42. Here the parts are joined into one
     mesh that follows the same joints, so the animation code is untouched and each creature is one draw. */
  const FUSED = new Map();
  function fuse(root, key) {
    const by = new Map(); root.updateMatrixWorld(true);
    root.traverse(o => { if (o.isMesh && !o.isSkinnedMesh && !o.isInstancedMesh && o.visible && !Array.isArray(o.material)) (by.get(o.material) || by.set(o.material, []).get(o.material)).push(o); });
    let part = 0;
    for (const [mat, ms] of by) {
      part++; if (ms.length < 2 || ms.some(o => o.children.length || o.onBeforeRender !== THREE.Object3D.prototype.onBeforeRender)) continue;
      const id = key + '.' + part; let g = FUSED.get(id);
      if (!g) {
        const src = ms.map(o => o.geometry.index ? o.geometry.toNonIndexed() : o.geometry), names = Object.keys(src[0].attributes).filter(n => src.every(s => s.attributes[n])), total = src.reduce((a, s) => a + s.attributes.position.count, 0);
        g = new THREE.BufferGeometry();
        for (const n of names) { const a0 = src[0].attributes[n], is = a0.itemSize, arr = new a0.array.constructor(total * is); let o = 0; for (const s of src) { arr.set(s.attributes[n].array.subarray(0, s.attributes[n].count * is), o); o += s.attributes[n].count * is; } g.setAttribute(n, new THREE.BufferAttribute(arr, is, a0.normalized)); }
        const si = new Uint8Array(total * 4), sw = new Float32Array(total * 4); let v = 0; src.forEach((s, b) => { for (let i = 0; i < s.attributes.position.count; i++, v++) { si[v * 4] = b; sw[v * 4] = 1; } });
        g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); FUSED.set(id, g);
      }
      const mesh = new THREE.SkinnedMesh(g, mat), I = new THREE.Matrix4();
      // each part's own mesh becomes a joint (an empty that keeps its place); parts sit at their joints already
      const bones = ms.map(o => { const b = new THREE.Bone(); b.position.copy(o.position); b.quaternion.copy(o.quaternion); b.scale.copy(o.scale); b.name = o.name; o.parent.add(b); o.removeFromParent(); return b; });
      const sk = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())), upd = sk.update.bind(sk);
      // a part the animation hides (a shell's gap, a rolled-up foot) folds away to nothing
      sk.update = () => { upd(); for (let i = 0; i < bones.length; i++) { let o = bones[i].parent, on = ms[i].visible; while (on && o && o !== root) { on = o.visible; o = o.parent; } if (!on) sk.boneMatrices.fill(0, i * 16, i * 16 + 16); } };
      mesh.bind(sk, I); mesh.boundingSphere = new THREE.Sphere(new V3(0, 1, 0), 3.2); mesh.castShadow = ms[0].castShadow; mesh.receiveShadow = ms[0].receiveShadow;
      root.add(mesh);
    }
    root.userData.draws = undefined; return root;
  }

  /* ====================== the start of a level ====================== */
  const drops = [], shots = []; for (let i = 0; i < 26; i++) drops.push({ on: false, heart: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, T: 0, floor: 0, fly: false });
  for (let i = 0; i < 6; i++) shots.push({ on: false, x0: 0, y0: 0, z0: 0, x: 0, y: 0, z: 0, tx: 0, ty: 0, tz: 0, T: 0, dur: 1, by: null, back: false });
  let coinInst = null, moves = null;
  let buf = 0, lastPress = -9, chain = 0, combo = 0, dodgeT = 9, dodgeKind = '', strong = 0, blockT = 9, useHeld = false, perfectCd = 0, stars = 0;
  function start(world, api) {
    W = world; A = api; clk = 0; buf = 0; chain = 0; combo = 0; dodgeT = 9; strong = 0; blockT = 9; useHeld = false; perfectCd = 0; lastStart = -9; stars = 0; lastPress = -9;
    Object.assign(W, { atk: null, airAtk: null, blocking: false, gliding: false, glideY: undefined, fighting: false, engaged: null, grace: 1.2 });
    for (const d of drops) d.on = false; for (const s of shots) s.on = false; lantern.t = 0; compass.t = 0; compass.goal = null; acorn.on = false; gustT = 0; for (const it of ITEM) { it.cool = 0; if (it.m) it.m.removeFromParent(); }
    if (coinInst) { coinInst.removeFromParent(); coinInst = null; }
    const src = PIECES.MAKE.coin?.().children.find(c => c.isMesh); if (src) { coinInst = new THREE.InstancedMesh(src.geometry, src.material, drops.length); coinInst.frustumCulled = false; coinInst.visible = false; W.group.add(coinInst); }
    // does this Pip know the new moves? (a model without them keeps his old swing, played a little faster)
    const u = W.pip.userData, l = u.loop; moves = {}; for (const n of ['attack2', 'attack3', 'dashatk', 'airatk', 'throw', 'block', 'glide']) { MODELS.pipPlay(W.pip, n); moves[n] = u.act === n; u.act = null; u.actT = 0; u.loop = l; }
    seen.coins = W.coins; seen.pins = W.journey && jr() ? jr().get('pins.' + W.journey) : 0; seen.step = null; seen.air = false; seen.act = null; seen.pop = null; W.chests.forEach(c => { c.fx = c.opened; });
    warm(); for (const f of W.foes) if (!f.D) setup(f);
  }
  const play = (n, or) => { const u = W.pip.userData; if (moves[n] || ['attack', 'roll', 'jump', 'hurt', 'victory'].includes(n)) MODELS.pipPlay(W.pip, n); else if (or) MODELS.pipPlay(W.pip, or); return u.act === n; };

  /* ====================== Pip's sword ====================== */
  // when each cut lands, when he may move on, how long it lasts (seconds), and how far it throws a foe
  const CUT = [{ hit: .14, out: .25, dur: .38, push: 5.5 }, { hit: .14, out: .25, dur: .38, push: 5.5 }, { hit: .24, out: .43, dur: .55, push: 11 }];
  const OLD = [{ hit: .17, out: .27, dur: .36, push: 5.5, rate: 1.55 }, { hit: .17, out: .27, dur: .36, push: 5.5, rate: 1.55 }, { hit: .23, out: .4, dur: .48, push: 11, rate: 1.15 }];
  const KEEP_PRESS = .4, COMBO_GAP = .42, TAP2 = .32, AIM = Math.PI / 3, PERFECT = .28;
  const swingDone = () => !!W.atk && W.atk.t >= W.atk.out;
  // the best thing to cut from here, in the way he is asked to face: near and in front beats far and to the side
  const best = { d: 0, a: 0, f: null };
  function aim(yaw, R, wide = AIM, tall = 2.4) {
    let bs = 1e9; best.f = null; best.d = 99; const p = W.pip.position;
    const look = (x, z, r, f, bias) => { const dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz); if (d > r) return; const a = angDiff(Math.atan2(dx, dz), yaw); if (Math.abs(a) > wide && d > .8) return; const s = d + Math.abs(a) * 1.7 + bias; if (s < bs) { bs = s; best.d = d; best.a = Math.atan2(dx, dz); best.f = f; } };
    for (const f of W.foes) if (f.m.visible && f.poof === undefined && Math.abs(f.m.position.y - W.py) < tall && !(f.k === 'snapclaw' && f.st === 'tucked')) look(f.m.position.x, f.m.position.z, R, f, 0);
    if (!best.f && R < 6) {
      for (const c of W.chests) if (c.m.visible && !c.opened && Math.abs(c.m.position.y - W.py) < 2) look(c.m.position.x, c.m.position.z, 1.9, null, 1);
      for (const k of W.cracks) if (k.m.parent && k.crumble === undefined) look(k.cx ?? k.x + .5, k.cz ?? k.z + .5, k.r || 1.9, null, 1);
      for (const h of W.hits || []) if (!h.off && !h.quiet && Math.abs((h.y ?? W.py) - W.py) < 2.5) look(h.x, h.z, h.r || 1.9, null, 1);
    }
    return bs < 1e9 ? best : null;
  }
  function swing(n) {
    const pip = W.pip, w = A.want(), C = moves.attack2 ? CUT[n] : OLD[n]; let yaw = w.on ? Math.atan2(w.x, w.z) : pip.rotation.y;
    if (W.blocking) { const h = useHeld; useEnd(); useHeld = h; }
    const b = blade(), t = aim(yaw, b.reach + 1.7); if (t) yaw += clamp(angDiff(t.a, yaw), -AIM, AIM); pip.rotation.y = yaw;
    // on the move it is a lunge; with a foe a little out of reach he steps in; on the brink of a drop he holds back
    if (!W.air) { const sx = Math.sin(yaw), sz = Math.cos(yaw); let s = Math.min(8.2, Math.hypot(W.vel.x, W.vel.z)) * .7;
      if (t && t.f) { const gap = t.d - b.reach * .58; s = gap > 0 ? Math.max(Math.min(s, 6.5), Math.min(6.5, Math.sqrt(28 * gap))) : Math.min(s, .8); } else if (n) s = Math.max(s, 2.4);
      const ahead = W.surfAt(pip.position.x + sx * 1.1, pip.position.z + sz * 1.1); if (ahead < W.py - .8) s = Math.min(s, 1.6);
      W.vel.set(sx * s, 0, sz * s); }
    W.target = null; const u = pip.userData; play(['attack', 'attack2', 'attack3'][n], 'attack');
    const q = clamp(b.speed || 1, .6, 1.6);   // a quick knife or a heavy sword: the whole cut goes at the blade's own speed
    W.atk = { n, t: 0, act: u.act, hit: C.hit / q, out: C.out / q, dur: C.dur / q, push: C.push * (b.speed < 1 ? 1.25 : 1), rate: (moves.attack2 ? 1 : C.rate) * q, cut: true }; W.hitAt = W.atk.hit; combo = n; FX.cut(); SND('swing');
  }
  // a move that is not a cut but holds him the same way (a throw, a gust)
  function gesture(name, out, dur) { play(name, 'attack'); const u = W.pip.userData; W.atk = { n: 9, t: 0, act: u.act, hit: 9, out, dur, push: 0, rate: moves[name] ? 1 : 1.5, cut: false }; W.hitAt = undefined; }
  const SOFT = { jump: 1, land: 1, block: 1, glide: 1 };
  const free = () => { const u = W.pip.userData, a = u.act; return W.intro >= 1 && !W.climb && !W.pop && W.respawn === undefined && !W.airAtk && !(W.dashT > 0) && (!a || SOFT[a] || swingDone() || (a === 'roll' && u.actT >= .36) || (a === 'hurt' && u.actT > .32) || (a === 'victory' && u.actT > .6)); };
  function attack() {
    if (!W || W.climb || W.intro < 1 || busy()) return; const again = clk - lastPress < TAP2; lastPress = clk;
    if (W.dashT > 0 && !W.dashAtk) { if (A.begin('dashAttack')) { buf = 0; return; } }
    if (again && !W.air && W.atk && W.atk.cut && W.atk.n === 0 && !aim(W.pip.rotation.y, 4.6, 1.7) && A.begin('dashAttack')) { buf = 0; return; }
    buf = KEEP_PRESS; tryAttack();
  }
  function tryAttack() {
    if (!(buf > 0) || W.dashAtk) return;
    if (W.air && W.airT > .05 && !W.airAtk && !W.pop && W.respawn === undefined && W.dashT <= 0 && W.pip.userData.act !== 'hurt') { if (W.py - W.surfAt(W.pip.position.x, W.pip.position.z) > .9) { buf = 0; dive(); return; } }
    if (!free()) return; buf = 0; swing(W.atk && W.atk.cut || chain > 0 ? (combo + 1) % 3 : 0); chain = 0;
  }
  function dive() {
    const pip = W.pip, w = A.want(); let yaw = w.on ? Math.atan2(w.x, w.z) : pip.rotation.y; const t = aim(yaw, 5, Math.PI * .6, 9); if (t && t.f) { yaw = t.a; const s = Math.min(10, Math.max(0, t.d - .7) / (.15 + (W.py - W.surfAt(pip.position.x, pip.position.z)) / 26)); W.vel.set(Math.sin(yaw) * s, 0, Math.cos(yaw) * s); } else W.vel.multiplyScalar(.45);
    pip.rotation.y = yaw; if (W.blocking || W.gliding) useEnd(); W.flip = undefined; W.airAtk = { t: 0, down: false, land: 0 }; W.vy = 4.5; W.atk = null; W.hitAt = undefined; FX.cut(); play('airatk', 'attack'); SND('swing');
  }
  const DIVE_R = 2.7;
  function landDive() {
    const p = W.pip.position; W.airAtk.land = .24; FX.ring(p.x, W.py, p.z, { r0: .5, r1: DIVE_R + .3, life: .36, color: blade().tint, w: .4 }); FX.burst('dust', p.x, W.py, p.z, { n: 9, power: 2.2, size: 1.5, color: groundTone() }); FX.shake(.2);
    let hit = false; const pw = blade().power * 2; for (const f of W.foes) { dv.subVectors(f.m.position, p); const y = dv.y; dv.y = 0; if (f.m.visible && f.poof === undefined && dv.length() < DIVE_R + (f.D ? f.D.rad : 1) * .4 && Math.abs(y) < 2) hit = hitFoe(f, pw, dv, 9, 'dive') || hit; }
    for (const k of W.cracks) if (k.m.parent && Math.hypot((k.cx ?? k.x + .5) - p.x, (k.cz ?? k.z + .5) - p.z) < (k.r || 1.9)) A.crackHit(k, 2);
    if (hit) FX.stop(.075); SND(hit ? 'sword_hit' : 'land', { vy: -9 });
  }
  /* the moment a cut lands (play.js counts it down as W.hitAt, and opens chests and works cranks at the same moment) */
  function strike() {
    const at = W.atk, last = at && at.n === 2, b = blade(), R = b.reach + (last ? .4 : 0), cone = last ? -.45 : .15, p = W.pip.position, ry = W.pip.rotation.y, fx = Math.sin(ry), fz = Math.cos(ry); let hit = 0;
    for (const f of W.foes) { if (!f.m.visible || f.poof !== undefined) continue; dv.subVectors(f.m.position, p); const y = dv.y; dv.y = 0; const L = dv.length();
      if (L < R + ((f.D && f.D.rad) || .9) - .9 && Math.abs(y) < 2.3 && (L < .9 || (dv.x * fx + dv.z * fz) / L > cone) && hitFoe(f, b.power, dv, at ? at.push : 6, 'sword')) hit++; }
    if (last) FX.ring(p.x, W.py + .55, p.z, { r0: 1.1, r1: R - .1, life: .26, w: .55, color: b.tint, alpha: .55 });   // the finish sweeps all round him
    // a spore in reach is batted back where it came from
    for (const s of shots) if (s.on && !s.back && Math.hypot(s.x - p.x, s.z - p.z) < R + .3 && s.y - W.py < 4.2) batBack(s);
    if (hit) { FX.stop(last ? .08 : .045); FX.shake(last ? .16 : .07); }
  }
  function dashStrike() {   // a dash attack hits every foe it passes once, as two hits
    for (const f of W.foes) { dv.subVectors(f.m.position, W.pip.position); const y = dv.y; dv.y = 0; if (f.m.visible && f.poof === undefined && f.dashHit !== W.dashId && dv.length() < 2.2 && Math.abs(y) < 2.6) { f.dashHit = W.dashId; if (hitFoe(f, blade().power * 2, dv, 11, 'dash')) { FX.stop(.05); FX.shake(.12); } } }
  }
  function hitFoe(f, dmg, d, push, how) {
    const D = f.D || setup(f), m = f.m, p = W.pip.position, L = Math.hypot(d.x, d.z) || 1, nx = d.x / L, nz = d.z / L, hx = m.position.x - nx * D.rad * .6, hy = m.position.y + D.tall * .5, hz = m.position.z - nz * D.rad * .6;
    if (f.guard && f.guard(f, d, how)) {
      SND('clink'); FX.burst('spark', hx, hy, hz, { n: 7, size: 1.2, color: 0xe8f0f4, power: .8 }); m.userData.play?.('hurt'); f.fought = 4;
      if (how === 'sword') W.knock = new V3(-nx * 4, 0, -nz * 4); else if (how === 'dash') { W.dashT = Math.min(W.dashT, .03); W.knock = new V3(-nx * 6, 0, -nz * 6); }
      const say = f.guardSay || D.guardSay || 'Clink! Too hard from the front. Get behind it!'; if (!W.told['guard.' + f.k]) { W.told['guard.' + f.k] = true; A.say(say); } return false;
    }
    if (strong > 0 && how !== 'fire') { dmg *= 2; strong = 0; stars = 0; FX.burst('star', hx, hy, hz, { n: 12, power: 1.6 }); FX.ring(m.position.x, m.position.y, m.position.z, { r1: 2.2, color: 0xfff0b0 }); }
    f.hp -= dmg; f.hits = (f.hits || 0) + dmg; f.flash = .11; f.fought = 4.5; (f.v ||= new V3()).set(nx * push, 0, nz * push).multiplyScalar(D.heavy ? .45 : 1); f.vel = f.v;
    m.userData.play?.('hurt'); m.userData.J?.sword?.userData?.play?.('glint'); SND('sword_hit');
    FX.burst('flash', hx, hy, hz, { size: dmg >= 2 ? 1.5 : 1.1 }); FX.burst('spark', hx, hy, hz, { size: 1.35, n: how === 'sword' && dmg < 2 ? 8 : 13, dir: { x: nx, z: nz }, color: how === 'fire' ? 0xffa040 : blade().tint, power: dmg >= 2 ? 1.25 : 1 });
    if (f.st === 'idle' || f.st === 'home') { f.lost = 0; } if (f.hp <= .01) { kill(f); return true; }
    f.commit = false; if (D.hurt) D.hurt(f, dmg, how); else if (!f.armor) set(f, 'stagger'); f.cd = Math.max(f.cd, .45); return true;
  }
  function kill(f) { f.hp = 0; f.poof = .3; f.commit = false; f.armor = false; SND('foe_poof'); const p = f.m.position; FX.burst('ink', p.x, p.y + f.D.tall * .5, p.z, { size: f.D.heavy ? 1.3 : 1 }); FX.ring(p.x, p.y, p.z, { r0: .4, r1: 1.7 * f.D.rad, life: .9, color: 0x1f2c40, alpha: .6, fill: true }); if (f.D.gone) f.D.gone(f); loot(f); }

  /* ====================== blows on Pip ====================== */
  const slipping = () => W.dashT > 0 || (dodgeKind === 'dash' && dodgeT < .3) || W.pip.userData.act === 'roll';
  // a blow that would land: a dodge, a block, or a hurt. from: { x, z } where it comes from; f: whose it is (or none)
  function blow(f, from) {
    if (W.ouch > 0 || W.pop || W.respawn !== undefined || W.intro < 1 || W.pip.userData.act === 'victory') return 'safe';   // (nobody hits him while he holds up a find)
    if (slipping()) { if (dodgeT < PERFECT && perfectCd <= 0) perfect(); return 'dodge'; }
    if (W.blocking) { const dx = from.x - W.pip.position.x, dz = from.z - W.pip.position.z, l = Math.hypot(dx, dz) || 1, ry = W.pip.rotation.y;
      if (l < .4 || (dx * Math.sin(ry) + dz * Math.cos(ry)) / l > .1) { const p = W.pip.position, x = p.x + dx / l * .8, z = p.z + dz / l * .8, sh = item('thistle_shield').m; sh?.userData.play?.('block'); SND('clink');
        if (blockT < .26) { FX.burst('star', x, W.py + 1.3, z, { n: 14, power: 1.5 }); FX.ring(p.x, W.py, p.z, { r1: 2.6, color: 0xd9b8ff }); FX.stop(.07); FX.slow(.45, .28); strong = 3;
          if (f) { set(f, 'dizzy'); f.dizzyT = 1.9; f.commit = false; (f.v ||= new V3()).set(dx / l * 12, 0, dz / l * 12); f.vel = f.v; } told('parry', 'Perfect block! It never saw that coming.'); return 'parry'; }
        FX.burst('spark', x, W.py + 1.3, z, { n: 6, color: 0xd9b8ff }); W.knock = new V3(-dx / l * 3.4, 0, -dz / l * 3.4); FX.shake(.08); return 'block'; } }
    hurt(from); return 'hit';
  }
  function perfect() { perfectCd = .8; strong = 3.5; stars = 3.5; FX.slow(.28, .55); FX.ring(W.pip.position.x, W.py, W.pip.position.z, { r1: 2.8, life: .5, color: 0xbff4ff }); FX.burst('star', W.pip.position.x, W.py + 1.2, W.pip.position.z, { n: 10, power: 1.2 }); told('dodge', 'Perfect dodge! The next hit lands twice as hard.'); }
  const told = (k, line) => { if (!W.told[k]) { W.told[k] = true; A.say(line); } };
  const maxHearts = () => A.S().maxHearts || 3;
  function hurt(from) {
    if (W.ouch > 0 || W.pop || W.respawn !== undefined) return; useEnd(); const p = W.pip.position; W.hearts--; W.ouch = 1.05; W.atk = null; W.airAtk = null; W.hitAt = undefined; buf = 0; chain = 0;
    MODELS.pipPlay(W.pip, 'hurt'); W.vel.set(0, 0, 0); SND('hurt'); dv.set(p.x - from.x, 0, p.z - from.z); if (dv.lengthSq() < 1e-4) dv.set(0, 0, 1); dv.normalize(); W.knock = new V3(dv.x * 7.5, 0, dv.z * 7.5);
    FX.stop(.06); FX.shake(.3); FX.burst('spark', p.x, W.py + 1.2, p.z, { n: 8, color: 0xff8a7a }); FX.burst('heart', p.x, W.py + 1.9, p.z, { n: 1 });
    if (W.hearts <= 0) { W.hearts = 0; W.respawn = 1.5; FX.slow(.45, .5); }
    A.hud();
  }
  // out of hearts: he sits down, the view blinks, and he comes round somewhere safe
  function faint(dt) {
    W.respawn -= dt; if (W.respawn > 0) return; W.respawn = undefined; W.hearts = maxHearts(); W.ouch = 1.5; W.grace = 2.5; W.knock = null; W.told.faint = false;
    const far = s => s && W.foes.every(f => !f.m.visible || Math.hypot(f.m.position.x - s.x, f.m.position.z - s.z) > 8), log = [W.lastSafe, ...W.safeLog.slice().reverse()].filter(far), st = { x: W.start.x, y: W.surfAt(W.start.x, W.start.z), z: W.start.z };
    W.lastSafe = log[0] ? { ...log[0] } : st; W.safeLog = log.slice(1).reverse(); for (const f of W.foes) if (f.m.visible && f.st !== 'idle' && f.st !== 'tucked') calmDown(f); for (const s of shots) s.on = false;
    if (!A.popBack('faint')) { W.pip.position.set(st.x, 0, st.z); W.py = st.y; W.air = false; W.vy = 0; } A.hud();
  }
  function calmDown(f) { f.commit = false; f.armor = false; f.fought = 0; f.lost = 0; f.D.calm?.(f); if (!f.D.own) set(f, 'home'); }

  /* ====================== the foes ====================== */
  const set = (f, st) => { f.st = st; f.T = 0; };
  const wetAt = (x, z) => W.wetAt ? W.wetAt(x, z) : W.isWater(Math.floor(x), Math.floor(z));
  let attackers = 0, lastStart = -9;
  const may = () => attackers < 2 && clk - lastStart > .3 && !(W.grace > 0);
  function commit(f, st) { f.commit = true; attackers++; lastStart = clk; f.struck = false; f.fought = Math.max(f.fought, 2); set(f, st); }
  const crowd = () => { let n = 0; for (const f of W.foes) if (f.m.visible && f.poof === undefined && f.st !== 'idle' && f.st !== 'home' && f.st !== 'tucked' && !f.D?.fly) n++; return n; };   // how many are in this fight
  const C = { dt: 0, t: 0, d: 0, x: 0, z: 0, level: false, near: false, calm: false };       // what a foe knows this frame: how far Pip is, which way (a unit arrow), whether he is at its height and on its ground
  const face = (f, x, z, k) => { f.m.rotation.y += angDiff(Math.atan2(x, z), f.m.rotation.y) * Math.min(1, k * C.dt); };
  const go = (f, x, z, sp) => { f.m.position.x += x * sp * C.dt; f.m.position.z += z * sp * C.dt; f.want += sp * C.dt; f.moving = sp > .15; };
  const ahead = f => { tv.set(Math.sin(f.m.rotation.y), 0, Math.cos(f.m.rotation.y)); return tv; };
  function wander(f, sp) {
    const m = f.m, [px, pz, pw, pd] = f.patrol; f.wait -= C.dt; const gx = f.goal.x - m.position.x, gz = f.goal.z - m.position.z, l = Math.hypot(gx, gz);
    if (l < .3 || (f.blocked > .5 && f.wait < 0)) { if (f.wait <= 0) { const e = Math.min(.8, pw * .3, pd * .3); f.goal.set(px + e + Math.random() * (pw - 2 * e), 0, pz + e + Math.random() * (pd - 2 * e)); f.wait = rnd(1.5, 3.5); f.blocked = 0; } else return; }
    if (l > .01) { face(f, gx, gz, 5); go(f, gx / l, gz / l, sp); }
  }
  /* a lunge: crouch and shiver (the tell), then a straight dash along the way it faced when it let go */
  function lunge(f, o) {
    const D = f.D;
    if (f.st === 'tell') { if (f.T < o.tell - .12) face(f, C.x, C.z, o.turn || 8); if (f.T >= o.tell) { ahead(f); f.dx = tv.x; f.dz = tv.z; set(f, 'strike'); f.m.userData.play?.(o.move); f.blocked = 0; } return; }
    if (f.st === 'strike') {
      const k = f.T / o.time; go(f, f.dx, f.dz, o.speed * (k < .75 ? 1 : 1 - (k - .75) * 2.6)); f.moving = false;
      if (Math.random() < C.dt * 30) FX.burst(D.water ? 'splash' : 'dust', f.m.position.x, f.m.position.y, f.m.position.z, { n: 1, color: D.water ? undefined : groundTone(f.m.position.x, f.m.position.z) });
      touch(f, o.reach); if (f.T >= o.time) { set(f, 'recover'); f.commit = false; f.cd = rnd(D.cd[0], D.cd[1]); } return;
    }
    if (f.st === 'recover' && f.T >= o.rest) { set(f, 'free'); f.think = 0; }
  }
  // does its body meet Pip's? A dodge at the last moment counts from a little farther off
  function touch(f, reach, front = .35) {
    if (f.struck) return null; const m = f.m, p = W.pip.position, dx = p.x - m.position.x - Math.sin(m.rotation.y) * front, dz = p.z - m.position.z - Math.cos(m.rotation.y) * front, d = Math.hypot(dx, dz);
    if (d > reach + (slipping() && dodgeT < PERFECT ? .7 : 0) || Math.abs(W.py - m.position.y) > (f.D.water ? 1.7 : 1.25)) return null; f.struck = true; const r = blow(f, m.position); if ((r === 'hit' || r === 'block') && !f.D.own) { f.T += .15; (f.v ||= new V3()).set(-Math.sin(m.rotation.y) * 6, 0, -Math.cos(m.rotation.y) * 6); f.vel = f.v; } return r;
  }
  /* how each kind acts. hp: hits it takes; rad, tall: its size; see: how near it notices Pip; ring: how far it circles;
     range: how near it attacks from; cd: seconds between its attacks; attack(f): starts one; run(f): its own states */
  const KIND = {
    thornbug: { hp: 3, rad: 1, tall: 1.8, see: 8, walk: 1.1, chase: 3.3, circle: 2.3, ring: 3.6, range: [0, 4.6], cd: [1.1, 2], coins: 2,
      attack: f => commit(f, 'tell'), run: f => lunge(f, { tell: .58, move: 'lunge', time: .36, speed: 10, reach: 1.2, rest: 1.15 }) },
    bramblehog: { hp: 4, rad: 1, tall: 1.4, see: 9, walk: 1.2, chase: 2.6, circle: 1.7, ring: 5, range: [1.2, 8.5], cd: [1.8, 2.8], coins: 4, heavy: true,
      guardSay: "Ouch! It's all prickles when it's rolled up. Hit it while it rests.", guard: (f, d, how) => (f.st === 'curl' || f.st === 'strike') && how !== 'fire',
      attack: f => { commit(f, 'tell'); f.armor = true; f.m.userData.play?.('telegraph'); },
      run: f => {
        const u = f.m.userData;
        if (f.st === 'tell') { face(f, C.x, C.z, 7); if (f.T > .62) { set(f, 'curl'); u.play?.('roll'); } }
        else if (f.st === 'curl') { face(f, C.x, C.z, 5); if (f.T > .36) { ahead(f); f.dx = tv.x; f.dz = tv.z; f.blocked = 0; f.trip = 0; set(f, 'strike'); FX.burst('dust', f.m.position.x, f.m.position.y, f.m.position.z, { n: 6, power: 1.5, color: groundTone(f.m.position.x, f.m.position.z) }); } }
        else if (f.st === 'strike') {
          const sp = Math.min(9, 4 + f.T * 22); u.rollSpeed = sp; go(f, f.dx, f.dz, sp); f.moving = false; f.trip += sp * C.dt; if (Math.random() < C.dt * 26) FX.burst('dust', f.m.position.x - f.dx * .6, f.m.position.y, f.m.position.z - f.dz * .6, { n: 1, color: groundTone(f.m.position.x, f.m.position.z) });
          const r = touch(f, 1.35, .1), stopIt = st => { f.commit = false; f.armor = false; u.play?.('uncurl'); u.rolling = false; f.cd = rnd(1.8, 2.8); set(f, st); };
          if (r === 'hit' || r === 'block') { stopIt('recover'); (f.v ||= new V3()).set(-f.dx * 5, 0, -f.dz * 5); f.vel = f.v; }
          else if (r !== 'parry' && f.blocked > .06 && f.T > .08) { f.dizzyT = 2.3; stopIt('dizzy'); (f.v ||= new V3()).set(-f.dx * 4, 0, -f.dz * 4); f.vel = f.v; FX.burst('dust', f.m.position.x + f.dx, f.m.position.y + .6, f.m.position.z + f.dz, { n: 7, power: 2 }); FX.burst('leaf', f.m.position.x + f.dx, f.m.position.y + 1, f.m.position.z + f.dz, { n: 6 }); if (C.d < 12) { FX.shake(.1); SND('squash'); } }
          else if (r === 'parry') { u.play?.('uncurl'); u.rolling = false; f.armor = false; }
          else if (f.T > 1.15) stopIt('recover');
        } else if (f.st === 'recover' && f.T > 1.25) { set(f, 'free'); f.think = 0; }
      },
      hurt: (f, dmg, how) => { if (how === 'fire' || f.st === 'curl' || f.st === 'strike') { f.armor = false; f.m.userData.play?.('uncurl'); f.m.userData.rolling = false; f.dizzyT = 1.8; set(f, 'dizzy'); } else if (!f.armor) { if (f.st !== 'dizzy') set(f, 'stagger'); } else f.commit = true; },
      calm: f => { f.m.userData.play?.('uncurl'); f.m.userData.rolling = false; } },
    puffcap: { hp: 2, rad: .8, tall: 1.55, see: 9.5, walk: .7, chase: 1.9, circle: 1.1, ring: 5.6, shy: 3.6, range: [2.2, 8.5], cd: [1.7, 2.7], coins: 3,
      attack: f => { commit(f, 'tell'); f.launched = false; },
      run: f => {
        const m = f.m, u = m.userData, p = W.pip.position;
        if (f.st === 'tell') { face(f, C.x, C.z, 7);   // swell, squash, and up it goes; the ring shows where from the first moment
          if (f.T > .3 && !f.puffed) { f.puffed = true; u.play?.('lob'); } if (f.T < .5) { f.ax = p.x + W.vel.x * .3; f.az = p.z + W.vel.z * .3; const l = Math.hypot(f.ax - m.position.x, f.az - m.position.z), k = l > 8.5 ? 8.5 / l : 1; f.ax = m.position.x + (f.ax - m.position.x) * k; f.az = m.position.z + (f.az - m.position.z) * k; f.ay = groundY(f.ax, f.az, m.position.y); }
          FX.mark(f.ax, f.ay, f.az, SPORE_R, .17, 0xd8381a, .25 + .6 * sm(f.T / .4));
          if (f.T > .66) { f.puffed = false; f.shot = shoot(f, f.ax, f.ay, f.az); set(f, 'strike'); FX.burst('spore', m.position.x, m.position.y + 1.6, m.position.z, { n: 6, power: .5, size: .6 }); SND('jump'); } }
        else if (f.st === 'strike') { if (!f.shot || !f.shot.on || f.shot.back || f.T > 1.4) { f.commit = false; f.cd = rnd(1.7, 2.7); set(f, 'recover'); } }
        else if (f.st === 'recover' && f.T > .9) { set(f, 'free'); f.think = 0; }
      } },
    mosslug: { hp: 4, rad: 1.25, tall: 2.25, see: 6.5, walk: .5, chase: 1, circle: .6, ring: 2.4, range: [0, 3.3], cd: [1.2, 2], coins: 4, heavy: true, shell: true,
      guardSay: 'Clink! Its shell is shut. Wait for it to peek out, or drive down on it from above.', guard: (f, d, how) => f.st === 'guard' && how !== 'dive' && how !== 'fire' && f.T > .12,
      attack: f => commit(f, 'tell'),
      run: f => { const u = f.m.userData;
        if (f.st === 'guard') { if (f.T > f.shut) { u.play?.('unguard'); f.hurtN = 0; f.cd = Math.min(f.cd, .5); set(f, 'free'); f.think = 0; f.open = 1.6; } return; }
        lunge(f, { tell: .72, turn: 4, move: 'x', time: .4, speed: 5.6, reach: 1.45, rest: 1.5 }); },
      hurt: (f, dmg, how) => { f.hurtN = (f.hurtN || 0) + 1; if (f.st === 'guard') { f.m.userData.play?.('unguard'); f.dizzyT = 2.2; f.hurtN = 0; set(f, 'dizzy'); } else if (f.st !== 'dizzy') { if (f.hurtN >= 2) shut(f); else set(f, 'stagger'); } },
      calm: f => f.m.userData.play?.('unguard') },
    glimmerwing: { hp: 1, rad: .9, tall: 1.2, see: 7, walk: .9, coins: 1, heart: .5, ring: 6, own: true, fly: 1.1, s: .55,
      brain: glimmer },
    pondskater: { hp: 2, rad: 1.1, tall: .9, see: 9, walk: 1.5, chase: 3.6, circle: 2.8, ring: 4.4, range: [0, 5.4], cd: [1.7, 2.8], coins: 3, water: true,
      attack: f => commit(f, 'tell'), run: f => { if (f.st === 'tell' && f.T > .42 && !f.puffed) { f.puffed = true; f.m.userData.play?.('bump'); } if (f.st !== 'tell') f.puffed = false; lunge(f, { tell: .62, turn: 9, move: 'x', time: .44, speed: 9, reach: 1.45, rest: 1.2 }); } },
    // its stone front shrugs off a hit from in front (and all round while it is a block: that wakes it); dazed, it is open
    snapclaw: { hp: 3, rad: 1, tall: 1.35, see: 3.6, coins: 4, own: true, heavy: true, brain: snap,
      guardSay: 'Clink! Its stone shell is too hard from the front. Get round behind it!',
      guard: (f, d) => { if (f.st === 'dizzy') return false; if (f.st === 'tucked' || f.st === 'home') { wakeUp(f); return true; } const ry = f.m.rotation.y, l = Math.hypot(d.x, d.z) || 1; return (Math.sin(ry) * -d.x + Math.cos(ry) * -d.z) / l > .45; },
      hurt: f => { if (f.st === 'pinch') { f.st = 'out'; f.T = 0; } f.stun = .4; } }
  };
  KIND.thornbug2 = KIND.thornbug;
  const shut = f => { f.commit = false; f.shut = rnd(1.5, 2.3); set(f, 'guard'); f.m.userData.play?.('guard'); };
  function setup(f) {
    const D = f.D = KIND[f.k] || KIND.thornbug, F = ROOM.FOES[f.k] || {}, m = f.m; f.S = (F.scale || 1) * (f.s || D.s || 1); m.scale.setScalar(f.S); m.rotation.order = 'YXZ';
    Object.assign(f, { hp: D.hp, st: f.st && D.own ? f.st : 'idle', T: 0, cd: rnd(.3, 1), think: 0, opt: 'circle', side: Math.random() < .5 ? 1 : -1, fought: 0, lost: 0, blocked: 0, want: 0, commit: false, armor: false, y: m.position.y, hop: 0, sq: 0, rx: 0, rz: 0, called: 0, hurtN: 0, wait: f.wait ?? 0 });
    f.guard ||= D.guard; if (D.guardSay && !f.guardSay) f.guardSay = D.guardSay;
    const [px, pz, pw, pd] = f.patrol, g = f.shell ? 0 : D.water ? 6 : W.layered?.(px - 4, pz - 4, px + pw + 4, pz + pd + 4) ? .9 : 3;   // its ground: the patrol box and a few steps round it (none on Rootback's back; more on open water; hardly any under a wood's walkways)
    f.box = [Math.max(.8, px - g), Math.max(.8, pz - g), Math.min(W.size[0] - .8, px + pw + g), Math.min(W.size[1] - .8, pz + pd + g)];
    f.solid = W.solids.filter(([x, z, r]) => x > f.box[0] - r - 1 && x < f.box[2] + r + 1 && z > f.box[1] - r - 1 && z < f.box[3] + r + 1);
    if (!f.fused && !f.mat && !m.userData.legs?.some?.(l => l.isMesh)) { f.fused = true; fuse(m, f.k); }
    f.mats = []; m.traverse(o => { if (o.isMesh && o.material.emissive && !f.mats.includes(o.material) && o.visible) f.mats.push(o.material); });
    return D;
  }
  // what a free foe does next: each thing it could do gets a score, the best one wins
  function choose(f) {
    const D = f.D, d = C.d, low = f.hp <= 1 && D.hp > 1, others = attackers; let act = 'circle', s = .4 + .1 * others + (low ? .08 : 0) + Math.random() * .08;
    const vote = (a, v) => { if (v > s) { s = v; act = a; } };
    if (d > D.ring + .5) vote('close', .5 + Math.min(.4, (d - D.ring) * .13));
    if (d < (D.shy || D.ring * .55)) vote('back', .46 + ((D.shy || D.ring * .55) - d) * .3 + (low ? .15 : 0) + (f.cd > .8 ? .1 : 0));
    if (f.cd <= 0 && may() && C.level && (f.unseen < .2 || f.unseen > 2.2) && d >= D.range[0] && d <= D.range[1] && clearTo(f)) vote('attack', .85 + (d < D.range[1] * .8 ? .15 : 0) + (W.atk && f.st !== 'stagger' ? .1 : 0) - (low ? .1 : 0) + Math.random() * .1);   // (Pip's sword is busy with someone else: a good moment)
    if (D.shell && f.open <= 0 && W.atk && d < 3.4) vote('guard', .9);
    return act;
  }
  // nothing solid and no drop between it and Pip (looked at in three places)
  function clearTo(f) { if (f.D.water) return true; const m = f.m.position, p = W.pip.position; for (const k of [.3, .55, .8]) { const y = W.surfAt(m.x + (p.x - m.x) * k, m.z + (p.z - m.z) * k); if (y > m.y + 1.1 || (y < m.y - 1.6 && f.k !== 'puffcap')) return false; } return true; }
  /* is it inside the picture? A foe out of view holds back a couple of seconds before it may start an attack (the camera turns
     to it meanwhile), and one that attacks from out of view is shown by a red mark at the picture's edge (shared/hud.js) */
  function inView(m, tall) { const e = A.camera.matrixWorldInverse.elements, pr = A.camera.projectionMatrix.elements, x = m.position.x, y = m.position.y + tall * .5, z = m.position.z, vz = e[2] * x + e[6] * y + e[10] * z + e[14]; if (vz > -.3) return false;
    const vx = e[0] * x + e[4] * y + e[8] * z + e[12], vy = e[1] * x + e[5] * y + e[9] * z + e[13]; return Math.abs(vx * pr[0]) < -vz * 1.02 && Math.abs(vy * pr[5]) < -vz * 1.02; }
  function brain(f) {
    const D = f.D; f.called = Math.max(0, f.called - C.dt); f.open = Math.max(0, (f.open || 0) - C.dt);
    const sees = C.near && !W.grace && (C.level || W.air) && C.d < (f.called > 0 ? 17 : D.see);
    switch (f.st) {
      case 'idle': if (sees && C.level) { set(f, 'alert'); SND('foe_alert'); for (const o of W.foes) if (o !== f && o.m.visible && o.st === 'idle' && Math.hypot(o.m.position.x - f.m.position.x, o.m.position.z - f.m.position.z) < 10) o.called = 4; }   // friends close by look up too
        else wander(f, D.walk); return;
      case 'alert': face(f, C.x, C.z, 10); if (f.T > .4) { set(f, 'free'); f.think = 0; f.cd = crowd() > 1 ? rnd(0, .4) : rnd(.3, .9); } return;
      case 'home': { const gx = f.home.x - f.m.position.x, gz = f.home.z - f.m.position.z, l = Math.hypot(gx, gz);
        if (f.T > .8 && sees && C.level && C.d < D.see * .8) { set(f, 'alert'); return; } if (l < .6 || f.T > 9) { f.hp = D.hp; f.goal.copy(f.home); f.wait = 1; set(f, 'idle'); return; } face(f, gx, gz, 5); go(f, gx / l, gz / l, D.walk * 1.6); return; }
      case 'stagger': if (f.T > .42) { set(f, 'free'); f.think = 0; } return;
      case 'dizzy': if (f.T > (f.dizzyT || 1.6)) { set(f, 'free'); f.think = 0; f.armor = false; } return;
      case 'free': break;
      default: D.run(f); return;
    }
    // free: is Pip still about?
    if (!C.near || (!C.level && !W.air) || C.d > D.see + 6) { f.lost += C.dt; if (f.lost > 1.3) { f.lost = 0; calmDown(f); return; } } else f.lost = 0;
    f.think -= C.dt; if (f.think <= 0) { f.think = rnd(.1, .22); f.opt = choose(f); if (f.blocked > .2) { f.side = -f.side; f.blocked = 0; } }
    if (f.opt === 'attack') { if (may()) { f.opt = 'circle'; D.attack(f); return; } f.opt = 'circle'; }
    if (f.opt === 'guard') { f.opt = 'circle'; shut(f); return; }
    face(f, C.x, C.z, 7);
    if (f.opt === 'close') go(f, C.x, C.z, D.chase); else if (f.opt === 'back') go(f, -C.x, -C.z, D.chase * .7);
    else { // circle: round Pip at its own distance, away from the nearest friend so they spread out
      let push = 0; for (const o of W.foes) if (o !== f && o.m.visible && o.st !== 'idle' && o.poof === undefined) { const ox = o.m.position.x - f.m.position.x, oz = o.m.position.z - f.m.position.z; if (ox * ox + oz * oz < 9) push += (ox * -C.z + oz * C.x) > 0 ? -1 : 1; }
      const s = push ? Math.sign(push) : f.side, pull = clamp((C.d - D.ring) * .5, -1, 1); let x = -C.z * s + C.x * pull, z = C.x * s + C.z * pull; const l = Math.hypot(x, z) || 1; go(f, x / l, z / l, D.circle); }
  }
  /* Glimmerwing: harmless and shy. It flares its eye-spots, which calls every foe nearby to look, and flutters off */
  function glimmer(f) {
    const m = f.m, u = m.userData;
    if (f.stun > 0) { f.stun -= C.dt; return; }
    if (f.st === 'flee') { const k = f.T < 2.6; if (k) { const s = f.side * .5; let x = -C.x - C.z * s, z = -C.z + C.x * s; const l = Math.hypot(x, z) || 1; face(f, x, z, 6); go(f, x / l, z / l, 5.2 * (f.T < 2 ? 1 : .5)); f.high = 2.6; } else { f.high = 1.1; set(f, 'idle'); f.cd = 5; } return; }
    if (f.st === 'flash') { face(f, C.x, C.z, 8); f.high = 1.7; if (f.T > .75) set(f, 'flee'); return; }
    if (C.near && C.d < f.D.see && f.cd <= 0 && !W.grace) {
      set(f, 'flash'); u.play?.('flash'); SND('foe_alert'); FX.ring(m.position.x, m.position.y - .8, m.position.z, { r1: 9, life: .8, w: .3, color: 0xffe89a, alpha: .7 }); FX.burst('star', m.position.x, m.position.y + .6, m.position.z, { n: 10 });
      for (const o of W.foes) if (o !== f && o.m.visible && o.poof === undefined && !o.D?.own && Math.hypot(o.m.position.x - m.position.x, o.m.position.z - m.position.z) < 17) { o.called = 7; o.cd = Math.min(o.cd ?? 1, .6); }
      return; }
    f.high = 1.1; wander(f, f.D.walk);
  }
  /* Snapclaw: a sandstone block that wakes when Pip comes close. Its front turns toward him slowly, so a roll or a dash
     gets round behind it, where it is soft (and a bounce on its block leaves it reeling) */
  const PINCH_AT = 2.3, BITE = 2.5, TELL = .3;
  function snap(f) {
    const m = f.m, u = m.userData; if (f.stun > 0) { f.stun -= C.dt; return; }
    const wake = C.d < f.D.see && C.level && !W.grace;
    if (f.st === 'tucked') { if (wake) wakeUp(f); return; }
    if (f.st === 'dizzy') { if (f.T > (f.dizzyT || 1.6)) set(f, 'out'); return; }
    if (f.st === 'pop') { face(f, C.x, C.z, 2); if (f.T > .7) { set(f, 'out'); f.cd = .5; } return; }
    if (f.st === 'home') { const gx = f.home.x - m.position.x, gz = f.home.z - m.position.z, l = Math.hypot(gx, gz); if (wake) { set(f, 'out'); return; }
      if (l < .25 || f.T > 9) { f.m.rotation.y += angDiff(f.face, m.rotation.y) * Math.min(1, C.dt * 4); if (Math.abs(angDiff(f.face, m.rotation.y)) < .06) { set(f, 'tucked'); f.hp = f.D.hp; u.setTucked?.(true); } return; } face(f, gz, -gx, 3); go(f, gx / l, gz / l, 1.3); return; }
    if (f.st === 'pinch') { // claws up (the tell), snap, and a slow draw back: the moment to get behind it
      if (f.T < TELL) face(f, C.x, C.z, 3); if (f.T >= TELL && !f.puffed) { f.puffed = true; u.play?.('pinch'); }
      if (f.T > TELL + .3 && !f.struck) { ahead(f); if (C.d < BITE + (slipping() && dodgeT < PERFECT ? .6 : 0) && tv.x * C.x + tv.z * C.z > .4 && Math.abs(W.py - m.position.y) < 1.25) { f.struck = true; blow(f, m.position); } }
      if (f.T > TELL + .55) { f.struck = true; f.commit = false; } if (f.T > TELL + 1.05 && f.st === 'pinch') set(f, 'out'); return; }
    if (C.d > 9 || !C.near || !C.level) { f.lost += C.dt; if (f.lost > 2.5) { set(f, 'home'); f.lost = 0; return; } } else f.lost = 0;
    face(f, C.x, C.z, 1.6);
    if (C.d < PINCH_AT && f.cd <= 0 && C.level && may()) { commit(f, 'pinch'); f.puffed = false; f.cd = 2; return; }
    if (f.T > 1.3) { f.T = 0; f.side = -f.side; }
    ahead(f); let x = tv.z * f.side * 1.7, z = -tv.x * f.side * 1.7; if (C.d > PINCH_AT - .1) { x += C.x * 1.3; z += C.z * 1.3; } const l = Math.hypot(x, z) || 1; go(f, x / l, z / l, l);
  }
  function wakeUp(f) { set(f, 'pop'); f.m.userData.setTucked?.(false); f.m.userData.play?.('popout'); f.fought = 0; SND('foe_alert'); FX.burst('dust', f.m.position.x, f.m.position.y, f.m.position.z, { n: 7, power: 1.4 }); }

  /* keeping to its ground. Water foes stay on water, everyone else off it; nobody steps up or down more than a stair */
  function contain(f, ox, oz) {
    const m = f.m, p = m.position, D = f.D, b = f.box, ix = p.x, iz = p.z;
    for (const [x, z, r] of f.solid) { const dx = p.x - x, dz = p.z - z, dd = Math.hypot(dx, dz), R = r + D.rad * .65; if (dd < R && dd > 0) { p.x = x + dx / dd * R; p.z = z + dz / dd * R; } }
    for (const o of W.foes) { if (o === f || !o.m.visible || o.poof !== undefined || !o.D || !!o.D.fly !== !!D.fly) continue; const dx = p.x - o.m.position.x, dz = p.z - o.m.position.z, dd = Math.hypot(dx, dz), R = (D.rad + o.D.rad) * .95; if (dd < R && dd > .001) { const k = Math.min(R - dd, 3 * C.dt); p.x += dx / dd * k; p.z += dz / dd * k; } }
    if (!D.fly && !f.shell) { const dx = p.x - W.pip.position.x, dz = p.z - W.pip.position.z, dd = Math.hypot(dx, dz), R = D.rad * .7 + .3; if (dd < R && dd > .001 && Math.abs(W.py - f.y) < 1.2) { const k = Math.min(R - dd, 7 * C.dt); p.x += dx / dd * k; p.z += dz / dd * k; } }
    if (!D.fly && !D.water) A.pushOut(p, Math.min(.6, D.rad * .6), f.y, .55);
    p.x = clamp(p.x, b[0], b[2]); p.z = clamp(p.z, b[1], b[3]);
    const ok = (x, z) => D.fly ? true : D.water ? wetAt(x, z) && wetAt(x + .5, z) && wetAt(x - .5, z) && wetAt(x, z + .5) && wetAt(x, z - .5) : !wetAt(x, z) && Math.abs(W.surfAt(x, z) - W.surfAt(ox, oz)) < .6;
    if (!ok(p.x, p.z)) { if (ok(p.x, oz)) p.z = oz; else if (ok(ox, p.z)) p.x = ox; else { p.x = ox; p.z = oz; } if (f.vel) f.vel = null; if (f.st === 'idle') f.goal.set(p.x, 0, p.z); }
    const did = Math.hypot(p.x - ox, p.z - oz); f.blocked = f.want > .001 && did < f.want * .45 ? f.blocked + C.dt : Math.max(0, f.blocked - C.dt * 3);
  }
  const groundY = (x, z, y) => { const s = W.surfAt(clamp(x, .1, W.size[0] - .1), clamp(z, .1, W.size[1] - .1)); return s > y + 6 ? y : s; };
  // squash, lean and shiver on top of the model's own moves, so every kind's tell reads from across the screen
  function pose(f) {
    const D = f.D, m = f.m, T = f.T, st = f.st, t = C.t; let sq = 0, rx = 0, rz = 0, hop = 0, glow = 0;
    if (st === 'alert') hop = Math.sin(Math.min(1, T / .32) * Math.PI) * .4;
    else if (st === 'tell' || (st === 'pinch' && T < TELL + .25)) { const k = sm(T / .22); sq = .2 * k; rx = f.k === 'bramblehog' ? 0 : -.2 * k; rz = Math.sin(t * 52) * .035 * k; glow = .28 + .28 * Math.sin(T * 26); }
    else if (st === 'strike' && !f.guard) { sq = -.12; rx = f.k === 'puffcap' ? 0 : .12; }
    else if (st === 'recover') { sq = .1 * (1 - sm((T - .7) / .4)); rx = .1; rz = Math.sin(t * 5) * .05; }
    else if (st === 'dizzy') { rz = Math.sin(t * 6.5) * .13; rx = Math.cos(t * 6.5) * .07; for (let i = 0; i < 3; i++) { const a = t * 5 + i * 2.094; FX.blob('shard', m.position.x + Math.cos(a) * .62, m.position.y + D.tall + .35 + Math.sin(a * 2) * .06, m.position.z + Math.sin(a) * .62, .1, .17, .1, 0xffe27a, 1, a); } }
    else if (st === 'stagger') { rx = -.22 * (1 - sm(T / .4)); sq = .08; }
    const k = Math.min(1, C.dt * 16); f.sq += (sq - f.sq) * k; f.rx += (rx - f.rx) * k; f.rz += (rz - f.rz) * k; f.hop += (hop - f.hop) * Math.min(1, C.dt * 30);
    m.scale.set(f.S * (1 + f.sq * .5), f.S * (1 - f.sq), f.S * (1 + f.sq * .5)); m.rotation.x = f.rx; m.rotation.z = f.rz;
    // white-hot for a blink when it is hit, glowing red as it winds up (its own paint still shows through)
    if (f.k === 'mosslug' || f.k === 'puffcap') m.userData.setFlash(0);   // (these two also flash by themselves: once is enough)
    const hot = f.flash > 0; if (hot || glow || f.lit) { f.lit = hot || glow > 0; const e = hot ? .8 : glow * 1.5; for (const q of f.mats) q.emissive.setRGB(e, hot ? e * .85 : e * .16, hot ? e * .6 : e * .04); }
    // the mark over its head: gold when it notices Pip, red just before a blow. Then its health, only while it is being fought
    const top = m.position.y + (D.tall + .42) * Math.max(1, f.S), close = clamp(A.camera.position.distanceTo(m.position) / 8, .4, 1);   // (smaller right by the camera, so it never fills the screen)
    if (st === 'alert' || ((st === 'tell' || st === 'pinch') && T < .5)) { const c = st === 'alert' ? 0xffd23a : 0xff4a2a, s = (1.35 + .6 * (1 - sm(T / .14))) * close; FX.blob('shard', m.position.x, top + .1 + .52 * close, m.position.z, .11 * s, .3 * s, .06, c, 1, 0, 0, true); FX.blob('shard', m.position.x, top + .06, m.position.z, .1 * s, .1 * s, .06, c, 1, 0, 0, true); }
    else if (f.fought > 0 && f.hp > 0) FX.pips(m.position.x, top + .12, m.position.z, f.hp, D.hp, close);
  }
  const drawn = m => m.userData.seen !== false;
  /* every frame, all the foes (play.js step) */
  function foes(dt, t) {
    C.dt = dt; C.t = t; C.calm = W.intro < 1 || !!W.pop || W.respawn !== undefined || !!W.leaving || busy() || (typeof document !== 'undefined' && document.body.classList.contains('gTitle'));
    W.grace = Math.max(0, (W.grace || 0) - dt); attackers = 0; for (const f of W.foes) if (f.commit && f.m.visible) attackers++;
    let near = 9, eng = null, awake = false; const p = W.pip.position;
    for (const f of W.foes) {
      const D = f.D || setup(f), m = f.m; let dx = p.x - m.position.x, dz = p.z - m.position.z, d = Math.hypot(dx, dz);
      if (f.poof !== undefined) { f.poof -= dt; m.scale.setScalar(Math.max(.01, f.S * f.poof / .3)); m.rotation.y += dt * 14; if (f.poof <= 0) { f.poof = undefined; m.visible = false; f.respawn = 60; } else if (drawn(m)) m.userData.anim?.(m, t, false, dt); continue; }
      if (f.respawn !== undefined) { if (d > 35) f.respawn -= dt; if (f.respawn <= 0) back(f); continue; }
      if (!m.visible) { f.commit = false; continue; }
      f.moving = false; f.want = 0; f.unseen = d < 24 && !inView(m, D.tall) ? (f.unseen || 0) + dt : 0;
      if (d > 90) { if (drawn(m)) m.userData.anim?.(m, t, false, dt); continue; }
      const ox = m.position.x, oz = m.position.z; if (f.wasHidden) { f.wasHidden = false; f.y = m.position.y; }
      if (!C.calm) {
        C.d = d; C.x = d > .001 ? dx / d : 0; C.z = d > .001 ? dz / d : 1; C.level = Math.abs(W.py - f.y) < (D.water ? 2 : 2.3); const b = f.box; C.near = p.x > b[0] - 2.5 && p.x < b[2] + 2.5 && p.z > b[1] - 2.5 && p.z < b[3] + 2.5;
        f.T += dt; f.cd -= dt; if (f.fought > 0) f.fought -= dt; if (f.fought <= 0 && f.st === 'idle') f.hp = D.hp;
        if (D.brain) D.brain(f); else brain(f);
      } else if (f.st === 'idle') { C.d = d; wander(f, D.walk || 1); }
      if (f.vel) { m.position.x += f.vel.x * dt; m.position.z += f.vel.z * dt; f.vel.multiplyScalar(Math.max(0, 1 - dt * 6)); if (f.vel.lengthSq() < .02) f.vel = null; }
      if (m.position.x !== ox || m.position.z !== oz || f.st !== 'idle') contain(f, ox, oz);
      const gy = W.surfAt(m.position.x, m.position.z) + (D.fly ? (f.high ?? 1.1) : 0); f.y += (gy - f.y) * Math.min(1, dt * (D.fly ? 3 : 12)); m.position.y = f.y + f.hop;
      f.flash = Math.max(0, (f.flash || 0) - dt); if (f.squashed > 0) f.squashed -= dt;
      if (drawn(m)) { m.userData.anim?.(m, t, f.moving, dt); if (f.k === 'puffcap' && m.userData.parts?.spore) m.userData.parts.spore.visible = false; }
      if (d < 60) pose(f);
      const up = f.st !== 'idle' && f.st !== 'home' && f.st !== 'tucked' && f.st !== 'flee' && f.st !== 'flash'; m.userData.must = up && d < 20; if (up && d < 14) awake = true; if (up && d < near) { near = d; eng = f; }
    }
    W.fighting = awake && !C.calm; W.engaged = eng; return eng;
  }
  function back(f) { const m = f.m, D = f.D; f.respawn = undefined; m.position.set(f.home.x, 0, f.home.z); m.position.y = f.y = W.surfAt(f.home.x, f.home.z); f.goal.copy(f.home); f.hp = D.hp; f.vel = null; f.fought = 0; f.hits = 0; f.armor = f.commit = false; f.cd = 1; m.scale.setScalar(f.S); m.rotation.x = m.rotation.z = 0; m.visible = true; if (!D.own) set(f, 'idle'); else { f.st = 'idle'; f.T = 0; } D.calm?.(f); f.reset?.(f); }
  /* coming down on a foe's head: a bounce, and a small foe is beaten. A shut shell or prickles only bounce him */
  function stomp() {
    if (W.vy >= -1 || W.airAtk) return; const p = W.pip.position;
    for (const f of W.foes) { const m = f.m; if (!m.visible || f.poof !== undefined || f.squashed > 0) continue; const D = f.D || setup(f), top = m.position.y + D.tall * f.S, h = W.py - m.position.y;
      if (Math.hypot(p.x - m.position.x, p.z - m.position.z) < .98 * Math.max(1, D.rad * f.S) && h > .25 && W.py <= top + .2) {
        W.vy = 8.5; W.py = Math.max(W.py, top); W.airJumps = 1; W.takeY = W.py; f.squashed = .3; f.sq = .45; f.fought = 4; f.flash = .16; FX.ring(p.x, W.py, p.z, { r1: 1.3, life: .25 }); FX.stop(.035); MODELS.pipPlay(W.pip, 'jump');
        dv.set(m.position.x - p.x, 0, m.position.z - p.z);
        if (f.k === 'snapclaw' ? (f.st === 'tucked' ? (wakeUp(f), true) : true) : f.guard && f.guard(f, dv, 'stomp')) { SND('clink'); m.userData.play?.('hurt'); FX.burst('spark', p.x, W.py, p.z, { n: 5, color: 0xe8f0f4 }); if (f.k === 'snapclaw' && f.st !== 'pop') { f.commit = false; f.dizzyT = 1.5; set(f, 'dizzy'); } }   // a bounce on the crab's block does no harm, but it reels, and for a moment its front is open
        else { SND('squash'); FX.burst('dust', m.position.x, m.position.y, m.position.z, { n: 6, power: 1.6 }); f.hp -= D.heavy ? 2 : 9; if (f.hp <= .01) kill(f); else { f.commit = false; f.armor = false; D.calm?.(f); f.dizzyT = 1.2; set(f, 'dizzy'); m.userData.play?.('hurt'); } }
        return; } }
  }

  /* ---------- the Puffcap's spores ---------- */
  const SPORE_R = 1.5;
  function shoot(f, x, y, z) { const s = shots.find(q => !q.on) || shots[0], m = f.m.position; Object.assign(s, { on: true, back: false, by: f, x0: m.x, y0: m.y + 1.7, z0: m.z, x: m.x, y: m.y + 1.7, z: m.z, tx: x, ty: y, tz: z, T: 0, dur: 1.02 }); return s; }
  function batBack(s) { const m = s.by && s.by.m.visible ? s.by.m.position : null, ry = W.pip.rotation.y; Object.assign(s, { back: true, x0: s.x, y0: s.y, z0: s.z, tx: m ? m.x : s.x + Math.sin(ry) * 7, tz: m ? m.z : s.z + Math.cos(ry) * 7, T: 0, dur: .5 }); s.ty = m ? m.y : groundY(s.tx, s.tz, W.py); FX.burst('spark', s.x, s.y, s.z, { n: 8 }); FX.stop(.04); SND('sword_hit'); told('bat', 'Pip bats the spore right back!'); }
  function flyShots(dt) {
    for (const s of shots) { if (!s.on) continue; s.T += dt; const k = Math.min(1, s.T / s.dur), h = s.back ? 1.2 : 3.2; s.x = lerp(s.x0, s.tx, k); s.z = lerp(s.z0, s.tz, k); s.y = lerp(s.y0, s.ty + .2, k) + 4 * h * k * (1 - k);
      const w = .3 + .03 * Math.sin(s.T * 30); FX.blob('puff', s.x, s.y, s.z, w, w, w, 0xf6c830, .5, s.T * 9, s.T * 6); if (Math.random() < dt * 24) FX.burst('spore', s.x, s.y, s.z, { n: 1, power: .15, size: .45 });
      if (!s.back) { FX.mark(s.tx, s.ty, s.tz, SPORE_R, .17, 0xd8381a, .85); FX.mark(s.tx, s.ty, s.tz, SPORE_R * k, 9, 0xd8381a, .28); }
      if (k < 1) continue; if (!s.back && W.atk && W.atk.cut && W.atk.t < W.atk.hit && Math.hypot(W.pip.position.x - s.tx, W.pip.position.z - s.tz) < SPORE_R + .8) { batBack(s); continue; }   // his sword is already on its way: close enough
      s.on = false; FX.burst('spore', s.tx, s.ty + .2, s.tz, { n: 14 }); FX.ring(s.tx, s.ty, s.tz, { r0: .4, r1: SPORE_R + .4, color: 0xf6c830, life: .35 }); const p = W.pip.position, d = Math.hypot(p.x - s.tx, p.z - s.tz); if (d < 14) SND('squash', { gain: .6 });
      if (s.back) { for (const f of W.foes) if (f.m.visible && f.poof === undefined) { dv.set(f.m.position.x - s.tx, 0, f.m.position.z - s.tz); if (dv.length() < SPORE_R + .3) { if (dv.lengthSq() < .01) dv.set(s.tx - s.x0, 0, s.tz - s.z0); hitFoe(f, 2, dv, 7, 'fire'); } } }
      else if (d < SPORE_R + (slipping() && dodgeT < PERFECT ? .5 : 0) && Math.abs(W.py - s.ty) < 1.3) { const by = s.by && s.by.m.visible ? s.by.m.position : null; if (blow(null, W.blocking && by ? by : { x: s.tx, z: s.tz }) === 'parry') { s.x = p.x; s.z = p.z; s.y = W.py + 1.4; s.on = true; batBack(s); } } }
  }

  /* ---------- what a beaten foe leaves ---------- */
  function drop(heart, x, y, z, i, n) { const d = drops.find(q => !q.on); if (!d) return; const a = i / Math.max(1, n) * TAU + rnd(0, .8), s = n > 1 ? rnd(1.4, 2.6) : .4; Object.assign(d, { on: true, heart, x, y: y + .6, z, vx: Math.cos(a) * s, vy: rnd(5.5, 7.5), vz: Math.sin(a) * s, T: 0, floor: y, fly: false }); }
  function loot(f) {
    const D = f.D, p = f.m.position, y = D.fly ? W.surfAt(p.x, p.z) : f.y, need = W.hearts < maxHearts(), heart = need && Math.random() < (D.heart || (W.hearts <= 1 ? .5 : .25)), n = (D.coins || 2) + (heart ? 1 : 0);
    for (let i = 0; i < n; i++) drop(heart && i === 0, p.x, y, p.z, i, n);
  }
  const dm = new THREE.Matrix4(), dq = new THREE.Quaternion(), dp = new V3(), ds = new V3();
  function flyDrops(dt, t) {
    let n = 0; const p = W.pip.position;
    for (const d of drops) { if (!d.on) continue; d.T += dt; const dx = p.x - d.x, dz = p.z - d.z, dy = W.py + .9 - d.y, l = Math.hypot(dx, dz);
      if (d.fly || (d.T > .5 && (l < 3.2 && Math.abs(dy) < 3.5))) { d.fly = true; const L = Math.hypot(l, dy) || 1, s = Math.min(24, 5 + d.T * 9); d.x += dx / L * s * dt; d.y += dy / L * s * dt; d.z += dz / L * s * dt;
        if (L < .75 && !W.pop) { d.on = false; if (d.heart) { W.hearts = Math.min(maxHearts(), W.hearts + 1); SND('heart'); FX.burst('heart', p.x, W.py + 1.6, p.z); A.hud(); } else A.give('coin'); continue; } }
      else { d.vy -= 20 * dt; d.x += d.vx * dt; d.y += d.vy * dt; d.z += d.vz * dt; const g = W.surfAt(clamp(d.x, .1, W.size[0] - .1), clamp(d.z, .1, W.size[1] - .1)) + .42;
        if (d.y < g && d.vy < 0) { if (wetAt(d.x, d.z) || g > d.floor + 1.4 || g < d.floor - 1.4) d.fly = true; else { d.y = g; d.vy = d.vy < -3 ? -d.vy * .35 : 0; d.vx *= .5; d.vz *= .5; } } }
      if (d.T > 16 && !d.fly) { d.on = false; continue; } if (d.T > 13 && Math.sin(d.T * 22) > .2) continue;
      if (d.heart) { const s = .3 + .02 * Math.sin(t * 6); FX.blob('heart', d.x, d.y + .12, d.z, s, s, s, 0xff4a60, .55, t * 2.4); }
      else if (coinInst) { dq.setFromAxisAngle(dp.set(0, 1, 0), t * 4 + d.x); dm.compose(dp.set(d.x, d.y - .42, d.z), dq, ds.set(.9, .9, .9)); coinInst.setMatrixAt(n++, dm); } }
    if (coinInst) { coinInst.count = n; coinInst.visible = n > 0; if (n) coinInst.instanceMatrix.needsUpdate = true; }
  }

  /* ====================== the items ====================== */
  const item = k => ITEM.find(i => i.k === k);
  function model(k) { const it = item(k); if (!it.m) { const real = MODELS[it.make]; it.m = real ? real() : PIECES.MAKE[k](); it.m.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = false; }); } return it.m; }
  const lantern = { t: 0, light: null }, compass = { t: 0, goal: null, say: '' }, acorn = { on: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, T: 0, wind: 0, yaw: 0 }; let gustT = 0;
  const GLIDE = 2.6, LANTERN_T = 16, LANTERN_R = 12, COMPASS_T = 6;
  const isActive = k => k === 'thistle_shield' ? !!(W && W.blocking) : k === 'gale_feather' ? !!(W && W.gliding) : k === 'glowcap_lantern' ? lantern.t > 0 : k === 'star_compass' ? compass.t > 0 : acorn.on;
  // the lantern's light is made once and kept (dark), so lighting it never makes the picture stutter
  function light() { if (!owned('glowcap_lantern') && !lantern.light) return; if (!lantern.light) lantern.light = new THREE.PointLight(0xffc890, 0, 16, 1.4); if (lantern.light.parent !== A.scene) A.scene.add(lantern.light); lantern.light.intensity = 0; }
  // an item's model is made as soon as Pip owns it, so its pictures are ready the first time he uses it
  let warmN = -1;
  const models = () => ITEM.filter(it => owned(it.k)).map(it => model(it.k));   // for the warm-up drawing (shared/look.js)
  function warm() { let n = 0; for (const it of ITEM) if (owned(it.k)) { n++; model(it.k); } warmN = n; light(); }
  function use() {
    if (!W || W.climb || W.intro < 1 || W.pop || W.respawn !== undefined || busy()) return false; const it = equipped(); if (!it) return false; useHeld = true; const pip = W.pip, p = pip.position;
    if (it.k === 'thistle_shield') return raise();
    if (it.k === 'gale_feather') { if (W.air) return true; if (it.cool > 0 || !free()) return false; it.cool = it.cd; gust(); return true; }
    if (it.cool > 0) return false;
    if (it.k === 'ember_acorn') { if (!free()) return false; it.cool = it.cd; const w = A.want(); let yaw = w.on ? Math.atan2(w.x, w.z) : pip.rotation.y; const t = aim(yaw, 12); acorn.far = 7; if (t) { yaw = t.a; acorn.far = Math.max(1.5, t.d); acorn.to = t.f; } else { acorn.to = null; const k = nearCrack(yaw, 12); if (k) { yaw = Math.atan2(k.cx - p.x, k.cz - p.z); acorn.far = Math.max(1, Math.hypot(k.cx - p.x, k.cz - p.z) - .4); } }
      pip.rotation.y = yaw; acorn.yaw = yaw; if (!W.air) W.vel.multiplyScalar(.35); gesture('throw', .26, .4); acorn.wind = .18; return true; }
    if (it.k === 'glowcap_lantern') { it.cool = it.cd + LANTERN_T; it.cdAll = it.cool; lantern.t = LANTERN_T; light(); const m = model(it.k); m.userData.play?.('reveal'); W.group.add(m); FX.ring(p.x, W.py, p.z, { r0: 1, r1: LANTERN_R, life: .9, w: .5, color: 0x9ff0d8 }); FX.burst('star', p.x, W.py + 1.4, p.z, { n: 10, color: 0xbff4e4 }); SND('sign'); reveal(); return true; }
    if (it.k === 'star_compass') { it.cool = it.cd + COMPASS_T; compass.t = COMPASS_T; const m = model(it.k); m.userData.play?.('open'); W.group.add(m); compass.goal = seek(); SND('map_pin');
      if (compass.goal) { const g = compass.goal, up = g.y - W.py; A.say('The needle swings to ' + g.what + ', ' + Math.round(Math.hypot(g.x - p.x, g.z - p.z)) + ' paces off' + (up > 4 ? ', high up.' : up < -4 ? ', down below.' : '.')); } else A.say('The needle only spins. Nothing left to find here!'); return true; }
    return false;
  }
  function useEnd() { useHeld = false; if (!W) return; if (W.blocking) { W.blocking = false; W.pip.userData.blocking = false; if (W.pip.userData.act === 'block') W.pip.userData.act = null; item('thistle_shield').cool = item('thistle_shield').cd; model('thistle_shield').removeFromParent(); } if (W.gliding) endGlide(); }
  function raise() { const it = item('thistle_shield'); if (W.blocking || it.cool > 0 || W.air || !free()) return false; W.blocking = true; blockT = 0; W.atk = null; W.pip.userData.blocking = true; play('block'); const m = model('thistle_shield'); W.pip.userData.rig.add(m); m.position.set(.12, 1.15, .82); m.rotation.set(0, 0, 0); m.scale.setScalar(1.55); FX.burst('leaf', W.pip.position.x, W.py + 1.2, W.pip.position.z, { n: 3, color: 0xb98ae0 }); return true; }
  function gust() {
    const p = W.pip.position, w = A.want(); let yaw = w.on ? Math.atan2(w.x, w.z) : W.pip.rotation.y; const t = aim(yaw, 7); if (t) yaw = t.a; W.pip.rotation.y = yaw; W.vel.multiplyScalar(.3); gesture('throw', .3, .42); gustT = .55; const m = model('gale_feather'); m.userData.play?.('gust'); W.pip.userData.rig.add(m); m.scale.setScalar(2); const fx = Math.sin(yaw), fz = Math.cos(yaw);
    SND('swing'); FX.burst('wind', p.x + fx * .8, W.py + 1, p.z + fz * .8, { n: 26, dir: { x: fx, z: fz } }); for (let i = 1; i < 3; i++) FX.burst('leaf', p.x + fx * (1 + i), W.py + .8, p.z + fz * (1 + i), { n: 5, dir: { x: fx * 5, z: fz * 5 }, power: 1.5 }); FX.ring(p.x + fx, W.py, p.z + fz, { r1: 3.4, life: .35, color: 0xdff8ff });
    for (const f of W.foes) { if (!f.m.visible || f.poof !== undefined) continue; dv.subVectors(f.m.position, p); const y = dv.y; dv.y = 0; const L = dv.length(); if (L > 7.5 || Math.abs(y) > 3 || (L > 1 && (dv.x * fx + dv.z * fz) / L < .35) || f.st === 'tucked') continue;
      const D = f.D, k = (D.heavy ? 9 : 20) * (1 - L / 13); (f.v ||= new V3()).set(dv.x / (L || 1) * k, 0, dv.z / (L || 1) * k); f.vel = f.v; f.fought = Math.max(f.fought, 2); if (!f.armor && f.st !== 'guard') { f.commit = false; if (!D.own) { set(f, 'stagger'); f.T = -.45; } else f.stun = .8; } }
    for (const s of shots) if (s.on && !s.back && Math.hypot(s.x - p.x, s.z - p.z) < 6) batBack(s);
  }
  const nc = { cx: 0, cz: 0 };
  function nearCrack(yaw, R) { let b = 1e9; for (const k of W.cracks) { if (!k.m.parent || k.crumble !== undefined) continue; const x = k.cx ?? k.x + .5, z = k.cz ?? k.z + .5, dx = x - W.pip.position.x, dz = z - W.pip.position.z, d = Math.hypot(dx, dz); if (d < R && d < b && Math.abs(angDiff(Math.atan2(dx, dz), yaw)) < AIM) { b = d; nc.cx = x; nc.cz = z; } } return b < 1e9 ? nc : null; }
  function flyAcorn(dt, t) {
    if (acorn.wind > 0) { acorn.wind -= dt; if (acorn.wind > 0) return; const p = W.pip.position, m = model('ember_acorn'), s = Math.sin(acorn.yaw), c = Math.cos(acorn.yaw); let d = acorn.far, ty = W.py; if (acorn.to && acorn.to.m.visible) { const q = acorn.to.m.position; d = Math.max(1, Math.hypot(q.x - p.x, q.z - p.z)); acorn.yaw = Math.atan2(q.x - p.x, q.z - p.z); ty = q.y + .4; }
      const T = .34 + .042 * d; Object.assign(acorn, { on: true, T: 0, x: p.x + s * .5, y: W.py + 1.7, z: p.z + c * .5, vx: Math.sin(acorn.yaw) * d / T, vz: Math.cos(acorn.yaw) * d / T, vy: (ty + .2 - W.py - 1.7 + 11 * T * T) / T }); W.group.add(m); m.scale.setScalar(1.5); m.rotation.set(0, acorn.yaw, 0); m.userData.play?.('throw'); SND('swing'); return; }
    if (!acorn.on) return; acorn.T += dt; const m = model('ember_acorn'); acorn.x += acorn.vx * dt; acorn.z += acorn.vz * dt; acorn.y += acorn.vy * dt - 11 * dt * dt; acorn.vy -= 22 * dt; m.position.set(acorn.x, acorn.y, acorn.z); m.userData.anim?.(m, t, false, dt); if (Math.random() < dt * 30) FX.burst('ember', acorn.x, acorn.y, acorn.z, { n: 1, power: .12, size: .5 });
    const cx = Math.floor(acorn.x), cz = Math.floor(acorn.z), off = acorn.x < .2 || acorn.z < .2 || acorn.x > W.size[0] - .2 || acorn.z > W.size[1] - .2, crack = !off && W.walls[cz]?.[cx] === 'x'; let hit = off || crack || acorn.T > 3 || (acorn.y <= W.surfAt(acorn.x, acorn.z) + .15 && acorn.T > .05);
    for (const f of W.foes) if (!hit && f.m.visible && f.poof === undefined && Math.hypot(f.m.position.x - acorn.x, f.m.position.z - acorn.z) < f.D.rad * .9 && Math.abs(f.m.position.y + f.D.tall * .5 - acorn.y) < f.D.tall) hit = true;
    if (hit) burstAcorn();
  }
  const BLAST = 2.7;
  function burstAcorn() {
    acorn.on = false; model('ember_acorn').removeFromParent(); const { x, z } = acorn, y = Math.max(acorn.y, W.surfAt(clamp(x, .1, W.size[0] - .1), clamp(z, .1, W.size[1] - .1)) > acorn.y + 3 ? acorn.y : W.surfAt(clamp(x, .1, W.size[0] - .1), clamp(z, .1, W.size[1] - .1)));
    if (wetAt(x, z) && acorn.y < y + .3) FX.burst('splash', x, y, z, { n: 14 }); else FX.burst('ember', x, y + .4, z, { n: 22, power: 1.2, size: 1.15 }); FX.ring(x, y, z, { r0: .5, r1: BLAST + .4, life: .4, w: .5, color: 0xff9a3a }); const pd = Math.hypot(x - W.pip.position.x, z - W.pip.position.z); if (pd < 16) FX.shake(.22); SND('wall_break', { gain: .7 });
    for (const f of W.foes) { if (!f.m.visible || f.poof !== undefined) continue; dv.set(f.m.position.x - x, 0, f.m.position.z - z); if (dv.length() < BLAST + f.D.rad * .4 && Math.abs(f.m.position.y - y) < 2.6) { if (dv.lengthSq() < .02) dv.set(acorn.vx, 0, acorn.vz); hitFoe(f, 2, dv, 9, 'fire'); } }
    for (const k of W.cracks) if (k.m.parent && k.crumble === undefined && ((k.cells || [[k.x, k.z]]).some(([a, b]) => Math.hypot(a + .5 - x, b + .5 - z) < BLAST) || Math.hypot((k.cx ?? k.x + .5) - x, (k.cz ?? k.z + .5) - z) < BLAST)) A.crackHit(k, 3);
  }
  // hidden things within the lantern's reach show themselves, with a sparkle
  function reveal() { const p = W.pip.position; let n = 0;
    for (const it of W.items) if (it.hidden && !it.got && !it.m.visible && Math.hypot(p.x - it.m.position.x, p.z - it.m.position.z) < LANTERN_R && Math.abs(it.m.position.y - W.py) < 8) { it.m.visible = true; it.pop = 0; n++; FX.burst('star', it.m.position.x, it.m.position.y + .5, it.m.position.z); FX.ring(it.m.position.x, it.m.position.y - .3, it.m.position.z, { r1: 1.8, color: 0x9ff0d8 }); }
    for (const c of W.chests) if (c.hidden && !c.m.visible && Math.hypot(p.x - c.m.position.x, p.z - c.m.position.z) < LANTERN_R && Math.abs(c.m.position.y - W.py) < 8) { c.m.visible = true; n++; FX.burst('star', c.m.position.x, c.m.position.y + .8, c.m.position.z, { n: 14 }); FX.ring(c.m.position.x, c.m.position.y, c.m.position.z, { r1: 2.4, color: 0x9ff0d8 }); }
    if (n) { SND('find', { k: 'coins' }); A.say('The glow shows something hidden!'); } }
  // what the compass knows of: chests not opened, survey pins not planted, hidden things not found
  function seek() { const p = W.pip.position, j = jr(); let b = 1e9, g = null; const see = (x, y, z, what) => { const d = Math.hypot(x - p.x, z - p.z) + Math.abs(y - W.py) * .5; if (d < b) { b = d; g = { x, y, z, what }; } };
    for (const c of W.chests) if (!c.opened) see(c.m.position.x, c.m.position.y, c.m.position.z, c.hidden && !c.m.visible ? 'something hidden' : 'a chest');
    for (const it of W.items) if (it.hidden && !it.got && it.k !== 'coin') see(it.m.position.x, it.m.position.y, it.m.position.z, 'something hidden');
    if (typeof FINDS !== 'undefined' && j) for (const q of FINDS.pins || []) if (!j.has('pin.' + q.level + '.' + q.n)) { const zn = (W.zones || []).find(o => o.x === q.x && o.z === q.z); see(q.x, zn?.y ?? W.surfAt(q.x, q.z), q.z, 'a survey pin'); }
    return g; }
  function endGlide() { W.gliding = false; W.pip.userData.gliding = false; if (W.pip.userData.act === 'glide') W.pip.userData.act = null; model('gale_feather').removeFromParent(); }
  function tickItems(dt, t) {
    const pip = W.pip, u = pip.userData, p = pip.position; for (const it of ITEM) it.cool = Math.max(0, it.cool - dt);
    if (W.blocking) { const m = model('thistle_shield'), e = 1 - Math.exp(-blockT * 22); m.position.z = .45 + .4 * e; m.scale.setScalar(.9 + .65 * e); m.userData.anim?.(m, t, false, dt); }
    if (W.gliding) { const m = model('gale_feather'); m.position.set(0, 3.02 + Math.sin(t * 5) * .04, .12); m.rotation.set(1.25, 0, Math.sin(t * 2.2) * .12); m.scale.setScalar(2.1); m.userData.anim?.(m, t, false, dt); if (Math.random() < dt * 22) { const l = Math.hypot(W.vel.x, W.vel.z) || 1; FX.burst('wind', p.x + rnd(-1.1, 1.1) + W.vel.x * .12, W.py + rnd(.2, 3.2), p.z + rnd(-1.1, 1.1) + W.vel.z * .12, { n: 1, dir: { x: -W.vel.x / l, z: -W.vel.z / l }, power: .35 }); } }
    else if (gustT > 0) { gustT -= dt; const m = model('gale_feather'), k = 1 - gustT / .55; m.position.set(lerp(-.9, .9, sm(k * 1.6)), 1.5 + Math.sin(k * Math.PI) * .5, .95); m.rotation.set(.5, 0, lerp(.9, -1.1, sm(k * 1.6))); m.userData.anim?.(m, t, false, dt); if (gustT <= 0) m.removeFromParent(); }
    flyAcorn(dt, t);
    if (lantern.t > 0) { lantern.t -= dt; const m = model('glowcap_lantern'), ry = pip.rotation.y, on = sm((LANTERN_T - lantern.t) / .4) * sm(lantern.t / 1.2), x = p.x - Math.cos(ry) * .95 + Math.sin(ry) * .35, z = p.z + Math.sin(ry) * .95 + Math.cos(ry) * .35, k = Math.min(1, dt * 9);   // it hangs by his free side and follows a beat behind
      if (lantern.t > LANTERN_T - dt * 2) m.position.set(x, W.py + 2.2, z); m.position.x += (x - m.position.x) * k; m.position.z += (z - m.position.z) * k; m.position.y += (W.py + 2.25 + Math.sin(t * 2.4) * .06 - m.position.y) * k; m.rotation.y = ry; m.scale.setScalar(1.35 * Math.max(.01, on)); m.userData.anim?.(m, t, false, dt);
      if (lantern.light) { lantern.light.position.set(m.position.x, m.position.y + .1, m.position.z); lantern.light.intensity = 18 * on * (1 + .06 * Math.sin(t * 5.3)); } if ((lantern.tick = (lantern.tick || 0) - dt) <= 0) { lantern.tick = .3; reveal(); }
      if (Math.random() < dt * 5) { const a = rnd(0, TAU), r = rnd(1, 4); FX.burst('star', p.x + Math.cos(a) * r, W.py + rnd(.3, 1.6), p.z + Math.sin(a) * r, { n: 1, power: .2, size: .7, color: 0xbff4e4 }); }
      if (lantern.t <= 0) { m.removeFromParent(); if (lantern.light) lantern.light.intensity = 0; } }
    if (compass.t > 0) { compass.t -= dt; const m = model('star_compass'), e = sm((COMPASS_T - compass.t) / .3) * sm(compass.t / .3), g = compass.goal, cam = A.camera; m.position.set(p.x, W.py + 3.35 + Math.sin(t * 2.5) * .05, p.z); m.quaternion.copy(cam.quaternion); m.scale.setScalar(Math.max(.01, 1.5 * e)); m.userData.anim?.(m, t, false, dt);
      if (g) { const dx = g.x - p.x, dz = g.z - p.z, l = Math.hypot(dx, dz) || 1, ux = dx / l, uz = dz / l; tv.set(dx, 0, dz).applyQuaternion(tv2q.copy(cam.quaternion).invert()); if (m.userData.J?.needle) m.userData.J.needle.rotation.z = Math.atan2(-tv.x, -tv.z + tv.y * 1.2);
        for (let i = 0; i < 4; i++) { const k = (t * 1.1 + i / 4) % 1, r = 1.5 + k * 3.4, x = p.x + ux * r, z = p.z + uz * r, s = Math.sin(k * Math.PI) * e, y = Math.max(W.py, groundY(x, z, W.py)) + .5; if (r < l) { const a = Math.atan2(ux, uz); FX.blob('shard', x, y - .05, z, .3 * s, .05 * s, .62 * s, 0x2a1c14, 1, a); FX.blob('shard', x, y, z, .2 * s, .08 * s, .48 * s, 0xfff2c0, 1, a); } }
        if (l < 60) { const y = g.y + 1.6 + Math.sin(t * 3) * .15; FX.blob('shard', g.x, y + .6, g.z, .22 * e, .5 * e, .22 * e, 0xfff0a0, 1, t * 2); FX.mark(g.x, g.y, g.z, .9 + .25 * Math.sin(t * 4), .12, 0xffe08a, .7 * e); }
        if (l < 2 && Math.abs(g.y - W.py) < 3) compass.t = Math.min(compass.t, .3); }
      if (compass.t <= 0) m.removeFromParent(); }
  }
  const tv2q = new THREE.Quaternion();

  /* ====================== the little touches: dust, splashes, sparkles ====================== */
  const seen = { coins: 0, pins: 0, step: null, air: false, act: null, pop: null, vy: 0 };
  const GROUND = { grass: 0xc8cf98, sand: 0xecd8a2, stone: 0xcfc8ba, wood: 0xc9a878, wade: 0xc8f0f0 };
  const groundTone = (x = W.pip.position.x, z = W.pip.position.z) => GROUND[(W.groundAt && W.groundAt(x, z)) || 'grass'] || GROUND.grass;
  function touches(dt) {
    const p = W.pip.position, act = W.pip.userData.act, on = !W.air && !W.pop;
    if (W.lastMoving && on && act !== 'roll' && !(W.dashT > 0)) { const ph = Math.floor((W.gait || 0) * 11 / Math.PI); if (seen.step !== null && ph !== seen.step) { const k = W.groundAt ? W.groundAt(p.x, p.z) : 'grass'; if (k === 'wade') FX.burst('splash', p.x, W.py, p.z, { n: 3, power: .5, size: .7 }); else if (W.running) FX.burst('dust', p.x - Math.sin(W.pip.rotation.y) * .3, W.py, p.z - Math.cos(W.pip.rotation.y) * .3, { n: 2, power: .8, size: .8, color: groundTone() }); } seen.step = ph; } else seen.step = null;
    if (W.air) seen.vy = W.vy; if (seen.air && !W.air && !W.pop && !wetAt(p.x, p.z) && seen.vy < -5) { const k = clamp(-seen.vy / 14, .5, 1.6); FX.burst('dust', p.x, W.py, p.z, { n: 4 + Math.round(k * 4), power: 1.3 * k, size: k, color: groundTone() }); if (seen.vy < -17) FX.shake(.09); } seen.air = W.air;
    if (act === 'roll' && seen.act !== 'roll') FX.burst('dust', p.x, W.py, p.z, { n: 5, power: 1.3, color: groundTone() }); seen.act = act;
    if (W.dashT > 0) { if (Math.random() < dt * 60) FX.burst('dust', p.x, W.py + (W.air ? .9 : 0), p.z, { n: 1, power: .6, size: .85, color: W.air ? 0xf2fbff : groundTone() }); }
    if (W.pop && W.pop !== seen.pop && W.pop.why === 'water') { FX.burst('splash', p.x, W.py + .1, p.z, { n: 22, power: 1.15, size: 1.2 }); FX.ring(p.x, W.py, p.z, { r1: 2.4, life: .6, color: 0xe8ffff }); } seen.pop = W.pop;
    if (W.coins > seen.coins) FX.burst('coin', p.x, W.py + 1.1, p.z, { n: Math.min(12, 5 + (W.coins - seen.coins)) }); seen.coins = W.coins;
    for (const c of W.chests) if (c.opened && !c.fx) { c.fx = true; const q = c.m.position; FX.burst('star', q.x, q.y + .7, q.z, { n: 18, power: 1.5 }); FX.burst('coin', q.x, q.y + .7, q.z, { n: 10, power: 1.4 }); FX.ring(q.x, q.y, q.z, { r1: 2.4, life: .6, color: 0xffe27a }); }
    const j = jr(); if (j && W.journey) { const n = j.get('pins.' + W.journey); if (n > seen.pins) { FX.ring(p.x, W.py, p.z, { r0: .5, r1: 9, life: 1.3, w: .5, color: 0xffd87a }); FX.ring(p.x, W.py, p.z, { r0: .3, r1: 5, life: .9, w: .3, color: 0xffffff }); FX.burst('star', p.x, W.py + 1.4, p.z, { n: 22, power: 1.6 }); } seen.pins = n; }
    if (strong > 0) { const r = clamp(stars > 0 ? strong / 3.5 : strong / 3, 0, 1); if (Math.random() < dt * 22 * r) { tipHilt(); FX.burst('star', lerp(hiltV.x, tipV.x, Math.random()), lerp(hiltV.y, tipV.y, Math.random()), lerp(hiltV.z, tipV.z, Math.random()), { n: 1, power: .12, size: .6 }); } }
  }

  /* ====================== where play.js calls in ====================== */
  /* start of the step, before Pip moves: presses, the swing's clock, the dive, the glide and the shield */
  function before(dt) {
    clk += dt; dodgeT += dt; blockT += dt; perfectCd -= dt; strong = Math.max(0, strong - dt); const u = W.pip.userData;
    if (W.atk) { const a = W.atk; if (u.act && u.act !== a.act) { W.atk = null; if (u.act === 'hurt') W.hitAt = undefined; } else { a.t += dt; if (u.act && a.rate !== 1) u.actT += dt * (a.rate - 1); if (a.t >= a.dur) { if (a.cut) chain = COMBO_GAP; W.atk = null; u.act = null; } } }
    if (chain > 0) chain -= dt; if (buf > 0) { tryAttack(); buf -= dt; }
    if (W.airAtk) { const a = W.airAtk; a.t += dt; if (W.pop || (u.act === 'hurt')) W.airAtk = null; else if (a.land > 0) { a.land -= dt; W.vel.multiplyScalar(Math.max(0, 1 - dt * 12)); if (a.land <= 0) { W.airAtk = null; if (!moves.airatk || u.act === 'airatk') u.act = null; } }
      else if (!W.air) landDive(); else { if (a.t > .13) { a.down = true; W.vy = Math.min(W.vy, -27); } if (!moves.airatk && u.act === 'attack') u.actT = Math.min(u.actT, .3); if (moves.airatk && u.act === 'airatk') u.actT = Math.min(u.actT, .34); if (a.t > 2.5) W.airAtk = null; } }
    // the feather: hold Use in the air. (A level may ask for it by itself after the double jump: W.autoGlide)
    const e = equipped(), can = W.air && !W.pop && !W.airAtk && !(W.dashT > 0) && W.vy < 0 && owned('gale_feather') && W.respawn === undefined, want = can && ((useHeld && e && e.k === 'gale_feather') || (W.autoGlide && W.airJumps === 0));
    if (want) { if (!W.gliding && W.vy < -GLIDE * .5) { W.gliding = true; u.gliding = true; W.flip = undefined; if (moves.glide) MODELS.pipPlay(W.pip, 'glide'); u.rig.add(model('gale_feather')); FX.ring(W.pip.position.x, W.py + .2, W.pip.position.z, { r1: 1.6, life: .35, color: 0xeafcff }); } if (W.gliding) { W.vy = Math.max(W.vy, -GLIDE); W.glideY = W.py; if (W.atk) W.atk = null; } } else if (W.gliding) endGlide(); if (!W.air) W.glideY = undefined;
    if (useHeld && !W.blocking && e && e.k === 'thistle_shield' && !W.air) raise();   // still held after a jump, a roll or a swing: up it goes again
    if (W.blocking && (W.air || (u.act && u.act !== 'block') || W.dashT > 0)) { const h = useHeld; useEnd(); useHeld = h; item('thistle_shield').cool = .1; }
  }
  /* right after Pip's own animation: what the sword, the shield, the feather and a faint add to it */
  function tipHilt() { const s = W.pip.userData.J.sword; s.updateWorldMatrix(true, false); const T = s.userData.tip, H = s.userData.hilt; if (T && H) { T.updateWorldMatrix(true, false); H.updateWorldMatrix(true, false); T.getWorldPosition(tipV); H.getWorldPosition(hiltV); } else { tipV.set(0, .92, 0).applyMatrix4(s.matrixWorld); hiltV.set(0, .12, 0).applyMatrix4(s.matrixWorld); } }
  function dress(dt, t) {
    const u = W.pip.userData, J = u.J, rig = u.rig, a = W.atk;
    if (a && a.cut && !moves.attack2) { // the old swing three ways: across, back again, and a full turn
      const k = clamp(a.t / a.hit, 0, 1), o = sm((a.t - a.hit * .55) / (a.dur - a.hit * .7)), fade = 1 - sm((a.t - a.out) / (a.dur - a.out)); if (a.n === 1) { J.body.rotation.y += lerp(.9, -.9, o) * fade; rig.rotation.y = lerp(.55, -.75, o) * fade; } else if (a.n === 2) rig.rotation.y = -sm(a.t / (a.dur * .82)) * TAU; else rig.rotation.y = lerp(-.45, .55, o) * fade * k; } else if (rig.rotation.y) rig.rotation.y = 0;
    if (W.airAtk && !moves.airatk) { const k = sm(W.airAtk.t / .13); rig.rotation.x = W.airAtk.land > 0 ? .5 * W.airAtk.land / .24 : lerp(-.4, .75, k); J.armL.rotation.set(-1.1, 0, -.1); J.handL.rotation.set(2.6, 0, 0); }
    if (W.gliding && !moves.glide) { J.armL.rotation.set(-3, 0, -.25); J.armR.rotation.set(-3, 0, .25); J.elbowL.rotation.set(-.2, 0, 0); J.elbowR.rotation.set(-.2, 0, 0); J.legL.rotation.set(.35 + Math.sin(t * 3) * .12, 0, 0); J.legR.rotation.set(.35 - Math.sin(t * 3) * .12, 0, 0); J.kneeL.rotation.x = J.kneeR.rotation.x = .5; rig.rotation.x = .16; }
    if (W.blocking && !moves.block) { J.armR.rotation.set(-1.25, 0, -.45); J.elbowR.rotation.set(-.6, 0, 0); J.armL.rotation.set(.35, 0, .3); J.body.rotation.x += .1; }
    if (W.blocking) { // he keeps his front, and the shield, to the nearest foe; with none about, the way he walks
      const f = W.engaged; if (f && f.m.visible) blockYaw = Math.atan2(f.m.position.x - W.pip.position.x, f.m.position.z - W.pip.position.z); else blockYaw = W.pip.rotation.y; W.pip.rotation.y += angDiff(blockYaw, W.pip.rotation.y) * (f ? 1 - Math.exp(-dt * 40) : 0); }
    if (W.respawn !== undefined || (W.pop && W.pop.why === 'faint' && !W.pop.moved)) { const k = W.pop ? 1 : sm((1.5 - W.respawn - .15) / .6); rig.rotation.x = -1.42 * k; rig.position.y = .34 * k; J.armL.rotation.z = -1.1 * k; J.armR.rotation.z = 1.1 * k; u.forceFace = k > .7 ? 'blink' : null; } else if (u.forceFace) u.forceFace = null;
    // hurt: safe for a moment, and he blinks so it shows
    const blink = W.ouch > 0 && W.ouch < .85 && W.respawn === undefined && !W.pop; rig.visible = !(blink && Math.floor(W.ouch * 15) % 2);
    // the trail follows the blade's own two ends, from just before a cut lands to just after
    const cutting = (a && a.cut && a.t > a.hit * .45 && a.t < a.hit + .13) || (W.dashAtk && W.dashT > 0) || (W.airAtk && W.airAtk.down && W.airAtk.land <= 0);
    if (cutting && a && a.cut && !moves.attack2) { // the old swing hardly sweeps the blade, so its trail is drawn as the arc the cut really covers
      const k = sm((a.t - a.hit * .45) / (a.hit * .55 + .1)), n = a.n, ry = W.pip.rotation.y, ang = n === 2 ? 1.9 - k * 7.6 : n === 1 ? -1.75 + k * 3.3 : 1.55 - k * 3.3, c = Math.sin(ry + ang), e = Math.cos(ry + ang), h = W.py + 1.05 + (n === 2 ? .1 : (n ? -1 : 1) * (.5 - k) * .9), p = W.pip.position, r = n === 2 ? 2.35 : 2.15;
      tipV.set(p.x + c * r, h + .12, p.z + e * r); hiltV.set(p.x + c * .95, h - .1, p.z + e * .95); FX.slash(tipV, hiltV, strong > 0 ? 0xfff0b0 : blade().tint);
    } else if (cutting) { tipHilt(); tv.subVectors(tipV, hiltV); hiltV.addScaledVector(tv, .3); tipV.addScaledVector(tv, .3); const flat = 1 - Math.min(1, Math.abs(tv.y) / (tv.length() || 1) * 1.4); hiltV.y += .46 * flat; tipV.y -= .06 * flat;   // a level cut seen from a low camera would be a thin line, so its band leans a little
      FX.slash(tipV, hiltV, strong > 0 ? 0xfff0b0 : blade().tint); }
  }
  let blockYaw = 0;
  /* after the foes: everything in flight */
  function after(dt, t) { flyShots(C.calm ? 0 : dt); flyDrops(dt, t); tickItems(dt, t); touches(dt); let n = 0; for (const it of ITEM) if (owned(it.k)) n++; if (n !== warmN) warm(); }
  const dodged = kind => { dodgeT = 0; dodgeKind = kind; W.atk = null; W.airAtk = null; };
  function dashPose() { if (moves.dashatk) MODELS.pipPlay(W.pip, 'dashatk'); else { MODELS.pipPlay(W.pip, 'attack'); W.pip.userData.actT = .14; } FX.cut(); W.atk = { n: 8, t: 0, act: W.pip.userData.act, hit: 9, out: .28, dur: .45, push: 0, rate: 1, cut: false }; }

  return { start, models, before, dress, foes, after, stomp, strike, dashStrike, dashPose, dodged, attack, swingDone, hurt, faint, blow, use, useEnd, items, equip, cycle, blade, blades: () => BLADES, setBlade, addBlade, owned, seek: () => W ? seek() : null, fuse, KIND, SOFT, hitFoe,
    get attackers() { return attackers; }, get strong() { return strong; }, get shots() { return shots; }, get drops() { return drops; } };
})();
