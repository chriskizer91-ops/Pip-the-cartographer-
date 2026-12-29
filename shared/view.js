/* ======================= shared/view.js =======================
   Where the follow camera may stand, so it never ends up inside a cliff, a house or a giant trunk, never stares at a wall
   when there is an open side, and never jumps about.

   The world it feels its way through is the drawn one: the land's own slopes (W.landAt), and a coarse block picture of
   everything built on it (1 m blocks, made once behind the loading sheet from the models themselves; leaves, posts, ropes
   and other thin things are left out: those fade away in dots instead, see ROOM.CUT). So a bridge stops the camera
   from above and not from below, and a level needs no list of walls.

     VIEW.build(W, moving)              once a level is loaded. moving: a Set of meshes that move (they are left out)
     VIEW.free(W, x, y, z, yaw, pitch, R)   how far the way from a point back toward the camera is open, up to R metres
     VIEW.sees(W, x, y, z, x1, y1, z1)      whether the second point can be seen from the first
     VIEW.ahead(W, x, y, z, yaw, R)     how far the view in front of the camera is open past a point
     VIEW.follow(W, cam, o)             every frame (shared/play.js): fills in o.yaw, o.pitch, o.dist, the place to stand
   What follow does, gently, and only as much as it must:
     1. something big behind Pip: the camera climbs and looks down over it, and only then comes closer
     2. with the camera on Follow and no finger turning it: if the way ahead is a wall and another side is open, it drifts round
     3. with a rock face right at his back, on either setting: it slides round to the nearest open side
     4. in a fight it turns just enough to keep the foe in the picture */
const VIEW = (() => {
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v, LEAVES = 11, NEAR = .5;
  let G = null;                                            // the block picture: { W, w, d, h, y0, bits }
  const has = (x, y, z) => { const g = G, i = Math.floor(x), j = Math.floor(y - g.y0), k = Math.floor(z); if (i < 0 || k < 0 || j < 0 || i >= g.w || k >= g.d || j >= g.h) return false; const n = (k * g.w + i) * g.h + j; return (g.bits[n >> 3] >> (n & 7) & 1) === 1; };
  function build(W, moving = new Set()) {
    G = null; W.view = null; if (!W.landAt) return;       // (rooms from the map table are small and flat: the ground alone will do)
    const w = W.size[0], d = W.size[1], out = new Set([W.pip, W.shadow, ...W.foes.map(f => f.m), ...(W.npcs || []).map(n => n.m), ...W.items.map(i => i.m), ...W.chests.map(c => c.m), ...W.cracks.map(k => k.m)]), land = W.grounds[0] && W.grounds[0].material, list = [];
    const scan = o => { if (out.has(o) || !o.visible || moving.has(o) || o.userData.noView) return;
      if (o.isMesh && !o.isSkinnedMesh && o.material !== land && !o.material.transparent && !o.material.isShaderMaterial && !o.material.isMeshBasicMaterial && !/^(grass|water|hills|fall|sky)$/.test(o.name) && o.geometry.attributes.position) list.push(o);
      for (const c of o.children) scan(c); };
    W.group.updateMatrixWorld(true); scan(W.group);
    let y0 = 1e9; for (let z = 0; z < d; z += 2) for (let x = 0; x < w; x += 2) y0 = Math.min(y0, W.landAt(x + .5, z + .5)); y0 = Math.floor(y0) - 1; const h = 104;
    const g = { W, w, d, h, y0, bits: new Uint8Array(Math.ceil(w * d * h / 8)) }, v = new Float64Array(9), m = new THREE.Matrix4();
    const put = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y - y0), k = Math.floor(z); if (i < 0 || k < 0 || j < 0 || i >= w || k >= d || j >= h) return; const n = (k * w + i) * h + j; g.bits[n >> 3] |= 1 << (n & 7); };
    for (const o of list) {
      const a = o.geometry.attributes, p = a.position, ix = o.geometry.index, sway = a.sway; let plant = false; if (sway) for (let i = 0; i < sway.count && !plant; i += 3) plant = sway.getX(i) > .04; if (plant) continue;   // (a palm or a tree melts, trunk and all; only what is built, and giant trunks, turn the camera)
      const ti = a.tinfo, n = ix ? ix.count : p.count, times = o.isInstancedMesh ? o.count : 1;
      for (let q = 0; q < times; q++) {
        if (o.isInstancedMesh) { o.getMatrixAt(q, m); m.premultiply(o.matrixWorld); } else m.copy(o.matrixWorld); const e = m.elements;
        for (let t = 0; t + 2 < n; t += 3) {
          const i0 = ix ? ix.getX(t) : t; if (ti && ti.getX(i0) === LEAVES) continue; 
          for (let c = 0; c < 3; c++) { const i = ix ? ix.getX(t + c) : t + c, x = p.getX(i), y = p.getY(i), z = p.getZ(i); v[c * 3] = e[0] * x + e[4] * y + e[8] * z + e[12]; v[c * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; v[c * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; }
          const L = Math.max(Math.abs(v[0] - v[3]) + Math.abs(v[1] - v[4]) + Math.abs(v[2] - v[5]), Math.abs(v[0] - v[6]) + Math.abs(v[1] - v[7]) + Math.abs(v[2] - v[8]), Math.abs(v[3] - v[6]) + Math.abs(v[4] - v[7]) + Math.abs(v[5] - v[8])), k = Math.min(48, Math.ceil(L / .8));
          if (k <= 1) { put((v[0] + v[3] + v[6]) / 3, (v[1] + v[4] + v[7]) / 3, (v[2] + v[5] + v[8]) / 3); continue; }
          for (let i = 0; i <= k; i++) for (let j = 0; i + j <= k; j++) { const s = i / k, r = j / k, u = 1 - s - r; put(v[0] * u + v[3] * s + v[6] * r, v[1] * u + v[4] * s + v[7] * r, v[2] * u + v[5] * s + v[8] * r); } } } }
    G = g; W.view = g;
  }
  // everything that stands in the level can melt away between the camera and Pip (ROOM.seeThrough), but never the living, nor a find
  function dress(W) {
    const alive = [W.pip, ...W.foes.map(f => f.m), ...(W.npcs || []).map(n => n.m), ...W.items.map(i => i.m), ...W.chests.map(c => c.m)], keep = new Set(), skip = new Set(alive); for (const m of alive) m.traverse(o => { if (o.material) keep.add(o.material); });
    const go = o => { if (skip.has(o)) return; if (o.isMesh && !Array.isArray(o.material) && !keep.has(o.material) && !o.material.transparent && !/^(grass|water|hills|fall)$/.test(o.name) && !W.grounds.includes(o)) ROOM.seeThrough(o.material); for (const c of o.children) go(c); }; go(W.group);
  }
  // the ground as drawn, a bridge not counted; past the level's edge, the hills there
  const ground = (W, x, z) => { if (W.landAt) return W.landAt(x, z); const h = W.surfAt(clamp(x, 0, W.size[0] - .01), clamp(z, 0, W.size[1] - .01)); return h < 90 ? h : -1e3; };
  // is there something big at this point? (sx, sz) is a step sideways, (fx, fz) a step onward. A post or a beam is not big.
  function big(x, y, z, sx, sz, fx, fz) {
    if (!has(x, y, z)) return false; const l = has(x + sx, y, z + sz), r = has(x - sx, y, z - sz);
    if (!(l && r) && !(l && has(x + sx * 2, y, z + sz * 2)) && !(r && has(x - sx * 2, y, z - sz * 2))) return false;
    return has(x, y + .95, z) || has(x, y - .95, z) || (has(x + fx, y, z + fz) && has(x - fx, y, z - fz));
  }
  function shut(W, x, y, z, sx, sz, fx, fz, gap) { return ground(W, x, z) + gap > y || (G && G.W === W && big(x, y, z, sx, sz, fx, fz)); }
  function march(W, x, y, z, dx, dy, dz, R, gap, from) {
    const l = Math.hypot(dx, dz) || 1, sx = dz / l * 1.2, sz = -dx / l * 1.2, fx = dx / l * .9, fz = dz / l * .9; let ok = from;
    for (let f = from; f < R + .5; f += .5) { const q = Math.min(f, R); if (shut(W, x + dx * q, y + dy * q, z + dz * q, sx, sz, fx, fz, gap * Math.min(1, q / 3))) { let a = ok, b = q; for (let i = 0; i < 4; i++) { const c = (a + b) / 2; if (shut(W, x + dx * c, y + dy * c, z + dz * c, sx, sz, fx, fz, gap * Math.min(1, c / 3))) b = c; else a = c; } return Math.max(from, a - (q > ok ? .25 : 0)); } ok = q; }
    return R; }
  const free = (W, x, y, z, yaw, pitch, R) => { const c = Math.cos(pitch); return march(W, x, y, z, Math.sin(yaw) * c, Math.sin(pitch), Math.cos(yaw) * c, R, NEAR, .8); };
  const ahead = (W, x, y, z, yaw, R) => march(W, x, y, z, -Math.sin(yaw), .1, -Math.cos(yaw), R, 0, .8);

  // can one point be seen from another? (for the talking camera: thin things count too, leaves do not)
  function sees(W, x, y, z, x1, y1, z1) { const dx = x1 - x, dy = y1 - y, dz = z1 - z, n = Math.ceil(Math.hypot(dx, dy, dz) / .4); for (let i = 0; i < n - 2; i++) { const k = i / n, a = x + dx * k, b = y + dy * k, c = z + dz * k; if (ground(W, a, c) > b || (G && G.W === W && has(a, b, c))) return false; } return true; }

  const LIFTS = [0, .14, .28, .44, .62, .84], TURNS = [0, .5, -.5, 1, -1, 1.5, -1.5, 2.1, -2.1];
  /* o: { x, y, z (the point looked at), yaw, pitch, R, dt, follow (no finger is turning it, and the camera is on Follow), foe, half } */
  function follow(W, cam, o) {
    const S = W.eye ||= { lift: 0, want: 0, dist: 0, t: 0, open: new Float32Array(TURNS.length), k: 0, v: 0, lv: 0, dv: 0, b: 0, snap: true }, dt = o.dt;
    // 1. climb over what stands behind him. Looked at anew a few times a second; it holds on to what it chose
    const pick = () => { let best = 0, bs = -9; for (const l of LIFTS) { const p = Math.min(1.35, o.pitch + l), f = free(W, o.x, o.y, o.z, o.yaw, p, o.R), s = Math.min(1, f / (o.R * .92)) - l * .6 + (Math.abs(l - S.want) < .01 ? .07 : 0); if (s > bs) { bs = s; best = l; if (f < 3) best = Math.min(l, .28); } if (l === 0 && f >= o.R * .97 && S.want < .01) break; } return best; };
    if (S.snap || (S.t -= dt) <= 0) { S.t = .12; S.want = pick(); }
    { const w = clamp((S.want - S.lift) * (S.want > S.lift ? 5 : 2), -.8, 1.7); S.lv = S.snap ? 0 : S.lv + clamp(w - S.lv, -6 * dt, 6 * dt); S.lift = S.snap ? S.want : Math.max(0, S.lift + S.lv * dt); }
    // 2 and 3. which way it would rather look
    let turn = 0;
    if (o.follow) {
      const n = S.k = (S.k + 1) % TURNS.length, look = i => { const y = o.yaw + TURNS[i]; return Math.min(16, ahead(W, o.x, o.y + .6, o.z, y, 16)) + .7 * Math.min(8, free(W, o.x, o.y, o.z, y, o.pitch + .1, 8)); };
      if (S.snap) for (let i = 0; i < TURNS.length; i++) S.open[i] = look(i); else S.open[n] = look(n);
      let b = 0; for (let i = 1; i < TURNS.length; i++) if (S.open[i] - Math.abs(TURNS[i]) * 2.2 > S.open[b] - Math.abs(TURNS[b]) * 2.2 + (i === S.b ? 0 : 1)) b = i; S.b = b;
      if (o.foe) { const fx = o.foe.x - o.x, fz = o.foe.z - o.z, side = fx * Math.cos(o.yaw) - fz * Math.sin(o.yaw), over = Math.abs(side) - o.half * .62; if (over > 0) turn = -Math.sign(side) * Math.min(1.5, over * .7); }
      else if (S.open[0] < 11 && S.open[b] > S.open[0] + 6) turn = Math.sign(TURNS[b]) * Math.min(S.dist < 7 ? 1.1 : o.moving ? .5 : .75, Math.abs(TURNS[b]));
    }
    // backed right into a rock face: there is nowhere behind him to stand, so it slides round to the nearest open side, whatever the
    // Camera setting says (but never against a finger that is on it)
    if (S.at < 3.5 && !o.held) { if ((S.ot = (S.ot || 0) - dt) <= 0) { S.ot = .15; S.out = 0; for (let i = 1; i < 6 && !S.out; i++) for (const q of S.v < 0 ? [-1, 1] : [1, -1]) if (free(W, o.x, o.y, o.z, o.yaw + q * i * .42, o.pitch, 6.6) > 5.8) { S.out = q; break; } } if (S.out) turn = S.out * 1.7; } else S.ot = 0;
    S.v += (turn - S.v) * (1 - Math.exp(-dt * 2.6)); if (Math.abs(S.v) < .002) S.v = 0; cam.yaw += S.v * dt;
    // the distance: in quickly, out slowly, and never through anything
    const yaw = cam.yaw, pitch = Math.min(1.35, o.pitch + S.lift), at = free(W, o.x, o.y, o.z, yaw, pitch, o.R), least = Math.min(o.R, 6.4), f = Math.max(least, at); S.at = at;   // (never right on top of him: with a cliff at his back the camera stands in it and sees out, since a rock face is only drawn from outside)
    if (S.snap) { S.dist = f; S.dv = 0; }
    else { // it gathers speed and eases off, like something with weight: up to 24 m/s in, 8 out; faster only if it stands inside something it could get out of
      const c = Math.cos(pitch), x = o.x + Math.sin(yaw) * c * S.dist, y = o.y + Math.sin(pitch) * S.dist, z = o.z + Math.cos(yaw) * c * S.dist, inside = S.dist > f + .05 && (ground(W, x, z) + .3 > y || (G && G.W === W && has(x, y, z)));
      const want = clamp((f - S.dist) * (f < S.dist ? (inside ? 12 : 7) : 2.4), inside ? -34 : -22, 8); S.dv += clamp(want - S.dv, -150 * dt, (S.dv < 0 ? 150 : 60) * dt); const go = S.dv * dt; if ((f - S.dist) * go > 0 && Math.abs(go) > Math.abs(f - S.dist)) { S.dist = f; S.dv = 0; } else S.dist += go; }   // (it brakes as hard as it came, or its own weight would carry it on into Pip's head)
    S.snap = false; o.yaw = yaw; o.pitch = pitch; o.dist = S.dist; return o;
  }
  const snap = W => { if (W.eye) W.eye.snap = true; };
  return { build, dress, sees, free, ahead, follow, snap, has: (x, y, z) => !!G && has(x, y, z), get grid() { return G; } };
})();
