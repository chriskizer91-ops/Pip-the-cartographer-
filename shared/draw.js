/* ======================= shared/draw.js =======================
   Draw it on the map, and it becomes real. Here and there a piece of the land is bare paper: nobody ever drew it. At the map
   board beside it the player draws with a finger, and THE SHAPE DECIDES what appears. There are no tools to pick:
     a line over water, or over a deep gap, from land to land    a plank bridge, along the player's own line
     a line from low ground up over a cliff's edge               a ladder on that face, built rung by rung (shared/climb.js)
     a closed loop on open ground                                a bounce mushroom, a little bigger for a bigger loop
   A rough thumb is good enough. When it is not clear what was meant, the line stays in red and a few words say what is missing.
   Closing the map, the ink soaks into the paper, the thing is built, and the first time the paper turns into the real place.

     DRAW.patch(L, id, s)   in a level's plan, after LAND.walk and before the trap check:
        n       a short name: what is kept in the journey is draw.<id>.<n> (a patch without one, Windmill Rise's lake, is draw.<id>)
        box     [x0, z0, x1, z1] what the sheet shows, in metres         on(cx, cz)  which squares are bare paper: water, ground, and
                                                                          the faces that rise from that ground (paper pinned over the rock)
        land    [{ box, h, k, round, rim }] ground raised or cut for it first (a crag to climb); h: its height, k: what it is made of, rim: canyon wall
        board   [x, z, degrees]      ink  metres in the bottle           chests  [[x, z, holds]] each with a flag of its own
        max     ground higher than this is only a wall on the sheet      throw   how high its mushrooms throw him (10 m)
        wash    the colour of its ground on the sheet, if it is not green   view  [up, back] where the show is seen from
        gap     true: a line from one height over a drop to another is a bridge (only where both sides are places to be; elsewhere such
                a line stays in red)
        glow    how much light the paper has of its own (.3; more where it lies in the shade)
        help    the line under the sheet    ghost  [[[x, z], ...], ...] lines a pale finger shows on a sheet nobody has drawn on
        wake()  until this is true there is nothing here at all          after() called when the floor has changed
     DRAW.lake(L, id, s)    the same for a lake: y the water's height, wet(cx, cz) its squares
     DRAW.fill(W)      play.js, as the level loads: the boards, the paper, the chests, what was drawn before
     DRAW.tick(dt, W)  play.js, every frame

   Nothing useless is made: a circle round the red cross puts the mushroom at the foot, on the paper, where it does throw him up there;
   none is made as high as the chest, or under Pip's own feet; a bridge never leads from an islet back to itself; and where a giant
   stem stands in the way of the planks the line stays in red.
   One stroke may be two things: over an islet it is two bridges. Only a bridge's part over water or air uses ink, so a straight
   line is thrifty; a ladder costs its height and a little more. 'Rub out' takes the last stroke back and gives its ink back too.
   Kept in the journey: draw.<key> the strokes (decimetres from the box's corner), drawn.<key> once the paper has turned,
   draw.<key>.chest.<n> each chest. In a stroke, a bridge over water is just its points; G, L and M mark a bridge over a gap, a
   ladder and a mushroom. */
const DRAW = (() => {
  const V3 = THREE.Vector3, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  const lakes = {}, WIDE = 1.55, PAPER = '#efe1bd', INK = '#4a3018', TEAL = '#1f7a72', PX = 20, GLOW = .3;   // GLOW: paper keeps a little light of its own, or in the shade it looks like slate
  let K = null, all = [];                                    // K: the patch being worked on; all: every patch of the level that is open
  const rnd = s => () => (s = s * 16807 % 2147483647) / 2147483647;
  const val = k => typeof J !== 'undefined' ? J.val(k) : undefined, has = k => typeof J !== 'undefined' && J.has(k), keep = k => { if (typeof J !== 'undefined') J.set(k); };
  const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]], CLIFF = 1.5, OUT = .66, STEEP = .5;   // CLIFF: a step this high is a cliff on the sheet; OUT: how far a ladder stands off the rock; STEEP: the steepest a bridge may run

  function lake(L, id, s) { (lakes[id] ||= []).push({ L, id, key: id, ink: 40, chests: [], land: [], ...s }); }
  function patch(L, id, s) {
    const p = { L, id, key: id + '.' + s.n, ink: 26, chests: [], land: [], throw: 10, ...s }; (lakes[id] ||= []).push(p);
    for (const c of p.land) { const [x0, z0, x1, z1] = c.box, r = c.round || 0;
      for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { const i = z * L.W + x, dx = Math.max(x0 + r - x - .5, x + .5 - x1 + r, 0), dz = Math.max(z0 + r - z - .5, z + .5 - z1 + r, 0); if (r && (Math.hypot(dx, dz) > r + LAND.h1(x, z) * .9 - .5 || (z < z1 - 3 && ((x === x0 && LAND.wob(z * 2.3, x0) > 0) || (x === x1 - 1 && LAND.wob(z * 2.3, x1) > 0))) || (z === z0 && LAND.wob(x * 2.3, z0) > 0))) continue;   // (its corners broken, its sides uneven; the face toward the board, the south one, whole)
        L.G[i] = L.WALK[i] = c.h; if (c.k !== undefined) L.KD[i] = c.k; L.WET[i] = L.DECK[i] = L.SKIP[i] = 0; if (!c.rim) L.FLOOR[i] = 1; } }
    // plants keep off the paper, the board, and the foot and top of the crag (shared/plants.js reads L.clear)
    const cl = L.clear ||= []; cl.push([p.board[0], p.board[1], 3.2]); for (const [x, z] of p.chests) cl.push([x, z, 2.2]); for (const { box: b, rim } of p.land) if (!rim) cl.push([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, Math.hypot(b[2] - b[0], b[3] - b[1]) / 2 + 1.2, true]);   // (true: only trees, bushes and boulders)
    const [x0, z0, x1, z1] = p.box;
    if (p.on) for (let z = z0; z < z1; z += 2) for (let x = x0; x < x1; x += 2) if (p.on(x + .5, z + .5) && !L.WET[z * L.W + x]) cl.push([x + .5, z + .5, 1.6]);
  }

  /* ---------------- from a finger's line to bridges ---------------- */
  const cell = (x, z) => { const { L } = K, i = Math.floor(z) * L.W + Math.floor(x); return x < 0 || z < 0 || x >= L.W || z >= L.D ? -1 : i; };
  const wetAt = (x, z) => { const i = cell(x, z); return i >= 0 && K.wet[i] === 1; };
  const landAt = (x, z) => { const i = cell(x, z), { L } = K; return i >= 0 && !L.WET[i] && L.WALK[i] < (K.max ?? K.y + 6); };      // ground to stand on, not the cliff round the level
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), long = p => { let d = 0; for (let i = 1; i < p.length; i++) d += dist(p[i - 1], p[i]); return d; };
  function every(p, step) { const out = [p[0].slice()]; let left = step; for (let i = 1; i < p.length; i++) { let a = p[i - 1]; const b = p[i]; let d = dist(a, b); while (d >= left && d > 0) { const t = left / d; a = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; out.push(a); d -= left; left = step; } left -= d; }
    const e = p[p.length - 1]; if (dist(out[out.length - 1], e) > .05 || out.length < 2) out.push(e.slice()); else out[out.length - 1] = e.slice(); return out; }
  function shore(p, r = 4.5) { let best = null, bd = r; for (let a = 0; a < 40; a++) for (let d = .5; d <= bd; d += .5) { const q = [p[0] + Math.cos(a / 40 * 6.2832) * d, p[1] + Math.sin(a / 40 * 6.2832) * d]; if (landAt(...q)) { if (d < bd || !best) { bd = d; best = q; } break; } } return best; }
  // do two spots lie on one small islet? (its squares counted out from the first; a big land is no islet)
  function sameIslet(a, b, most = 200) { const { L } = K, i0 = cell(...a), i1 = cell(...b), seen = new Set([i0]), q = [i0]; for (let n = 0; n < q.length; n++) { if (seen.size > most) return false; const x = q[n] % L.W, z = (q[n] - x) / L.W; for (const [dx, dz] of DIRS) { const i = cell(x + dx + .5, z + dz + .5); if (i >= 0 && !seen.has(i) && !L.WET[i]) { seen.add(i); q.push(i); } } } return seen.has(i1); }
  // a stroke over water: { bridges: [[x, z]...], why } ; why says what stopped it when there is none
  function plan(raw) {
    if (raw.length < 2) return { bridges: [], why: 'short' }; let p = raw.map(q => q.slice());
    if (wetAt(...p[0])) { const s = shore(p[0]); if (s) p.unshift(s); } const e = p[p.length - 1]; if (wetAt(...e)) { const s = shore(e); if (s) p.push(s); }
    p = every(p, .5); const out = []; let from = null, run = [], open = false;
    for (const q of p) { if (wetAt(...q)) { run.push(q); continue; } const land = landAt(...q); if (run.length) { if (from && land) out.push([from, ...run, q]); else open = true; run = []; } from = land ? q : null; }
    if (run.length) open = true;
    const bridges = out.map(b => { let s = every(b, 1); for (let k = 0; k < 4; k++) s = s.map((q, i) => i === 0 || i === s.length - 1 ? q : [(s[i - 1][0] + q[0] * 2 + s[i + 1][0]) / 4, (s[i - 1][1] + q[1] * 2 + s[i + 1][1]) / 4]); return s; }).filter(b => long(b) > 2.2 && (!sameIslet(b[0], b[b.length - 1]) || (open = true, false)));
    return { bridges, why: bridges.length ? '' : open ? 'bank' : 'short' };
  }
  /* ---------------- what did the finger mean? ---------------- */
  const hAt = (x, z) => { const i = cell(x, z), h = i < 0 ? 99 : K.L.WALK[i]; return h >= 90 ? NaN : h; };
  const high = (x, z) => landAt(x, z) || wetAt(x, z);
  const taken = (x, z, r) => K.W.solids.some(([a, b, q]) => q < 40 && Math.hypot(a - x, b - z) < q + r) || K.W.chests.some(c => Math.hypot(c.m.position.x - x, c.m.position.z - z) < 1 + r) || Math.hypot(K.board[0] - x, K.board[1] - z) < 1.2 + r;
  const drawnAt = (x, z, r, kind) => K.strokes.flat().some(b => b.kind && (!kind || b.kind === kind) && b.kind !== 'gap' && Math.hypot(b[0][0] - x, b[0][1] - z) < r);

  const spanned = (x, z, r) => K.strokes.flat().some(b => (!b.kind || b.kind === 'gap') && b.some(q => Math.hypot(q[0] - x, q[1] - z) < r));   // a bridge stands there

  // is it a loop? How far round its own middle the finger went, and whether it came back to where it began
  function ring(raw) {
    const q = every(raw, .3), n = q.length; let cx = 0, cz = 0; for (const p of q) { cx += p[0] / n; cz += p[1] / n; }
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, rad = 0; for (const [x, z] of q) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); rad += Math.hypot(x - cx, z - cz) / n; }
    let turn = 0, last = null; for (const [x, z] of q) { if (Math.hypot(x - cx, z - cz) < rad * .3) continue; const a = Math.atan2(z - cz, x - cx); if (last !== null) { let d = a - last; d -= Math.round(d / 6.2832) * 6.2832; turn += d; } last = a; }
    turn = Math.abs(turn); const gap = dist(raw[0], raw[raw.length - 1]), slim = Math.min(x1 - x0, z1 - z0) / Math.max(x1 - x0, z1 - z0, .01), round = slim > .3 && rad > .55;
    return { loop: round && (turn > 5.5 || (turn > 4.4 && gap < rad * 1.15)), almost: round && turn > 3.5 && rad < 8, cx, cz, rad, q };
  }
  // the best spot for a mushroom inside a loop: flat, dry, nothing on it, on the ground most of the loop lies on
  const flatAt = (x, z, h) => { for (let b = 0; b < 12; b++) for (const r of [.7, 1.35]) { const X = x + Math.cos(b * .5236) * r, Z = z + Math.sin(b * .5236) * r; if (!landAt(X, Z) || Math.abs(LAND.surf(K.L, X, Z) - h) > .55) return false; } return true; };
  const freeAt = (x, z, r) => { const p = K.W.pip.position; return !(taken(x, z, .8) || drawnAt(x, z, 2.5) || spanned(x, z, 2.6) || Math.hypot(p.x - x, p.z - z) < r + 1.1); };   // (nor under Pip: he would bounce for ever)
  const shroom = (x, z, r) => { const m = [[x, z]]; m.kind = 'mushroom'; m.r = r; return { m }; };
  function spot(R) {
    if (R.rad > 7.5) return { why: 'big' }; const r = clamp(R.rad * .55, 1, 2), X = K.foot !== undefined && K.chests.find(([x, z]) => Math.hypot(x - R.cx, z - R.cz) < Math.max(R.rad, 1)); if (X) return foot(X, r);
    // a circle on the islet the cross stands on, before he has been there: only a bridge leads to it
    if (K.foot === undefined && K.chests.some((c, n) => !has('draw.' + K.key + '.chest.' + n) && sameIslet(c, c) && (dist(c, [R.cx, R.cz]) < R.rad || sameIslet(c, [R.cx, R.cz])))) return { why: 'help' };
    const hs = R.q.map(([x, z]) => landAt(x, z) ? hAt(x, z) : NaN).filter(h => h === h).sort((a, b) => a - b); if (hs.length < R.q.length * .5) return { why: 'open' };
    const base = hs[hs.length >> 1]; if (hs.filter(h => Math.abs(h - base) < 1.3).length < R.q.length * .5) return { why: 'open' }; if (K.foot !== undefined && base > K.prize - 1) return { why: 'high' };
    const near = Math.hypot(K.W.pip.position.x - R.cx, K.W.pip.position.z - R.cz) < R.rad + 1 ? r + 1.4 : 0;   // (a circle round his own face: beside him, then)
    let full = false; for (let d = 0; d <= Math.max(1.2, R.rad * .85, near); d += .3) for (let a = 0; a < (d ? 16 : 1); a++) { const x = R.cx + Math.cos(a / 16 * 6.2832) * d, z = R.cz + Math.sin(a / 16 * 6.2832) * d, h = landAt(x, z) ? LAND.surf(K.L, x, z) : NaN; if (!(Math.abs(h - base) < 1.3) || !flatAt(x, z, h)) continue;
      if (freeAt(x, z, r)) return shroom(x, z, r); full = true; }
    return { why: full ? 'taken' : 'open' };
  }
  // a circle round the red cross itself: he wants to be up there, so the mushroom stands at the foot, on the paper, as near as there is room
  function foot([cx, cz], r) {
    let best = null, bd = 1e9, full = false; for (const i of K.cells) { if (K.L.WET[i]) continue; const x = i % K.L.W + .5, z = Math.floor(i / K.L.W) + .5, d = Math.hypot(x - cx, z - cz), h = LAND.surf(K.L, x, z); if (d >= bd || h > K.prize - 2 || !landAt(x, z) || !flatAt(x, z, h)) continue; if (freeAt(x, z, r)) { bd = d; best = [x, z]; } else full = true; }
    return best ? shroom(...best, r) : { why: full ? 'taken' : 'help' };
  }

  // a ladder at the cliff the line crosses near E: on the flat stretch of face nearest to it, feet and head free. up: which way the ground rises
  function place(E, lo, hi, up) {
    const { L } = K, H = (x, z) => landAt(x + .5, z + .5) ? hAt(x + .5, z + .5) : NaN, ex = Math.floor(E[0]), ez = Math.floor(E[1]); let best = null, bs = 3.1, full = false;
    for (let z = ez - 3; z <= ez + 3; z++) for (let x = ex - 3; x <= ex + 3; x++) { const y0 = H(x, z); if (!(Math.abs(y0 - lo) < 1.1)) continue;
      DIRS.forEach(([nx, nz], d) => { const at = (u, k) => H(x - nx * k + (nz ? u : 0), z - nz * k + (nx ? u : 0)), y1 = at(0, 1); if (!(Math.abs(y1 - hi) < 1.1) || !(Math.abs(at(0, 2) - y1) < .8)) return;
        const face = u => Math.abs(at(u, 0) - y0) < .5 && Math.abs(at(u, 1) - y1) < .7 && Math.abs(at(u, 2) - y1) < .9; let a = 0, b = 0; while (a > -4 && face(a - 1)) a--; while (b < 4 && face(b + 1)) b++; if (b === a) return;
        const s0 = (nz ? x : z) + a + .8, s1 = (nz ? x : z) + b + .2, e = nz ? E[0] : E[1], line = nz ? z + (nz < 0 ? 1 : 0) : x + (nx < 0 ? 1 : 0);
        for (let k = 0; k < 13; k++) { const s = clamp(e + (k & 1 ? 1 : -1) * Math.ceil(k / 2) * .3, s0, s1), X = nz ? s : line, Z = nz ? line : s, sc = Math.hypot(X - E[0], Z - E[1]) + 1.1 * (1 + nx * up[0] + nz * up[1]) + (b - a < 2 ? .5 : 0); if (sc >= bs) continue;
          if (taken(X + nx * .95, Z + nz * .95, .5) || taken(X - nx * .8, Z - nz * .8, .4) || drawnAt(X, Z, 1.5, 'ladder') || spanned(X, Z, 2.5) || drawnAt(X + nx, Z + nz, 2.3, 'mushroom')) { full = true; continue; } bs = sc; best = [X, Z, d]; } }); }
    return best ? rung(...best) : { why: full ? 'taken' : 'cliff' };
  }
  // the ladder at a point of a face: [its foot, its head], with everything shared/climb.js needs; null if there is no cliff there (any more)
  function rung(X, Z, d) {
    const [nx, nz] = DIRS[d] || DIRS[2], a = [X + nx * .9, Z + nz * .9], b = [X - nx * .75, Z - nz * .75]; if (!landAt(...a) || !landAt(...b)) return null;
    const y0 = LAND.surf(K.L, ...a), y1 = LAND.surf(K.L, ...b); if (y1 - y0 < CLIFF - .4 || y1 - y0 > 16) return null; const l = [a, b]; l.kind = 'ladder'; return Object.assign(l, { x: X, z: Z, d, nx, nz, y0, y1 });
  }
  // does something stand up through the planks of a bridge over a gap, or higher than them? (a giant stem, a wall)
  function blocked(l) { const y = heights(l), { L } = K; for (let j = 0; j < l.length; j++) { const n = j < l.length - 1 ? 2 : 1; for (let k = 0; k < n; k++) { const t = k / 2, px = l[j][0] + (k ? (l[j + 1][0] - l[j][0]) * t : 0), pz = l[j][1] + (k ? (l[j + 1][1] - l[j][1]) * t : 0); for (let z = Math.floor(pz - 1.3); z <= pz + 1.3; z++) for (let x = Math.floor(px - 1.3); x <= px + 1.3; x++) { if (Math.hypot(clamp(px, x, x + 1) - px, clamp(pz, z, z + 1) - pz) > 1.2) continue; const i = cell(x + .5, z + .5); if (i < 0 || L.WALK[i] >= 90 || L.WALK[i] > y[j] + 1) return true; } } if (K.W.solids.some(([a, b, r, top]) => r < 40 && Math.hypot(a - l[j][0], b - l[j][1]) < r + .6 && (top === undefined || top > y[j]))) return true; } return false; }
  // is this spot on the same high ground as the chest?
  const sameTop = (p, [x, z]) => { const h = hAt(x, z); if (!(Math.abs(hAt(...p) - h) < 1.3)) return false; const n = Math.ceil(dist(p, [x, z]) / .5); for (let i = 0; i <= n; i++) if (!(Math.abs(hAt(p[0] + (x - p[0]) * i / n, p[1] + (z - p[1]) * i / n) - h) < 1.6)) return false; return true; };
  // a line over land: the cliffs it goes up are ladders, and where it drops and climbs again it is a bridge over the gap
  function climbs(raw) {
    let q = every(raw, .25); const n0 = q.length, dir = (a, b) => { const l = dist(a, b) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; }, off = p => !high(...p) || !(hAt(...p) === hAt(...p));
    const steps = p => { const o = []; for (let i = 1; i < p.length; i++) { if (off(p[i]) || off(p[i - 1])) continue; const a = hAt(...p[i - 1]), b = hAt(...p[i]); if (Math.abs(b - a) < CLIFF) continue; const l = o[o.length - 1]; if (l && Math.sign(l.hi - l.lo) === Math.sign(b - a) && i - l.b < 7) { l.b = i; l.hi = b; } else o.push({ a: i - 1, b: i, lo: a, hi: b }); } return o; };
    // a line that stops just short of the rock is helped onto it (or, over a gap, onto the far side)
    const more = (p, far) => { const e = p[p.length - 1], [dx, dz] = dir(p[Math.max(0, p.length - 9)], e), o = []; for (let s = .25; s <= far; s += .25) { const t = [e[0] + dx * s, e[1] + dz * s]; if (off(t)) return null; o.push(t); if (hAt(...t) - hAt(...o[o.length - 2] || e) >= CLIFF) { for (let k = 1; k < 5; k++) o.push([t[0] + dx * k * .25, t[1] + dz * k * .25]); return o; } } return null; };
    if (off(q[0]) || off(q[n0 - 1])) { while (q.length > 4 && off(q[0])) q.shift(); while (q.length > 4 && off(q[q.length - 1])) q.pop(); if (q.length < n0 * .6) return { pieces: [], why: 'flat' }; }
    let S = steps(q); if (!S.length || (S[S.length - 1].hi < S[S.length - 1].lo && q.length - S[S.length - 1].b > 10)) { const m = more(q, S.length ? 2.6 : 1.2); if (m) q = q.concat(m); } S = steps(q); if (!S.length) { q.reverse(); const m = more(q, 1.2); if (m) q = q.concat(m); S = steps(q); }
    if (!S.length) return { pieces: [], why: 'flat' }; const pieces = []; let why = '', down = null;
    const ladder = (s, rise) => { const lo = Math.min(s.lo, s.hi), hi = Math.max(s.lo, s.hi), E = [(q[s.a][0] + q[s.b][0]) / 2, (q[s.a][1] + q[s.b][1]) / 2], g = dir(q[Math.max(0, s.a - 3)], q[Math.min(q.length - 1, s.b + 3)]), r = place(E, lo, hi, rise ? g : [-g[0], -g[1]]); if (r && !r.why) pieces.push(r); else why = (r && r.why) || 'cliff'; };
    for (const s of S) { if (s.hi < s.lo) { down = s; continue; } if (!down) { ladder(s, true); continue; }
      const a = q[Math.max(0, down.a - 1)], b = q[Math.min(q.length - 1, s.b + 1)], span = long(q.slice(down.a, s.b + 1)); let low = -1e9; for (let i = down.b; i <= s.a; i++) low = Math.max(low, hAt(...q[i]) || low);
      if (Math.min(down.lo, s.hi) - low < 1.9 || span < 2 || (!K.gap && !pieces.length && s.hi - down.lo > 2)) { ladder(s, true); down = null; continue; }
      if (!K.gap) { if (!pieces.length) why ||= 'help'; down = null; continue; }          // no bridge from height to height here (and past a ladder it is only a thumb's wobble over the brink)
      if (Math.abs(down.lo - s.hi) / Math.max(1, dist(a, b)) > STEEP) { why = 'steep'; down = null; continue; }
      let l = every([a, ...q.slice(down.a, s.b + 1), b], 1); for (let k = 0; k < 4; k++) l = l.map((p, i) => i === 0 || i === l.length - 1 ? p : [(l[i - 1][0] + p[0] * 2 + l[i + 1][0]) / 4, (l[i - 1][1] + p[1] * 2 + l[i + 1][1]) / 4]); l.kind = 'gap'; down = null; if (blocked(l) || [l[0], l[l.length - 1]].some(e => drawnAt(e[0], e[1], 3, 'ladder'))) why = 'taken'; else pieces.push(l); }
    // drawn from the top down: the same ladder. But over a gap, down from any side but the chest's, it is a bridge that stops short
    if (down && !pieces.length && !why) { if (K.gap && !K.chests.some(c => sameTop(q[Math.max(0, down.a - 1)], c))) why = 'bank'; else ladder(down, false); }
    return { pieces: why && !pieces.length ? [] : pieces, why: pieces.length ? '' : why || 'cliff' };
  }
  // the whole question: { pieces, why }. why says what is missing when there are none
  function read(raw) {
    const no = why => ({ pieces: [], why }); if (raw.length < 2 || long(raw) < 1.5) return no('short');
    const R = ring(raw), B = plan(raw), wet = R.q.filter(p => wetAt(...p)).length / R.q.length;
    if (R.loop && !(B.bridges.length && wet > .4)) { const s = spot(R); if (s.m) return { pieces: [s.m], why: '' }; if (!B.bridges.length || s.why === 'big') return no(s.why); }
    if (B.bridges.length) return { pieces: B.bridges, why: '' }; if (wet > .5) return no(B.why);
    const C = R.almost ? no('ring') : climbs(raw); if (C.pieces.length) return C; return no(R.almost ? 'ring' : B.why === 'bank' ? 'bank' : long(raw) < 3 ? 'short' : C.why);
  }

  const costOf = b => b.kind === 'ladder' ? b.y1 - b.y0 + 2 : b.kind === 'mushroom' ? 8 + b.r * 2 : long(b);
  const inkOf = strokes => strokes.reduce((n, s) => n + s.reduce((m, b) => m + costOf(b), 0), 0);
  const pack = strokes => { const [x0, z0] = K.box, pt = q => Math.round((q[0] - x0) * 10) + ',' + Math.round((q[1] - z0) * 10); return strokes.map(s => s.map(b => b.kind === 'ladder' ? 'L ' + pt([b.x, b.z]) + ' ' + b.d : b.kind === 'mushroom' ? 'M ' + pt(b[0]) + ' ' + Math.round(b.r * 10) : (b.kind === 'gap' ? 'G ' : '') + b.map(pt).join(' ')).join('|')).join('/'); };
  const unpack = t => { const [x0, z0] = K.box; if (typeof t !== 'string' || !t) return []; const pt = q => { const [a, c] = q.split(',').map(Number); if (!isFinite(a + c)) throw 0; return [x0 + a / 10, z0 + c / 10]; };
    const one = b => { const w = b.split(' '), k = w[0]; if (k === 'L') { const [x, z] = pt(w[1]); return rung(x, z, +w[2]); } if (k === 'M') { const m = [pt(w[1])]; m.kind = 'mushroom'; m.r = clamp(+w[2] / 10 || 1, 1, 2); return landAt(...m[0]) ? m : null; } if (k === 'G') { if (!K.gap) return null; const l = w.slice(1).map(pt); l.kind = 'gap'; return l.length > 1 ? l : null; } const l = w.map(pt); return l.length > 1 ? l : null; };
    try { return t.split('/').map(s => s.split('|').map(one).filter(Boolean)).filter(s => s.length); } catch (e) { return []; } };

  /* ---------------- the floor ---------------- */
  // the bridge as Pip walks it: every water square within reach of the line is a deck, at the line's height there
  // (a bank or islet it brushes past is raised to the planks too, or he would wade in them; that ground is put back first)
  function floor() {
    const { L } = K; for (let i = 0; i < K.wet.length; i++) if (K.wet[i]) { L.WALK[i] = L.G[i]; L.DECK[i] = 0; } for (const [i, y] of K.raised) L.WALK[i] = y; K.raised.clear(); K.over.clear();
    const lines = K.strokes.flat().filter(b => b.kind !== 'ladder' && b.kind !== 'mushroom'); for (const b of lines) K.tops.set(b, heights(b));
    for (const b of lines) { const y = K.tops.get(b); for (let j = 0; j < b.length; j++) { const [px, pz] = b[j]; for (let z = Math.floor(pz - 2); z <= pz + 2; z++) for (let x = Math.floor(px - 2); x <= px + 2; x++) { const i = cell(x + .5, z + .5); if (i < 0 || !(K.wet[i] || landAt(x + .5, z + .5))) continue;
      let d = 1e9, h = 0; for (let k = Math.max(0, j - 2); k < Math.min(b.length - 1, j + 2); k++) { const [ax, az] = b[k], [bx, bz] = b[k + 1], l2 = (bx - ax) ** 2 + (bz - az) ** 2 || 1, t = clamp(((x + .5 - ax) * (bx - ax) + (z + .5 - az) * (bz - az)) / l2, 0, 1), q = Math.hypot(x + .5 - ax - (bx - ax) * t, z + .5 - az - (bz - az) * t); if (q < d) { d = q; h = y[k] + (y[k + 1] - y[k]) * t; } }
      if (d >= WIDE) continue; if (b.kind === 'gap') { if (L.WALK[i] < h - .45) K.over.set(i, Math.max(h, K.over.get(i) ?? -99)); continue; } if (K.wet[i]) { L.WALK[i] = L.DECK[i] ? Math.max(L.WALK[i], h) : h; L.DECK[i] = 1; } else if (h > L.WALK[i] + .15) { if (!K.raised.has(i)) K.raised.set(i, L.WALK[i]); L.WALK[i] = h; } } } }
    K.after?.();
  }
  // a bridge over a dry gap is a floor above a floor: he is on it if his feet are up there, and walks under it if not
  const overAt = (x, z) => { for (const k of all) if (k.over.size && k.W) { const h = k.over.get(Math.floor(z) * k.L.W + Math.floor(x)); if (h !== undefined && k.W.py >= h - .6) return h; } return null; };
  function layer(W) { const s = W.surfAt, dry = f => f && ((x, z) => overAt(x, z) === null && f(x, z)); W.surfAt = (x, z) => overAt(x, z) ?? s(x, z); for (const k of ['isWater', 'wetAt', 'wetCell']) if (W[k]) W[k] = dry(W[k]); }
  // from one bank's height to the other's, with a little rise in the middle
  // (told by where a point is, not how far along: lanes of a scribble side by side are level. An end saved a hand's breadth into the water still means its bank)
  function heights(b) { const { L } = K, bank = q => landAt(...q) ? q : shore(q, 1.6) || q, a = b[0], e = b[b.length - 1], y0 = LAND.surf(L, ...bank(a)) + .1, y1 = LAND.surf(L, ...bank(e)) + .1;
    return b.map(q => { const d0 = dist(q, a), d1 = dist(q, e), t = d0 / (d0 + d1 || 1); return y0 + (y1 - y0) * t + .5 * smooth(Math.min(d0, d1) / 7); }); }

  /* ---------------- what is built: { mesh, up, set(seconds since its first piece fell) -> is it all there } ---------------- */
  const build = b => b.kind === 'ladder' ? ladder(b) : b.kind === 'mushroom' ? mushroom(b) : bridge(b);
  function bridge(b) {
    const M = MEADOWKIT, P = [], C = [], pieces = [], y = K.tops.get(b) || heights(b), all = long(b), at = s => { let d = 0; for (let i = 1; i < b.length; i++) { const e = dist(b[i - 1], b[i]); if (d + e >= s || i === b.length - 1) { const t = clamp((s - d) / (e || 1), 0, 1), dx = (b[i][0] - b[i - 1][0]) / (e || 1), dz = (b[i][1] - b[i - 1][1]) / (e || 1); return { x: b[i - 1][0] + (b[i][0] - b[i - 1][0]) * t, z: b[i - 1][1] + (b[i][1] - b[i - 1][1]) * t, y: y[i - 1] + (y[i] - y[i - 1]) * t, nx: -dz, nz: dx }; } d += e; } };
    const side = (p, w, dy) => [p.x + p.nx * w, p.y + dy, p.z + p.nz * w], add = (s, f) => { const n = P.length; f(); pieces.push({ a: n, b: P.length, s: s / all }); }, r = rnd(Math.round(b[0][0] * 71 + b[0][1] * 13 + all * 7) + 5), H = 1.02, E = WIDE + .2;
    const n = Math.max(3, Math.round(all / .5)), step = all / n;
    for (let i = 0; i < n; i++) { const p = at((i + .5) * step), k = (r() - .5) * .1; add(i * step, () => M.timber(P, C, side(p, -WIDE - .28 - r() * .12, -.09 + k * .3), side(p, WIDE + .28 + r() * .12, -.09 - k * .3), step * (.9 + r() * .06), .17, { plank: true, k: 1.28 + .26 * r() })); }
    const m = Math.max(1, Math.round(all / 2)); for (let i = 0; i < m; i++) { const p = at(all * i / m), q = at(all * (i + 1) / m); add(all * i / m, () => { for (const s of [-1, 1]) M.timber(P, C, side(p, s * (WIDE - .3), -.34), side(q, s * (WIDE - .3), -.34), .26, .3, { k: .84 }); }); }
    const posts = Math.max(2, Math.round(all / 2.7)); let last = null;
    for (let i = 0; i <= posts; i++) { const s = clamp(all * i / posts, .2, all - .2), p = at(s), end = i === 0 || i === posts, w = end ? .3 : .22, deep = wetAt(p.x, p.z);
      add(s, () => { for (const e of [-E, E]) { M.timber(P, C, side(p, e, deep && i % 2 === 0 ? K.y - p.y - .5 : -.55), side(p, e, H + (end ? .2 : 0)), w, w, { k: 1.06 }); M.timber(P, C, side(p, e, H + (end ? .2 : 0)), side(p, e, H + (end ? .32 : .1)), w + .12, w + .12, { k: 1.24, taper: .6 }); M.knot(P, C, side(p, e, H - .2), w); }
        if (last) for (const e of [-E, E]) { M.rope(P, C, side(last, e, H - .16), side(p, e, H - .16), .18); M.rope(P, C, side(last, e, H * .5), side(p, e, H * .5), .14, .035); } }); last = p; }
    const mesh = M.mesh(P, C); mesh.name = 'drawn'; mesh.userData.noView = true; const pos = mesh.geometry.attributes.position; mesh.geometry.computeBoundingSphere(); mesh.geometry.boundingSphere.radius += 4;
    return done({ mesh, pos, base: pos.array.slice(), pieces, len: all, line: b, at, drop: [0, 3.2, 0] });
  }
  const done = B => { B.last = B.len / (B.pace || PACE) + FALL * 1.6; B.set = g => grow(B, g).all; B.gone = () => { K.W.group.remove(B.mesh); B.mesh.geometry.dispose(); }; return B; };
  // a ladder: two poles up the face and over its edge, a rung every step, each pushed in from in front, from the foot up
  const RUNG = .45;
  function ladder(b) {
    const M = MEADOWKIT, P = [], C = [], pieces = [], { nx, nz, y0, y1 } = b, X = b.x + nx * OUT, Z = b.z + nz * OUT, H = y1 - y0, r = rnd(Math.round(b.x * 71 + b.z * 13) + 5), all = H + 1.1, W2 = .56;
    const at = (s, y, o = 0) => [X - nz * s + nx * o, y, Z + nx * s + nz * o], add = (s, f) => { const n = P.length; f(); pieces.push({ a: n, b: P.length, s: clamp(s / all, 0, 1) }); };
    const n = Math.max(2, Math.round(all / 1.6)), wob = [0, 1].map(() => Array.from({ length: n + 1 }, (_, i) => i ? (r() - .5) * .09 : 0));
    for (let i = 0; i < n; i++) { const a = y0 - .25 + (all + .25) * i / n, c = y0 - .25 + (all + .25) * (i + 1) / n; add(all * i / n * .92, () => { for (const s of [-1, 1]) { const w = wob[(s + 1) / 2]; M.timber(P, C, at(s * (W2 + w[i]), a - .06), at(s * (W2 + w[i + 1]), c + .06), .17, .17, { k: 1.02 + .12 * r(), round: true }); if (i) M.knot(P, C, at(s * (W2 + w[i]), a), .11); } }); }
    for (let y = y0 + RUNG; y < y1 + .1; y += RUNG) add(y - y0 + .25, () => { const t = (r() - .5) * .05; M.timber(P, C, at(-W2 - .16 - r() * .08, y - t, .05), at(W2 + .16 + r() * .08, y + t, .05), .13, .13, { k: 1.26 + .24 * r() }); });
    for (const y of [y0 + H * .36, y1 - .28]) add(y - y0 + .5, () => { for (const s of [-1, 1]) { M.timber(P, C, at(s * W2, y, .02), at(s * W2, y + .05, -OUT - .1), .12, .12, { k: .9 }); M.knot(P, C, at(s * W2, y), .12); } });   // held to the rock
    for (const s of [-1, 1]) add(all, () => M.timber(P, C, at(s * W2, y0 + all), at(s * W2, y0 + all + .1), .25, .25, { k: 1.3, taper: .6 }));
    const mesh = M.mesh(P, C); mesh.name = 'drawn'; mesh.userData.noView = true; const pos = mesh.geometry.attributes.position; mesh.geometry.computeBoundingSphere(); mesh.geometry.boundingSphere.radius += 3;
    return done({ mesh, pos, base: pos.array.slice(), pieces, len: all, line: b, pace: 8, drop: [nx * 2.4, .9, nz * 2.4], at: s => { const p = at(0, y0 + s, .2); return { x: p[0], y: p[1], z: p[2] }; } });
  }
  // a bounce mushroom: up out of the ground, too tall, too flat, and settled
  function mushroom(b) {
    const m = MODELS.makeBounceMushroom(), u = m.userData, s = 1.35 + (b.r - 1) * .6, y = LAND.surf(K.L, ...b[0]); m.position.set(b[0][0], y - .04, b[0][1]); m.rotation.y = b[0][0] * 1.7; m.traverse(o => { o.userData.noView = true; }); u.squash = u.capPivot;
    const e = { m, x: b[0][0], z: b[0][1], y, t: 0, v: Math.sqrt(68 * K.throw), r: .75 * s };   // (68: twice his weight, shared/play.js)
    return { mesh: m, line: b, len: 1, pieces: [], last: 1.15, bounce: e, at: () => ({ x: e.x, y, z: e.z }), gone() { K.W.group.remove(m); },
      set(g) { const t = clamp(g / 1.1, 0, 1), calm = typeof FX !== 'undefined' && FX.calm, k = g <= 0 ? .001 : t >= 1 ? 1 : calm ? smooth(t * 2) : 1 + Math.exp(-5.5 * t) * -Math.cos(t * 17), w = t >= 1 || g <= 0 || calm ? 0 : Math.exp(-4 * t) * Math.sin(t * 21) * .34; m.visible = g > 0; m.scale.set(s * k * (1 - w * .6), Math.max(.001, s * k * (1 + w)), s * k * (1 - w * .6)); m.rotation.z = w * .35; return t >= 1; } };
  }
  // how far a bridge or a ladder has come: g seconds since its first piece fell. Each piece drops from above and settles with a small bounce
  const FALL = .34, PACE = 15;   // seconds a plank falls; metres of bridge a second
  function grow(B, g) {
    const a = B.pos.array, [dx, dy, dz] = B.drop, pace = B.pace || PACE; let landed = 0, all = true;
    for (const p of B.pieces) { const t = (g - p.s * B.len / pace) / FALL; if (t >= 1.5) { if (!p.done) { p.done = true; for (let i = p.a; i < p.b; i++) a[i] = B.base[i]; } landed++; continue; } all = false; p.done = false;
      if (t <= 0) { for (let i = p.a; i < p.b; i += 3) { a[i] = B.base[p.a]; a[i + 1] = K.y - 6; a[i + 2] = B.base[p.a + 2]; } continue; }
      const h = t < 1 ? 1 - t * t : -Math.sin((t - 1) * 2 * Math.PI) * .028; for (let i = p.a; i < p.b; i += 3) { a[i] = B.base[i] + h * dx; a[i + 1] = B.base[i + 1] + h * dy; a[i + 2] = B.base[i + 2] + h * dz; } }
    B.pos.needsUpdate = true; return { all, landed };
  }
  function clear() { for (const B of K.built) { B.gone(); if (B.bounce) { const i = K.W.bounces.indexOf(B.bounce); if (i >= 0) K.W.bounces.splice(i, 1); } } K.built = []; if (K.W.ladders) K.W.ladders = K.W.ladders.filter(l => l.of !== K.key); }
  function raise(fresh = []) { clear(); for (const b of K.strokes.flat()) { const B = build(b); B.up = !fresh.includes(b); if (!B.up) { for (const p of B.pieces) p.done = false; B.set(-1); } else if (B.bounce) B.set(9); K.built.push(B); K.W.group.add(B.mesh); LOOK.dress(B.mesh);
    if (B.bounce) K.W.bounces.push(B.bounce); if (b.kind === 'ladder') { b.of = K.key; (K.W.ladders ||= []).push(b); } } }

  /* ---------------- the bare paper in the world ---------------- */
  function doodles(g, k, r, B, dry) {   // what is printed on paper nobody has finished: fibres, a faint grid, a few inked waves (on dry land: tufts and little hills)
    const w = B[2] - B[0], h = B[3] - B[1]; g.fillStyle = PAPER; g.fillRect(0, 0, w * k, h * k);
    for (let i = 0; i < w * h * .8; i++) { g.fillStyle = r() < .5 ? '#d9c391' : '#fbf2d8'; g.globalAlpha = .25 + r() * .35; const s = (.05 + r() * .25) * k; g.fillRect(r() * w * k, r() * h * k, s, Math.max(1, .05 * k)); } g.globalAlpha = 1;
    g.strokeStyle = '#b99a62'; g.lineWidth = Math.max(1, .05 * k); g.globalAlpha = .4; g.setLineDash([.5 * k, .5 * k]); for (let x = 4; x < w; x += 6) { g.beginPath(); g.moveTo(x * k, 0); g.lineTo(x * k, h * k); g.stroke(); } for (let z = 4; z < h; z += 6) { g.beginPath(); g.moveTo(0, z * k); g.lineTo(w * k, z * k); g.stroke(); } g.setLineDash([]); g.globalAlpha = 1;
    g.strokeStyle = INK; g.lineCap = 'round'; g.lineWidth = Math.max(1.2, .11 * k); for (let i = 0; i < w * h / 46; i++) { const x = r() * w, z = r() * h, n = 2 + Math.floor(r() * 2); g.globalAlpha = .35 + r() * .3; g.beginPath(); if (dry) { if (i % 3) for (let j = -1; j < 2; j++) { g.moveTo((x + j * .22) * k, z * k); g.lineTo((x + j * .42) * k, (z - .62 + Math.abs(j) * .16) * k); } else { g.moveTo((x - .8) * k, z * k); g.quadraticCurveTo(x * k, (z - 1.5) * k, (x + .8) * k, z * k); } } else for (let j = 0; j < n; j++) { g.moveTo((x + j * .9) * k, z * k); g.quadraticCurveTo((x + j * .9 + .45) * k, (z - .5) * k, (x + j * .9 + .9) * k, z * k); } g.stroke(); } g.globalAlpha = 1;
  }
  /* the paper lies on whatever is under it: flat on water, over the ground like a cloth, and pinned up over the rock where a face
     rises out of it. One picture holds it all: the ground's part above, the faces' strips side by side below. */
  function paper() {
    const { L, bare } = K, [x0, z0, x1, z1] = K.area, w = x1 - x0, h = z1 - z0, W1 = L.W + 1, dry = !K.bareWet, r = rnd(77), wob = () => (r() - .5) * .16; LAND.shaped(L);
    // the faces, run by run, so a strip of paper goes on from one square to the next
    const F = [], isBare = (x, z) => { const i = cell(x, z); return i >= 0 && bare[i] === 1 && !L.WET[i]; };
    DIRS.forEach(([nx, nz], d) => { const a0 = nz ? z0 : x0, a1 = nz ? z1 : x1, b0 = nz ? x0 : z0, b1 = nz ? x1 : z1; for (let a = a0; a < a1; a++) for (let b = b0; b < b1; b++) { const x = nz ? b : a, z = nz ? a : b; if (!isBare(x, z)) continue; const i = cell(x, z), j = cell(x - nx, z - nz); if (j < 0 || L.WET[j] || L.WALK[j] >= 90 || L.G[j] - L.G[i] < 1.8) continue; F.push({ x, z, d, nx, nz, i, j, lo: L.G[i], hi: L.G[j] }); } });
    const HF = F.length ? Math.ceil(Math.max(...F.map(f => f.hi - f.lo))) + 1 : 0, per = Math.max(w, 1), rows = Math.ceil(F.length / per), k = Math.min(PX, Math.sqrt(1.6e6 / (w * (h + HF * rows)))), H = h + HF * rows;
    const cv = document.createElement('canvas'); cv.width = Math.round(w * k); cv.height = Math.round(H * k); const g = cv.getContext('2d'); doodles(g, k, rnd(4242), [x0, z0, x1, z0 + H], dry);
    F.forEach((f, n) => { f.u = n % per; f.v = h + Math.floor(n / per) * HF; });
    // an inked shore, a little unsteady; on dry land a torn edge
    g.strokeStyle = INK; g.lineWidth = (dry ? .11 : .2) * k; g.lineCap = 'round'; g.beginPath(); for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { if (!bare[z * L.W + x]) continue; for (const [dx, dz, ax, az, bx, bz] of [[-1, 0, 0, 0, 0, 1], [1, 0, 1, 0, 1, 1], [0, -1, 0, 0, 1, 0], [0, 1, 0, 1, 1, 1]]) { const o = cell(x + dx, z + dz); if (o < 0 || bare[o]) continue; const q = dry ? .34 : .22, ix = -dx * q, iz = -dz * q; g.moveTo((x - x0 + ax + ix + wob()) * k, (z - z0 + az + iz + wob()) * k); g.lineTo((x - x0 + bx + ix + wob()) * k, (z - z0 + bz + iz + wob()) * k); } } g.stroke();
    if (dry) { g.globalCompositeOperation = 'destination-out'; g.beginPath(); const bite = (x, z, s) => { g.moveTo(x * k + s * k, z * k); g.arc(x * k, z * k, s * k, 0, 7); };
      for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) if (bare[z * L.W + x]) for (const [dx, dz] of DIRS) { const o = cell(x + dx, z + dz); if (o < 0 || bare[o] || L.G[o] - L.G[z * L.W + x] > 1.8) continue; for (let q = 0; q < 4; q++) { const t = (q + r()) / 4; bite(x - x0 + (dx ? (dx > 0 ? 1 : 0) : t), z - z0 + (dz ? (dz > 0 ? 1 : 0) : t), .06 + r() * .16); } }
      for (const f of F) for (let q = 0; q < 4; q++) bite(f.u + (q + r()) / 4, f.v + HF - (f.hi - f.lo) + .5, .06 + r() * .2); g.fill(); g.globalCompositeOperation = 'source-over'; }
    const P = [], U = [], I = [], quad = (p, u) => { const n = P.length / 3; for (let i = 0; i < 4; i++) { P.push(...p[i]); U.push(u[i][0] / w, 1 - u[i][1] / H); } I.push(n, n + 2, n + 1, n + 1, n + 2, n + 3); };
    for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { const i = z * L.W + x; if (!bare[i]) continue; const q = [[0, 0], [1, 0], [0, 1], [1, 1]], u = q.map(([a, b]) => [x + a - x0, z + b - z0]);
      if (L.WET[i]) { quad(q.map(([a, b]) => [x + a, K.y + .13, z + b]), u); continue; }
      const c = L.CY, p = q.map(([a, b], n) => { const j = (z + b) * W1 + x + a; return [x + a + L.JX[j], c[i * 4 + n] + .035, z + b + L.JZ[j]]; });
      if (Math.abs(c[i * 4] - c[i * 4 + 3]) < Math.abs(c[i * 4 + 1] - c[i * 4 + 2]) + (LAND.h1(x, z * 3.7) - .5) * .08) { const n = P.length / 3; for (let a = 0; a < 4; a++) { P.push(...p[a]); U.push(u[a][0] / w, 1 - u[a][1] / H); } I.push(n, n + 2, n + 3, n, n + 3, n + 1); } else quad(p, u); }   // (creased the way the ground is)
    const M = MEADOWKIT, TP = [], TC = []; for (const f of F) { const { x, z, nx, nz } = f, line = nz ? z + (nz < 0 ? 1 : 0) : x + (nx < 0 ? 1 : 0), top = f.hi - .5, n = Math.max(2, Math.ceil((top - f.lo) / 1.4)), out = (a, y) => .55 + .06 * LAND.h1(Math.round(a) * 3.1, Math.round(y * 2)), at = (a, y) => { const o = out((nz ? x : z) + a, y); return nz ? [x + a, y, line + nz * o] : [line + nx * o, y, z + a]; };
      for (let q = 0; q < n; q++) { const ya = f.lo + (top - f.lo) * q / n, yb = f.lo + (top - f.lo) * (q + 1) / n, v = y => f.v + HF - (y - f.lo), p = [at(0, yb), at(1, yb), at(0, ya), at(1, ya)], u = [[f.u, v(yb)], [f.u + 1, v(yb)], [f.u, v(ya)], [f.u + 1, v(ya)]], flip = nz < 0 || nx > 0; quad(flip ? [p[1], p[0], p[3], p[2]] : p, flip ? [u[1], u[0], u[3], u[2]] : u); }
      const a = at(.5, top - .28); M.timber(TP, TC, a, [a[0] + nx * .16, a[1] + .02, a[2] + nz * .16], .17, .17, { k: 1.2 }); }   // a peg through each strip
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); geo.setIndex(I); geo.computeVertexNormals();
    // (seen from its front only, as the rock is: the camera may stand inside the cliff and look out)
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex, alphaTest: .5, emissiveMap: tex, emissive: 0xffe6b8, emissiveIntensity: K.glow ?? GLOW, polygonOffset: dry, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); mesh.name = 'paper'; mesh.userData.cast = false; mesh.userData.noView = true; K.W.group.add(mesh); LOOK.dress(mesh);
    let pegs = null; if (TP.length) { pegs = M.mesh(TP, TC); pegs.userData.noView = true; K.W.group.add(pegs); LOOK.dress(pegs); }
    K.paper = { mesh, pegs, cv, g, tex, k, F, HF, H }; if (dry) GRASS.bare(K.cells, true);
  }
  // a tall orange pennant on the board while the lake is paper, to be seen from the hill
  function pennant() {
    const M = MEADOWKIT, P = [], C = [], [bx, bz, rot] = K.board, a = rot * Math.PI / 180, x = bx + Math.cos(a) * 1.25, z = bz - Math.sin(a) * 1.25, y = K.W.surfAt(x, z); M.timber(P, C, [x, y - .3, z], [x, y + 5.6, z], .17, .17, { k: 1.1 }); M.timber(P, C, [x, y + 5.6, z], [x, y + 5.85, z], .3, .3, { k: 1.3, taper: .3 });
    const pole = M.mesh(P, C), n = 7, V = [], I = []; for (let i = 0; i <= n; i++) for (const s of [-1, 1]) V.push(i / n * 2.6, s * .62 * (1 - i / n), 0); for (let i = 0; i < n; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); geo.setIndex(I); geo.computeVertexNormals();
    const cloth = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: 0xf08a2c, side: THREE.DoubleSide, flatShading: true })); cloth.position.set(x, y + 4.95, z); const g = new THREE.Group(); g.add(pole, cloth); g.userData.noView = true; K.W.group.add(g); LOOK.dress(g); K.flag = { g, cloth, n, t: 0 };
  }
  function wave(dt) { const f = K.flag; if (!f) return; f.t += dt; const a = f.cloth.geometry.attributes.position; for (let i = 0; i <= f.n; i++) for (let s = 0; s < 2; s++) a.array[(i * 2 + s) * 3 + 2] = Math.sin(f.t * 4.2 - i * .95) * .055 * i; a.needsUpdate = true; f.cloth.rotation.y = -.35 + Math.sin(f.t * .6) * .25; }
  function unpaper() { if (K.flag) { K.W.group.remove(K.flag.g); K.flag.g.traverse(o => o.geometry && o.geometry.dispose()); K.flag = null; } const p = K.paper; if (!p) return; K.paper = null; GRASS.bare(K.cells, false); if (p.pegs) { K.W.group.remove(p.pegs); p.pegs.geometry.dispose(); } K.W.group.remove(p.mesh); p.mesh.geometry.dispose(); p.mesh.material.dispose(); p.tex.dispose(); p.cv.width = p.cv.height = 1; }

  /* ---------------- in the level ---------------- */
  function fill(W) {
    K = null; all = []; if (!lakes[W.id] || typeof MODELS === 'undefined' || typeof document === 'undefined') return;
    for (const s of lakes[W.id]) { const { L } = s, n = L.W * L.D, wet = new Uint8Array(n), bare = new Uint8Array(n), [bx0, bz0, bx1, bz1] = s.box, area = [L.W, L.D, 0, 0], cells = []; let low = 1e9, bareWet = 0;
      for (let z = 0; z < L.D; z++) for (let x = 0; x < L.W; x++) { const i = z * L.W + x, inBox = x >= bx0 && z >= bz0 && x < bx1 && z < bz1; if (inBox && L.WALK[i] < 90) low = Math.min(low, L.G[i]);
        if (L.WET[i] && !L.DECK[i] && (s.wet ? s.wet(x + .5, z + .5) : inBox)) wet[i] = 1; if (!(s.on ? inBox && s.on(x + .5, z + .5) && L.WALK[i] < 90 && !(L.WET[i] && !wet[i]) && !(L.DECK[i]) : wet[i])) continue;
        bare[i] = 1; cells.push(i); if (L.WET[i]) bareWet++; area[0] = Math.min(area[0], x); area[1] = Math.min(area[1], z); area[2] = Math.max(area[2], x + 1); area[3] = Math.max(area[3], z + 1); }
      all.push({ y: low, ...s, W, wet, bare, cells, bareWet: bareWet > cells.length / 2, area, strokes: [], built: [], paper: null, show: null, near: 0, raised: new Map(), over: new Map(), tops: new Map(), awake: false }); }
    W.blankAt = (x, z) => all.some(k => k.W === W && !!k.paper && k.bare[Math.floor(z) * k.L.W + Math.floor(x)] === 1); if (all.some(k => k.gap)) layer(W);
    for (const k of all) { K = k; if (!k.wake || k.wake()) appear(); } K = all[0];
  }
  // the board, the chests, the paper; or what was drawn before
  function appear() {
    const s = K, W = K.W; K.awake = true;
    if (K.on && !K.bareWet && K.chests.length) { const hs = K.cells.filter(i => !K.L.WET[i]).map(i => K.L.G[i]).sort((a, b) => a - b), top = LAND.surf(K.L, ...K.chests[0]); if (hs.length && top - hs[hs.length >> 1] > 2.5) { K.foot = hs[hs.length >> 1]; K.prize = top; } }   // (the paper lies at the foot of the chest's ledge)
    K.strokes = unpack(val('draw.' + K.key)); while (K.strokes.length && inkOf(K.strokes) > K.ink + 1) K.strokes.pop();
    const [bx, bz, rot] = s.board, m = MODELS.makeMapBoard(); m.position.set(bx, W.surfAt(bx, bz), bz); m.rotation.y = rot * Math.PI / 180; W.group.add(m); LOOK.dress(m); K.boardM = m;
    for (const a of [-.7, 0, .7]) W.solids.push([bx + Math.cos(m.rotation.y) * a, bz - Math.sin(m.rotation.y) * a, .3]);
    const me = K; (W.hits ||= []).push({ x: bx + Math.sin(m.rotation.y) * .9, y: m.position.y, z: bz + Math.cos(m.rotation.y) * .9, r: 2.3, label: 'Draw', hit: () => { if (!busy()) { K = me; openMap(); } } });
    s.chests.forEach(([x, z, holds], n) => { const flag = 'draw.' + s.key + '.chest.' + n, got = has(flag), c = MODELS.makeTreasureChest(); c.position.set(x, W.surfAt(x, z), z); c.rotation.y = Math.atan2(bx - x, bz - z); W.group.add(c); LOOK.dress(c); if (got) c.userData.play?.('open'); W.chests.push({ m: c, holds, hidden: false, opened: got, open: got ? 1 : 0, flag }); });
    if (!has('drawn.' + K.key) && !K.strokes.length) { paper(); pennant(); } else if (K.strokes.length) keep('drawn.' + K.key);
    if (K.strokes.length) { floor(); raise(); }
  }
  const busy = () => all.some(k => k.show);
  let nap = 0;
  function tick(dt, W, cam) {
    if (!all.length || all[0].W !== W) return; const was = K; nap -= dt;
    for (const k of all) { K = k; if (!k.awake) { if (nap <= 0 && k.wake() && !HUD.busy()) { appear(); const [x, z] = k.board; FX.burst('ink', x, W.surfAt(x, z) + 1.4, z, { n: 10, power: 1.2 }); } continue; } if (k.show) { showing(dt, cam); continue; } one(dt, W); } if (nap <= 0) nap = .5; K = all.find(k => k.show) || was;
  }
  function one(dt, W) {
    wave(dt); if (!K.paper || has('told.draw') || busy() || W.fighting || (typeof SKYRACE !== 'undefined' && SKYRACE.on) || (typeof HUD !== 'undefined' && HUD.busy())) { K.near = 0; return; }
    const p = W.pip.position; let d = Math.hypot(p.x - K.board[0], p.z - K.board[1]); if (d >= 13) for (let a = 0; a < 6.2; a += .785) { const i = cell(p.x + Math.sin(a) * 2.6, p.z + Math.cos(a) * 2.6); if (i >= 0 && K.bare[i]) d = 0; }
    K.near = d < 13 && Math.abs(W.py - W.surfAt(K.board[0], K.board[1])) < 5 ? K.near + dt : 0;
    if (K.near > .6 && typeof J !== 'undefined') { J.set('told.draw'); if (typeof HUD !== 'undefined') HUD.say(K.hint || 'Bare paper! Nobody ever drew this. Try the map board.'); }
  }

  /* ---------------- the map comes true ---------------- */
  function start() {
    const old = new Set(K.was.split(/[/|]/)), lines = K.strokes.flat().filter(b => !old.has(pack([[b]]))), first = !!K.paper; floor(); raise(lines); if (!lines.length) return; if (first && typeof J !== 'undefined') J.set('drawn.' + K.key);   // (kept at once: a page closed during the show opens on the finished lake)
    let n = 0; for (const B of K.built) { if (B.up) continue; B.t0 = n; n += Math.min(1.1, B.last * .5); }
    const pts = lines.flat(), mx = pts.reduce((a, q) => a + q[0], 0) / pts.length, mz = pts.reduce((a, q) => a + q[1], 0) / pts.length, tall = typeof innerHeight !== 'undefined' && innerHeight > innerWidth, long_ = lines.some(b => !b.kind || b.kind === 'gap');
    // from the south and above, the way the map looks at it: high over a lake; lower and nearer for a cliff, to see its face (over the top of it if the face is at the back)
    const lad = lines.find(b => b.kind === 'ladder'), back = lad && lad.nz < 0, y = lad ? lad.y0 + (lad.y1 - lad.y0) * .45 : lines.some(b => b.kind === 'gap') ? K.tops.get(lines.find(b => b.kind === 'gap'))[0] - 2 : lines[0].kind === 'mushroom' ? LAND.surf(K.L, ...lines[0][0]) + 1.5 : K.y, up = long_ ? (tall ? 38 : 28) : back ? 26 : (tall ? 15 : 11) - (lad ? 0 : 2), [up2, off2] = K.view || [], off = long_ ? (tall ? 21 : 20) : back ? 9 : (tall ? 22 : 18) - (lad ? 0 : 6);
    K.show = { t: 0, first, lines, ink: first ? 1.5 : .35, wash: 0, k: 0, tick: 0, cam: { pos: new V3(mx + 3, y + (up2 ?? up), mz + (off2 ?? off)), look: new V3(mx, y, mz - (tall && long_ ? 1.5 : 0)), k: 0, fog: 260 } }; HUD.hold('drawing', true); quiet(true); HUD.hush?.(); SND_('map_draw');
  }
  const SND_ = (k, o) => { if (typeof SOUND !== 'undefined') try { SOUND.ev(k, o); } catch (e) { /* silence is fine */ } };
  const quiet = on => { for (const e of [document.body, document.getElementById('pipHud')]) e && e.classList.toggle('quiet', on); };
  // a tap skips to the end of it
  if (typeof document !== 'undefined') { const skip = () => { const S = K && K.show; if (S && S.t > .7) S.skip = true; }; document.addEventListener('pointerdown', skip, true); document.addEventListener('keydown', e => { if (!e.repeat) skip(); }, true); }
  // where on the paper's picture a spot of ground is; and how far up a face, on the strip nearest to it
  const onPic = ([x, z]) => [(x - K.area[0]) * K.paper.k, (z - K.area[1]) * K.paper.k];
  function strip(x, z) { let best = null, bd = 9; for (const f of K.paper.F) { const d = Math.hypot(f.x + .5 - x, f.z + .5 - z); if (d < bd) { bd = d; best = f; } } return best && { f: best, u: best.u + clamp(best.nz ? x - best.x : z - best.z, .1, .9), v: best.v + K.paper.HF }; }
  function blob(g, r, seed) { const k = K.paper.k, S = K.show; g.beginPath(); const drop = (X, Z, s, R) => { const q = rnd(s), a0 = q() * 6.28; for (let j = 0; j <= 18; j++) { const a = a0 + j / 18 * 6.2832, d = R * k * (.84 + .2 * Math.sin(j * 6.2832 / 18 * 3 + a0) + .06 * Math.sin(a * 7)), x = X + Math.cos(a) * d, z = Z + Math.sin(a) * d; if (j) g.lineTo(x, z); else g.moveTo(x, z); } };
    for (const b of S.lines) for (let i = 0; i < b.length; i += 3) drop(...onPic(b[i]), Math.round(b[i][0] * 31 + b[i][1] * 17) + seed, r); g.fill('nonzero');
    if (K.paper.F.length) { const h = K.area[3] - K.area[1]; g.save(); g.beginPath(); g.rect(0, h * k, K.paper.cv.width, K.paper.cv.height); g.clip(); g.beginPath(); for (const b of S.lines) { const s = strip(...b[0]); if (!s) continue; const R = r - (b.kind === 'ladder' ? 0 : Math.hypot(s.f.x + .5 - b[0][0], s.f.z + .5 - b[0][1])); if (R > 0) for (let y = 0; y < K.paper.HF && y < R + (b.kind === 'ladder' ? 99 : 0); y++) drop(s.u * k, (s.v - y) * k, seed + y + 5, R); } g.fill('nonzero'); g.restore(); } }
  // the player's own line, soaking in from its first end to its last
  function soak(g, u) {
    const k = K.paper.k; g.strokeStyle = TEAL; g.lineWidth = (K.bareWet ? .55 : .42) * k; g.lineCap = g.lineJoin = 'round'; g.beginPath(); const run = pts => { const n = Math.floor((pts.length - 1) * u); for (let i = 0; i <= n; i++) { if (i) g.lineTo(...pts[i]); else g.moveTo(...pts[i]); } };
    for (const b of K.show.lines) { run((b.raw || b).map(onPic)); if (b.kind === 'ladder') { const s = strip(...b[0]); if (s) { const H = b.y1 - b.y0, P = Array.from({ length: 24 }, (_, i) => [(s.u + Math.sin(i * .9) * .06) * k, (s.v - H * i / 23) * k]); run(P); } } } if (u > 0) g.stroke();
  }
  // as the view comes down again Pip and the camera already look at what was made
  function face(cam) {
    const S = K.show, W = K.W, p = W.pip.position; S.faced = true; if (!cam || W.climb) return; const b = S.lines[0], m = b.kind === 'ladder' ? [b.x, b.z] : b[b.length >> 1], c = K.foot !== undefined && K.chests[0], t = c ? [m[0] * .66 + c[0] * .34, m[1] * .66 + c[1] * .34] : m; if (dist([p.x, p.z], t) < 1.5) return;
    const a = Math.atan2(t[0] - p.x, t[1] - p.z); W.pip.rotation.y = a; cam.yaw = a + Math.PI; W.swing = 0; W.openView = false; if (typeof VIEW !== 'undefined') VIEW.snap(W);
  }
  function showing(dt, cam) {
    const S = K.show, calm = typeof FX !== 'undefined' && FX.calm; S.t += dt; const planksAt = S.ink, end = S.end ||= Math.max(...K.built.filter(B => !B.up).map(B => B.t0 + B.last)), washAt = planksAt + end * .72, WASH = 2.2, done = S.first ? washAt + WASH + .5 : planksAt + end + .5;
    if (S.skip && S.t < done) { S.t = done; for (const B of K.built) { B.up = true; for (const p of B.pieces) p.done = false; B.set(1e6); } if (K.paper) unpaper(); }
    // the camera goes up to see it, and comes back
    S.k = clamp(S.t < done ? S.t / .8 : 1 - (S.t - done) / .8, 0, 1); S.cam.k = calm ? 0 : smooth(S.k); K.W.shotCam = S.cam.k > 0 ? S.cam : null;
    if (S.first && K.paper) { const p = K.paper, g = p.g; let dirty = false;
      if (S.t < planksAt + .1) { soak(g, clamp((S.t - .35) / (planksAt - .35), 0, 1)); dirty = true; }
      if (S.t > washAt) { const u = clamp((S.t - washAt) / WASH, 0, 1), r = .6 + u * u * 46; g.globalCompositeOperation = 'source-atop'; g.fillStyle = TEAL; blob(g, r + 1 + u * 1.5, 9); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; blob(g, r, 9); g.globalCompositeOperation = 'source-over'; dirty = true; if (!S.washed) { S.washed = true; SND_(K.bareWet ? 'splash' : 'room_done', { gain: K.bareWet ? 1 : .5 }); } if (u >= 1) unpaper(); }
      if (dirty && K && K.paper) K.paper.tex.needsUpdate = true; }
    S.tick -= dt; for (const B of K.built) { if (B.up) continue; const g = S.t - planksAt - B.t0; if (B.bounce && g > 0 && !B.popped) { B.popped = true; SND_('bounce'); const q = B.at(); FX.burst('poof', q.x, q.y + .5, q.z, { n: 9, power: 1.1 }); FX.burst(S.first ? 'ink' : 'dust', q.x, q.y + .2, q.z, { n: 9, power: 1.4 }); } if (B.set(g)) { B.up = true; continue; }
      const pace = B.pace || PACE; if (!B.bounce && g > FALL * .8 && g < B.len / pace + FALL && S.tick <= 0) { S.tick = .09; const q = B.at(clamp((g - FALL) * pace, 0, B.len)); SND_('clink', { rate: .7 + Math.random() * .25, gain: .5 }); if (typeof FX !== 'undefined') FX.burst(S.first ? 'ink' : 'dust', q.x, q.y + .1, q.z, { n: 4, power: .9 }); } }
    if (S.t >= done && !S.faced) face(cam);
    if (S.t >= done && !S.told) { S.told = true; SND_('map_pin'); if (S.first) HUD.say(K.key === K.W.id || S.lines.some(b => !b.kind || b.kind === 'gap') ? "It's real! Go and see what's out there." : "It's real! Go and see what's up there."); }
    if (S.t >= done && S.k <= 0) finish();
  }
  function finish() { const S = K.show; if (!S) return; for (const B of K.built) { B.up = true; for (const p of B.pieces) p.done = false; B.set(1e6); } if (K.paper) unpaper(); if (K.W.shotCam === S.cam) K.W.shotCam = null; K.show = null; HUD.hold('drawing', false); quiet(false); }

  /* ---------------- the map board: the sheet the player draws on ---------------- */
  let UI = null;
  const css = `
#drawMap{position:fixed;inset:0;z-index:19;display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:calc(12px + env(safe-area-inset-top)) 12px calc(14px + env(safe-area-inset-bottom));box-sizing:border-box;touch-action:none;user-select:none;-webkit-user-select:none;background:radial-gradient(120% 90% at 50% 40%,#f6ebcd 55%,#e2cc98 100%);color:#3b2716;font-family:Fredoka,ui-rounded,system-ui,sans-serif}
#drawMap.on{display:flex}#drawMap h2{margin:0;font:400 32px/1 'IM Fell English SC',Georgia,serif}#drawMap p{margin:0;min-height:44px;display:flex;align-items:center;justify-content:center;font-size:18px;line-height:1.2;text-align:center;color:#6b4a26;max-width:360px}#drawMap p.no{color:#a5331f;font-weight:600}
#drawMap canvas{display:block;touch-action:none;border-radius:4px;box-shadow:0 0 0 3px #7a5a33,0 5px 16px #3b271655;cursor:crosshair}
#drawMap .ink{display:flex;align-items:center;gap:10px;width:min(100%,384px)}#drawMap .ink span{font-size:17px;font-weight:600}#drawMap .ink div{flex:1;height:16px;border-radius:9px;background:#cdb581;box-shadow:inset 0 1px 3px #3b271677;overflow:hidden}#drawMap .ink i{display:block;height:100%;border-radius:9px;background:linear-gradient(#2f9c8c,#176058);transition:width .12s}
#drawMap .row{display:flex;gap:12px;width:min(100%,384px)}#drawMap .row button{flex:1}
#drawMap button{border:0;font-family:inherit}#drawMap button:disabled{opacity:.45}
@media (max-height:520px){#drawMap{flex-direction:row;gap:18px}#drawMap .side{width:210px}#drawMap .row{flex-direction:column}}
#drawMap .side{display:contents}@media (max-height:520px){#drawMap .side{display:flex;flex-direction:column;gap:9px;align-items:stretch}#drawMap h2{font-size:27px}#drawMap p{font-size:16px;min-height:40px}}`;
  const lakeside = () => K.key === K.W.id, HELP = () => K.help || 'Draw a bridge from land to land.', MORE = () => lakeside() ? 'Draw another bridge, or rub one out.' : 'Draw another, or rub one out.';
  // what a line became, and what is missing when it became nothing
  const MADE = { bridge: 'A bridge! Done makes it real.', gap: 'A bridge! Done makes it real.', ladder: 'A ladder! Done makes it real.', mushroom: 'A mushroom! Done makes it real.' };
  const SAY = { bank: 'A bridge needs land at both ends.', flat: 'No water or cliff there to cross.', cliff: 'No room for a ladder there.', steep: 'Too steep for a bridge.', ring: 'Close the circle to make a mushroom.', open: 'A mushroom needs flat, open ground.', big: 'Draw a smaller circle.', taken: 'Something is in the way there.', high: 'Draw the circle lower down.', get help() { return HELP(); } };
  const dryly = () => K.strokes.length ? (lakeside() ? 'Not enough ink left. Rub out a bridge first.' : 'Not enough ink left. Rub one out first.') : 'The ink ran out! Try a straighter line.';
  function mount() {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const el = document.createElement('div'); el.id = 'drawMap'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Draw on the map'); el.innerHTML = '<canvas></canvas><div class="side"><p></p><div class="ink"><span>Ink</span><div><i></i></div></div><div class="row"><button class="gBtn ghost" data-a="rub">Rub out</button><button class="gBtn pri" data-a="done">Done</button></div></div>'; document.body.appendChild(el);
    UI = { el, cv: el.querySelector('canvas'), p: el.querySelector('p'), bar: el.querySelector('i'), rub: el.querySelector('[data-a=rub]'), done: el.querySelector('[data-a=done]'), on: false, line: null, k: 1, base: null };
    const at = e => { const r = UI.cv.getBoundingClientRect(); return [K.box[0] + (e.clientX - r.left) / UI.k, K.box[1] + (e.clientY - r.top) / UI.k]; };
    UI.cv.addEventListener('pointerdown', e => { e.preventDefault(); if (UI.line) return; try { UI.cv.setPointerCapture(e.pointerId); } catch (x) { /* already lifted */ } UI.id = e.pointerId; UI.line = [at(e)]; UI.bad = null; UI.wet = 0; UI.dry = false; UI.idle = false; tell(HELP()); SND_('map_draw', { gain: .5 }); paint(); });
    UI.cv.addEventListener('pointermove', e => { if (!UI.line || e.pointerId !== UI.id || UI.dry) return; const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : []; for (const v of evs.length ? evs : [e]) { const r = at(v), q = [clamp(r[0], K.box[0] + .1, K.box[2] - .1), clamp(r[1], K.box[1] + .1, K.box[3] - .1)], l = UI.line[UI.line.length - 1], d = dist(q, l); if (d < .25) continue; if (wetAt(...q) || wetAt(...l)) { if (inkOf(K.strokes) + UI.wet + d > K.ink) { UI.dry = true; tell(dryly(), true); break; } UI.wet += d; } UI.line.push(q); } paint(); });
    const up = e => { if (!UI.line || e.pointerId !== UI.id) return; const line = UI.line, dry = UI.dry; UI.line = null; UI.wet = 0; if (e.type === 'pointercancel') { paint(); return; } const r = read(line); let b = r.pieces;
      const poor = dry || b.length > 0 && inkOf(K.strokes) + inkOf([b]) > K.ink + .5; if (poor) b = [];
      if (b.length) { for (const q of b) q.raw = line; K.strokes.push(b); tell(MADE[b[b.length - 1].kind || 'bridge']); SND_('map_pin', { gain: .7 }); } else { const no = poor || !!SAY[r.why]; if (no) UI.bad = line; tell(poor ? dryly() : SAY[r.why] || HELP(), no); if (no) SND_('squash', { gain: .5 }); } paint(); };   // (a line that failed stays in red until the next touch)
    UI.cv.addEventListener('pointerup', up); UI.cv.addEventListener('pointercancel', up);
    // (a button works as the finger lifts from it, or by the keyboard)
    const tap = (b, f) => { b.addEventListener('pointerdown', () => { UI.press = b; }); b.addEventListener('pointerup', e => { e.preventDefault(); const mine = UI.press === b; UI.press = null; if (mine && !b.disabled && b.contains(document.elementFromPoint(e.clientX, e.clientY))) f(); }); b.addEventListener('click', e => { if (e.detail === 0) f(); }); };
    UI.takeBack = () => { UI.bad = null; if (K.strokes.pop()) { SND_('map_draw', { rate: 1.3 }); tell(HELP()); paint(); } }; tap(UI.rub, UI.takeBack); tap(UI.done, () => shut());
    document.addEventListener('keydown', e => { if (!UI.on) return; e.stopPropagation(); if (e.repeat || e.timeStamp <= UI.t0) return; if (e.key === 'Escape' || e.key === 'Enter') { e.preventDefault(); shut(); } else if (e.key === 'Backspace' || (e.key === 'z' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); UI.takeBack(); } }, true);
    addEventListener('resize', () => { if (!UI.on) return; if (UI.line) { UI.line = null; UI.wet = 0; UI.dry = false; tell(HELP()); } fit(); paint(); });   // (the phone turned: a line half drawn is let go, for the sheet has moved under the finger)
  }
  function tell(t, no) { UI.p.textContent = t; UI.p.classList.toggle('no', !!no); }
  function fit() { const w = K.box[2] - K.box[0], h = K.box[3] - K.box[1], low = innerHeight <= 520, W_ = low ? innerWidth - 270 : Math.min(innerWidth - 24, 760), H_ = low ? innerHeight - 30 : innerHeight - 250, k = Math.min(W_ / w, H_ / h), d = Math.min(3, devicePixelRatio || 1);
    UI.k = k; UI.d = d; UI.cv.width = Math.round(w * k * d); UI.cv.height = Math.round(h * k * d); UI.cv.style.width = w * k + 'px'; UI.cv.style.height = h * k + 'px'; UI.base = null; }
  // the sheet under the ink: the land in soft washes with an inked shore, the cliffs in pen strokes that run
  // downhill, as old maps have them, high ground paler; the bare paper, a red cross where a chest is
  function sheet() {
    const [x0, z0, x1, z1] = K.box, k = UI.k * UI.d, { L } = K, c = document.createElement('canvas'); c.width = UI.cv.width; c.height = UI.cv.height; const g = c.getContext('2d'); doodles(g, k, rnd(4242), K.box, !K.bareWet);
    // the land: its squares softened and cut at half, so the coast is a pen's line and not a staircase
    const w = x1 - x0, h = z1 - z0, W_ = c.width, H_ = c.height, soft = f => { const q = document.createElement('canvas'); q.width = w + 2; q.height = h + 2; const o = q.getContext('2d'), d = o.createImageData(w + 2, h + 2); for (let j = 0; j < h + 2; j++) for (let i = 0; i < w + 2; i++) { let n = 0; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) n += f(clamp(x0 + i - 1 + a, 0, L.W - 1), clamp(z0 + j - 1 + b, 0, L.D - 1)) ? (a || b ? 1 : 2) : 0; d.data[(j * (w + 2) + i) * 4 + 3] = n * 25.5; } o.putImageData(d, 0, 0);
      const t = document.createElement('canvas'); t.width = W_; t.height = H_; const u = t.getContext('2d', { willReadFrequently: true }); u.imageSmoothingEnabled = true; u.imageSmoothingQuality = 'high'; u.drawImage(q, -k, -k, (w + 2) * k, (h + 2) * k); return u.getImageData(0, 0, W_, H_).data; };
    const top = K.max ?? K.y + 6, at = (x, z) => z * L.W + x, dry = i => !L.WET[i] || (K.on && L.DECK[i] === 1), bare = i => !!K.paper && K.bare[i] === 1, land = soft((x, z) => dry(at(x, z))), high = soft((x, z) => dry(at(x, z)) && L.WALK[at(x, z)] > top), blank = soft((x, z) => bare(at(x, z)) && dry(at(x, z))), road = soft((x, z) => dry(at(x, z)) && (L.KD[at(x, z)] === LAND.KIND.sand || (K.on && L.DECK[at(x, z)] === 1)) && L.WALK[at(x, z)] <= top), creek = soft((x, z) => L.WET[at(x, z)] && !bare(at(x, z))), px = g.getImageData(0, 0, W_, H_), D = px.data, edge = Math.max(1, Math.round(.13 * k));
    const LAND_ = K.wash ? [1, 1.05, .96].map(m => K.wash.map(c => c * m)) : [[170, 190, 106], [180, 198, 116], [163, 183, 99]], CLIFF = [185, 143, 104], WATER = [156, 198, 190], PEN = [74, 48, 24], ROAD = [222, 200, 146], FADE = [226, 208, 158], low = K.y;
    for (let j = 0; j < H_; j++) for (let i = 0; i < W_; i++) { const n = (j * W_ + i) * 4, on = land[n + 3] > 127; let col = null; if (on) { if (blank[n + 3] <= 127) { const T = LAND_[(Math.floor(i / k / 1.7 + Math.sin(j / k * .9) * .6) * 7 + Math.floor(j / k / 1.7) * 13) % 3], q = at(clamp(Math.floor(x0 + i / k), 0, L.W - 1), clamp(Math.floor(z0 + j / k), 0, L.D - 1)), up = K.on && L.WALK[q] < 90 ? clamp((L.WALK[q] - low) / 9, 0, 1) * .8 : 0, B = road[n + 3] > 127 ? ROAD : T; col = high[n + 3] > 127 ? CLIFF : up ? [0, 1, 2].map(c => B[c] + (FADE[c] - B[c]) * up) : B; } } else if (creek[n + 3] > 127) col = WATER;
      if (i >= edge && j >= edge && i < W_ - edge && j < H_ - edge && (land[n + 3 - edge * 4] > 127) !== (land[n + 3 + edge * 4] > 127) || j >= edge && j < H_ - edge && (land[n + 3 - edge * W_ * 4] > 127) !== (land[n + 3 + edge * W_ * 4] > 127)) col = PEN; if (col) { D[n] = col[0]; D[n + 1] = col[1]; D[n + 2] = col[2]; } }
    g.putImageData(px, 0, 0); cliffs(g, k);
    K.chests.forEach(([x, z], n) => { const got = has('draw.' + K.key + '.chest.' + n), X = (x - x0) * k, Z = (z - z0) * k, s = 1.15 * k; g.strokeStyle = got ? '#8a7a58' : '#b3261a'; g.lineWidth = .55 * k; g.beginPath(); g.moveTo(X - s, Z - s); g.lineTo(X + s, Z + s); g.moveTo(X + s, Z - s * .9); g.lineTo(X - s, Z + s); g.stroke(); });
    const p = K.W.pip.position; if (p.x > x0 && p.x < x1 && p.z > z0 && p.z < z1) { const X = (p.x - x0) * k, Z = (p.z - z0) * k; g.fillStyle = '#fff6df'; g.beginPath(); g.arc(X, Z, 1.25 * k, 0, 7); g.fill(); g.fillStyle = '#e0702a'; g.beginPath(); g.moveTo(X - .95 * k, Z - .95 * k); g.lineTo(X - .35 * k, Z - .5 * k); g.lineTo(X + .35 * k, Z - .5 * k); g.lineTo(X + .95 * k, Z - .95 * k); g.lineTo(X + .75 * k, Z + .2 * k); g.lineTo(X, Z + .95 * k); g.lineTo(X - .75 * k, Z + .2 * k); g.closePath(); g.fill(); }
    return c;
  }
  // the cliffs: a pen line along every brink, its corners eased, and strokes from it down the fall, longer for a deeper drop
  function cliffs(g, k) {
    const { L } = K, [x0, z0, x1, z1] = K.box, H = (x, z) => { const i = cell(x + .5, z + .5); return i < 0 ? 0 : L.WALK[i] >= 90 || (L.WET[i] && L.DECK[i]) ? L.G[i] : L.WALK[i]; }, wetC = (x, z) => { const i = cell(x + .5, z + .5); return i >= 0 && L.WET[i]; }, r = rnd(311), X = x => (x - x0) * k, Z = z => (z - z0) * k, step = K.on ? CLIFF : 1e9, ends = new Map(), mids = [];
    for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) for (const [a, b] of [[1, 0], [0, 1]]) { const p = H(x, z), q = H(x + a, z + b), d = Math.abs(p - q); if (d < step || (d < 2.6 && (wetC(x, z) || wetC(x + a, z + b)))) continue; const s = p > q ? 1 : -1, m = { x: x + (a ? 1 : .5), z: z + (b ? 1 : .5), nx: a * s, nz: b * s, d }; mids.push(m); for (const e of a ? [[x + 1, z], [x + 1, z + 1]] : [[x, z + 1], [x + 1, z + 1]]) { const c = e.join(); (ends.get(c) || ends.set(c, []).get(c)).push(m); } }
    if (!mids.length) return; g.strokeStyle = g.fillStyle = INK; g.lineCap = g.lineJoin = 'round';
    // the way the ground falls round each piece of brink, so the strokes fan out at the corners
    for (const m of mids) { let a = 0, b = 0; for (const o of mids) if (Math.hypot(o.x - m.x, o.z - m.z) < 1.8) { a += o.nx; b += o.nz; } const l = Math.hypot(a, b) || 1; m.ax = l > .5 ? a / l : m.nx; m.az = l > .5 ? b / l : m.nz; }
    for (const m of mids) for (let j = -1; j <= 1; j++) { const tx = m.nz ? 1 : 0, u = j * .33 + (r() - .5) * .1, x = m.x + tx * u, z = m.z + (1 - tx) * u, len = (j ? .75 : 1) * Math.min(1.7, .45 + m.d * .13) * (.85 + r() * .3), w = .1 + Math.min(.05, m.d * .006); g.globalAlpha = .82; g.beginPath(); g.moveTo(X(x - m.az * w), Z(z + m.ax * w)); g.lineTo(X(x + m.az * w), Z(z - m.ax * w)); g.lineTo(X(x + m.ax * len), Z(z + m.az * len)); g.closePath(); g.fill(); }
    g.globalAlpha = 1; g.lineWidth = Math.max(1.5, .2 * k); g.beginPath(); for (const [c, l] of ends) { const [a, b] = c.split(',').map(Number); if (l.length === 2) { g.moveTo(X(l[0].x), Z(l[0].z)); g.quadraticCurveTo(X(a), Z(b), X(l[1].x), Z(l[1].z)); } else for (const m of l) { g.moveTo(X(m.x), Z(m.z)); g.lineTo(X(a), Z(b)); } } g.stroke();
  }
  // what stands on the sheet: a bridge from above, a ladder laid on its cliff, a mushroom as a child would draw it
  function symbol(g, k, b, X) {
    if (b.kind === 'ladder') { const [x, z] = X([b.x, b.z]), a = 1.05 * k, len = 2.1 * k; g.save(); g.translate(x, z); g.rotate(Math.atan2(-b.nx, b.nz)); g.beginPath(); for (const s of [-1, 1]) { g.moveTo(s * a, -len); g.lineTo(s * a, len); } for (let i = -2; i <= 2; i++) { g.moveTo(-a, i * .8 * k); g.lineTo(a, i * .8 * k); } g.strokeStyle = INK; g.lineWidth = .85 * k; g.stroke(); g.strokeStyle = '#e3a558'; g.lineWidth = .42 * k; g.stroke(); g.restore(); return; }
    const [x, z] = X(b[0]), s = (.8 + b.r * .28) * k; g.save(); g.translate(x, z); g.scale(s, s); g.strokeStyle = INK; g.lineWidth = .2; g.lineJoin = 'round'; g.fillStyle = '#fff1d6'; g.beginPath(); g.moveTo(-.38, 0); g.quadraticCurveTo(-.3, .7, -.55, 1.05); g.lineTo(.55, 1.05); g.quadraticCurveTo(.3, .7, .38, 0); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#d8452e'; g.beginPath(); g.moveTo(-1.35, .12); g.bezierCurveTo(-1.35, -1.75, 1.35, -1.75, 1.35, .12); g.quadraticCurveTo(0, .5, -1.35, .12); g.closePath(); g.fill(); g.stroke(); g.fillStyle = '#fff1d6'; for (const [a, c, r] of [[-.62, -.38, .22], [.1, -.78, .25], [.7, -.3, .19]]) { g.beginPath(); g.arc(a, c, r, 0, 7); g.fill(); } g.restore();
  }
  // a sheet nobody has drawn on: a pale finger shows a line that would do, one after another, until the player's own touches it
  let ghostOn = false;
  function ghost(t) {
    if (!UI.on || !UI.idle || !K.ghost) { ghostOn = false; return; } requestAnimationFrame(ghost); if (UI.gt === undefined) UI.gt = t; const calm = typeof FX !== 'undefined' && FX.calm, T = (t - UI.gt) / 1000, n = K.ghost.length, i = Math.floor(T / 3.2) % n, u = calm ? 1 : clamp((T % 3.2 - .4) / 1.7, 0, 1), fade = calm ? 1 : clamp((3.1 - T % 3.2) / .5, 0, 1); if (calm && UI.calmN === i) return; UI.calmN = i; paint(); if (!u) return;
    const g = UI.cv.getContext('2d'), k = UI.k * UI.d, p = every(K.ghost[i], .3), m = Math.max(1, Math.floor((p.length - 1) * smooth(u))), X = q => [(q[0] - K.box[0]) * k, (q[1] - K.box[1]) * k]; g.globalAlpha = .62 * fade; g.strokeStyle = TEAL; g.lineCap = 'round'; g.lineWidth = Math.max(4 * UI.d, .55 * k); g.setLineDash([1 * k, 1.1 * k]); g.beginPath(); for (let j = 0; j <= m; j++) if (j) g.lineTo(...X(p[j])); else g.moveTo(...X(p[j])); g.stroke(); g.setLineDash([]);
    if (!calm) { const [x, z] = X(p[m]); g.fillStyle = '#fff6df'; g.strokeStyle = INK; g.lineWidth = 1.6 * UI.d; g.globalAlpha = .9 * fade; g.beginPath(); g.arc(x, z, 11 * UI.d, 0, 7); g.fill(); g.stroke(); } g.globalAlpha = 1;
  }
  function paint() {
    if (!UI.on) return; const g = UI.cv.getContext('2d'), k = UI.k * UI.d, [x0, z0] = K.box, X = q => [(q[0] - x0) * k, (q[1] - z0) * k]; UI.base ||= sheet(); g.drawImage(UI.base, 0, 0); g.lineCap = g.lineJoin = 'round';
    for (const b of K.strokes.flat()) { if (b.kind === 'ladder' || b.kind === 'mushroom') { symbol(g, k, b, X); continue; } const go = (w, c) => { g.strokeStyle = c; g.lineWidth = w * k; g.beginPath(); b.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); }; go(3.3, INK); go(2.7, '#d99b52'); g.strokeStyle = INK; g.lineWidth = .16 * k; g.beginPath(); for (let i = 1; i < b.length; i++) { const [ax, az] = b[i - 1], [bx, bz] = b[i], d = dist(b[i - 1], b[i]) || 1, nx = -(bz - az) / d * 1.35, nz = (bx - ax) / d * 1.35; g.moveTo(...X([bx + nx, bz + nz])); g.lineTo(...X([bx - nx, bz - nz])); } g.stroke(); }
    if (UI.bad) { g.strokeStyle = '#b3261a'; g.lineWidth = Math.max(4 * UI.d, .6 * k); g.setLineDash([1.6 * k, 1.3 * k]); g.beginPath(); UI.bad.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); g.setLineDash([]); }
    if (UI.line) { g.strokeStyle = TEAL; g.lineWidth = Math.max(5 * UI.d, .8 * k); g.beginPath(); UI.line.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); const e = X(UI.line[UI.line.length - 1]); g.fillStyle = TEAL; g.beginPath(); g.arc(...e, Math.max(5 * UI.d, .7 * k), 0, 7); g.fill(); }
    const left = clamp(1 - (inkOf(K.strokes) + (UI.wet || 0)) / K.ink, 0, 1); UI.bar.style.width = (left * 100).toFixed(1) + '%'; UI.rub.disabled = !K.strokes.length;
  }
  function openMap() {
    if (!K || !K.awake || busy() || (UI && UI.on) || HUD.busy() || K.W.air) return false; if (!UI) mount(); K.was = pack(K.strokes); UI.on = true; UI.t0 = performance.now(); UI.press = UI.bad = null; UI.line = null; UI.wet = 0; UI.el.classList.add('on'); HUD.hold('draw', true); SND_('map_open'); fit(); tell(!K.strokes.length ? HELP() : K.ink - inkOf(K.strokes) > 12 && K.chests.some((c, n) => !has('draw.' + K.key + '.chest.' + n)) ? MORE() : 'Rub out to try another way.'); paint(); UI.idle = !!K.paper && !K.strokes.length; UI.gt = UI.calmN = undefined; if (UI.idle && K.ghost && !ghostOn) { ghostOn = true; requestAnimationFrame(ghost); } return true;
  }
  function shut() {
    if (!UI || !UI.on) return; UI.on = false; UI.line = null; UI.base = null; UI.el.classList.remove('on'); HUD.hold('draw', false); const now = pack(K.strokes); if (now === K.was) return; if (typeof J !== 'undefined') { J.put('draw.' + K.key, now); J.flush(); }
    if (K.strokes.length) start(); else { floor(); clear(); }
  }
  if (typeof window !== 'undefined') window.DRAW_TEST = { get K() { return K; }, set K(k) { K = k; }, get all() { return all; }, floor, raise, pack: s => pack(s), unpack: t => unpack(t), heights: b => heights(b), tops: b => K.tops.get(b), get ui() { return UI; }, plan, read, open: openMap, shut, ink: () => K && inkOf(K.strokes) };
  const loop = (x, z, r) => Array.from({ length: 21 }, (_, i) => [x + Math.sin(i / 20 * 6.2832) * r, z + Math.cos(i / 20 * 6.2832) * r]);   // a circle for a ghost
  return { lake, patch, loop, fill, tick, blank: id => all.some(k => k.key === id && !!k.paper) };
})();
