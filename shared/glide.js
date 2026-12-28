/* ======================= shared/glide.js =======================
   Places only the sky dash reaches (Christopher, Dec 28 2026: the old dash glitch is kept "as a mechanic to get to special
   spots", and Pip may stay on ledges he can fly off again).

   Sky stones: tall rocks with a grassy top, too high for any jump, 16 m or more from the ledge he takes off from. A chest
   stands on each, and coins hang in the air on the way there. SPOTS below lists them for every level:
     at [x, z] the middle, h the height of the top, from [x, z] where to take off, holds what the chest gives
     (foot: false = no boulders round it, for a low one; stone: false = the place is already in the level: only the chest and the coins are put there)
   GLIDE.stones(L, id, kind)   in a level, just before its trap check: raises the rocks in the plan
   GLIDE.fill(W)               as a level loads (shared/play.js): chests, coins, and the rule for ledges:
                               W.trapAt now says "no way back" only for places too deep to double-jump and fly out of
   GLIDE.tick(dt, W)           every frame: the coins, and one hint the first time he stands under a sky stone
   What is taken is remembered under its own names (glide.<level>.<n>), so the levels' own lists stay as they are. */
const GLIDE = (() => {
  const UP = 5;                                             // how high he can start flying: a double jump, less a little
  const SPOTS = {
    'conch-cove':   [{ at: [33, 107], h: 12, from: [22, 96], holds: 'coins25' }],
    'windmill-rise': [{ at: [47, 129], h: 16, from: [66, 130], holds: 'coins25' }, { at: [60, 34], h: 20.5, from: [46, 42], holds: 'coins25' }, { at: [60, 4], stone: false, from: [76, 27], holds: 'coins25' }],
    'conch-cove-1': [{ at: [152, 140], h: 31, from: [168, 124], holds: 'coins25' }, { at: [32, 208], h: 21, from: [32, 234], holds: 'coins25' }],
    'mirrormere':   [{ at: [188, 66], h: 12, foot: false, from: [199, 52], holds: 'coins25' }, { at: [212, 38], h: 18.5, from: [199, 28], holds: 'coins25' }],
    'amberfall':    [{ at: [208, 304], h: 14.5, from: [194, 290], holds: 'coins25' }, { at: [240, 304], h: 14.5, from: [226, 290], holds: 'heart_container' }],
    'lantern-deep': [{ at: [158, 144], h: 14.5, from: [174, 144], holds: 'coins25' }, { at: [48, 216], h: 15.5, from: [64, 216], holds: 'coins25' }]
  };
  function stones(L, id, kind = LAND.KIND.rock) {
    for (const s of SPOTS[id] || []) { if (s.stone === false) continue; const [cx, cz] = s.at;
      for (let z = cz - 6; z <= cz + 6; z++) for (let x = cx - 6; x <= cx + 6; x++) { if (x < 0 || z < 0 || x >= L.W || z >= L.D) continue; const i = z * L.W + x, d = Math.hypot(x + .5 - cx, z + .5 - cz) + (LAND.h1(x * 1.3, z * 2.1) - .5) * .9;
        const y = d < 3.2 ? s.h : d < 4.3 && s.foot !== false ? L.G[i] + (LAND.h1(x, z) > .5 ? 1 : .5) : null; if (y === null) continue;   // a low foot of boulders round it, no help for a jump
        L.G[i] = L.WALK[i] = y; L.KD[i] = kind; L.WET[i] = 0; } }
  }

  /* the squares he can get out of by flying: the lowest ridge he must cross to reach ground with a way back, against how
     high he can start from there (worked out once, only if the level has such squares at all) */
  function openLedges(W) {
    const was = W.trapAt; if (!was) return; const [w, d] = W.size, n = w * d, H = new Float32Array(n), T = new Float32Array(n).fill(1e9), trap = []; let any = false;
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) if (was(x + .5, z + .5)) { trap.push(z * w + x); any = true; } if (!any) return;
    const bad = new Uint8Array(n); for (const i of trap) bad[i] = 1;
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) H[z * w + x] = W.surfAt(x, z);
    // outward from every good square, always over the lowest ridge first (heights in half metres, one list each)
    const B = Array.from({ length: 240 }, () => []), q = h => Math.min(239, Math.max(0, Math.ceil(h * 2)));
    for (let i = 0; i < n; i++) if (!bad[i] && H[i] < 98) { const x = i % w, z = (i - x) / w; if (W.isWater(x, z)) continue; T[i] = H[i]; B[q(H[i])].push(i); }
    for (let b = 0; b < 240; b++) for (let k = 0; k < B[b].length; k++) { const i = B[b][k]; if (q(T[i]) !== b) continue; const x = i % w, z = (i - x) / w;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + dx, Z = z + dz; if (X < 0 || Z < 0 || X >= w || Z >= d) continue; const j = Z * w + X; if (H[j] >= 98) continue; const t = Math.max(T[i], H[j]); if (t < T[j]) { T[j] = t; B[q(t)].push(j); } } }
    const shut = new Uint8Array(n); for (const i of trap) if (T[i] > H[i] + UP) shut[i] = 1;
    W.trapAt = (x, z) => { x = Math.floor(x); z = Math.floor(z); return x >= 0 && z >= 0 && x < w && z < d && shut[z * w + x] === 1; };
  }

  const has = f => typeof J !== 'undefined' && J.has(f), set = f => { if (typeof J !== 'undefined') J.set(f); };
  let cur = null;
  function fill(W) {
    cur = null; if (typeof MODELS === 'undefined') return; openLedges(W); const list = SPOTS[W.id]; if (!list) return;
    const coins = [];
    list.forEach((s, n) => { const [x, z] = s.at, y = W.surfAt(x, z), flag = 'glide.' + W.id + '.' + n, got = has(flag), [fx, fz] = s.from, m = MODELS.makeTreasureChest();
      m.position.set(x, W.surfAt(x + .01, z + .01), z); m.rotation.y = Math.atan2(fx - x, fz - z); W.group.add(m); LOOK.dress(m); if (got) m.userData.play?.('open');
      W.chests.push({ m, holds: s.holds, hidden: false, opened: got, open: got ? 1 : 0, flag });
      if (got) return;
      // the coins on the way: level, at the height he flies from a double jump
      const d = Math.hypot(x - fx, z - fz), high = Math.max(y + 1.1, W.surfAt(fx, fz) + 3.9), k = Math.max(3, Math.min(6, Math.floor((d - 6) / 3.4)));
      for (let j = 0; j < k; j++) { const t = (3.6 + j * (d - 7.5) / Math.max(1, k - 1)) / d, o = new THREE.Object3D(); o.position.set(fx + (x - fx) * t, high, fz + (z - fz) * t); o.rotation.y = j * .7; o.userData.y0 = high; coins.push({ k: 'coin', m: o, hidden: false, got: false, sky: true }); } });
    if (coins.length) { const src = PIECES.MAKE.coin().children[0], inst = new THREE.InstancedMesh(src.geometry, src.material, coins.length); inst.frustumCulled = false; W.group.add(inst); LOOK.dress(inst); W.items.push(...coins); cur = { W, inst, coins }; }
    else cur = { W, coins };
  }
  const zero = new THREE.Matrix4().makeScale(0, 0, 0); let near = 0;
  function tick(dt, W) {
    if (!cur || cur.W !== W) return; const p = W.pip.position;
    if (cur.inst) { cur.coins.forEach((c, i) => { if (c.got && !c.__far) cur.inst.setMatrixAt(i, zero); else { c.m.updateMatrix(); cur.inst.setMatrixAt(i, c.m.matrix); } }); cur.inst.instanceMatrix.needsUpdate = true; }
    // three dashes on in one flight: he has it
    if ((W.skyN || 0) >= 3 && !has('did.skydash')) set('did.skydash');
    if (has('did.skydash') || has('told.skydash') || W.air || W.fighting || (typeof HUD !== 'undefined' && HUD.busy())) { near = 0; return; }
    const s = SPOTS[W.id].find((s, n) => s.stone !== false && !has('glide.' + W.id + '.' + n) && Math.hypot(p.x - s.at[0], p.z - s.at[1]) < 10 && W.py < s.h - 5); near = s ? near + dt : 0;
    if (near > 1) { set('told.skydash'); const say = 'Too high to jump! Leap from a ledge and keep tapping Dash to fly.'; if (typeof HUD !== 'undefined') HUD.say(say); }
  }
  if (typeof window !== 'undefined') window.GLIDE_TEST = { SPOTS };
  return { stones, fill, tick, SPOTS };
})();
