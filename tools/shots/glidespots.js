/* Finds the places only the sky dash (or the feather) reaches: node tools/shots/glidespots.js <built game> [page...]
   Reached: every square Pip gets to with steps, one or two jumps (5.4 m up), running double jumps (11 m) and drops.
   Glide-only: a flat patch he can't get to that way, but can by double-jumping somewhere he can stand and flying level. */
const K = require('./kit.js');
(async () => { const s = await K.serve(process.argv[2]), pages = process.argv.slice(3).length ? process.argv.slice(3) : ['conch-cove', 'index', 'conch-cove-1', 'mirrormere', 'amberfall', 'lantern-deep'];
  for (const p of pages) { const g = await K.open(s, p + '.html?flags=#play', { size: 'laptop' });
    const r = await g.eval(`(() => { const V = LEVEL_TEST.LEVEL, w = V.W, d = V.D, N = w * d, H = Float32Array.from(V.WALK), wet = V.WET, D = V.L.DECK, st = V.START, ok = i => H[i] < 98 && (!wet[i] || D[i]), I = (x, z) => z * w + x;
      const R = new Uint8Array(N), FROM = new Int32Array(N).fill(-1), q = [I(Math.floor(st.x), Math.floor(st.z))]; R[q[0]] = 1; const ups = (V.L.lifts || []);
      const hop = []; for (let k = 0; k < 24; k++) { const a = k / 24 * 6.2832; hop.push([Math.cos(a), Math.sin(a)]); }
      for (let h = 0; h < q.length; h++) { const i = q[h], x = i % w, z = (i - x) / w, y = H[i], add = j => { if (!R[j] && ok(j)) { R[j] = 1; FROM[j] = i; q.push(j); } };
        for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1]]) { const X = x + a, Z = z + b; if (X < 0 || Z < 0 || X >= w || Z >= d) continue; const j = I(X, Z); if (H[j] <= y + 5.4) add(j); }
        if ((x + z) % 2 === 0) for (const [a, b] of hop) for (let t = 2; t <= 11; t++) { const X = Math.round(x + a * t), Z = Math.round(z + b * t); if (X < 0 || Z < 0 || X >= w || Z >= d) break; const j = I(X, Z), top = y + 5.4 - Math.max(0, t - 6) * .9; if (H[j] > top) break; add(j); }
        for (const lf of ups) if (x >= lf.x0 - 1 && x <= lf.x1 && z >= lf.z0 - 1 && z <= lf.z1) for (let Z = lf.z0 - 2; Z <= lf.z1 + 1; Z++) for (let X = lf.x0 - 2; X <= lf.x1 + 1; X++) if (X >= 0 && Z >= 0 && X < w && Z < d && Math.abs(H[I(X, Z)] - lf.high) < .7) add(I(X, Z)); }
      const inside = (x, z) => x > 2 && z > 2 && x < w - 3 && z < d - 3, seen = new Uint8Array(N), out = [];
      for (let z = 3; z < d - 3; z++) for (let x = 3; x < w - 3; x++) { const i = I(x, z); if (seen[i] || R[i] || !ok(i)) continue;
        const pt = [i]; seen[i] = 1; for (let h = 0; h < pt.length; h++) { const c = pt[h], X = c % w, Z = (c - X) / w; for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1]]) { const X2 = X + a, Z2 = Z + b; if (!inside(X2, Z2)) continue; const j = I(X2, Z2); if (!seen[j] && !R[j] && ok(j) && Math.abs(H[j] - H[c]) < .7) { seen[j] = 1; pt.push(j); } } }
        // the roomiest square of the patch
        let best = null; for (const c of pt) { const X = c % w, Z = (c - X) / w; let m = 0; for (let r = 1; r < 5; r++) { let fine = true; for (let b = -r; b <= r && fine; b++) for (let a = -r; a <= r; a++) { const j = I(X + a, Z + b); if (!inside(X + a, Z + b) || R[j] || !ok(j) || Math.abs(H[j] - H[c]) > .7) { fine = false; break; } } if (!fine) break; m = r; } if (!best || m > best[0]) best = [m, X, Z]; }
        if (best[0] < 1) continue; const [m, X, Z] = best, y = H[I(X, Z)];
        // fly backwards from it: over anything no higher than it, to somewhere he can stand and double-jump that high
        const dist = new Int32Array(N).fill(-1), fq = [I(X, Z)]; dist[fq[0]] = 0; let from = null; for (let h = 0; h < fq.length && !from; h++) { const c = fq[h], a0 = c % w, b0 = (c - a0) / w; if (R[c] && H[c] + 5.2 >= y) { from = [a0, b0, H[c], dist[c]]; break; }
          for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]) { const X2 = a0 + a, Z2 = b0 + b; if (X2 < 0 || Z2 < 0 || X2 >= w || Z2 >= d) continue; const j = I(X2, Z2); if (dist[j] < 0 && H[j] <= y + .2) { dist[j] = dist[c] + 1; fq.push(j); } } }
        if (from) out.push({ at: [X, Z], high: +y.toFixed(1), room: m, squares: pt.length, trap: V.TRAP[I(X, Z)], from: from.map(v => +v.toFixed(1)) }); }
      const id = LEVEL_TEST.game.world.id, takes = (window.GLIDE_TEST ? GLIDE_TEST.SPOTS[id] : []).map(q => q.at + ' from ' + q.from + ': take-off ' + (R[I(q.from[0], q.from[1])] ? 'reached' : 'NOT REACHED') + ', top ' + (R[I(q.at[0], q.at[1])] ? 'REACHED BY JUMPING from ' + (() => { let j = I(q.at[0], q.at[1]), y = H[j]; const o = []; for (let k = 0; k < 40 && j >= 0; k++) { if (o.length < 5 && (!o.length || Math.abs(H[j] - o[o.length - 1][2]) > .8)) o.push([j % w, Math.floor(j / w), +H[j].toFixed(1)]); j = FROM[j]; } return JSON.stringify(o); })() : 'glide only'));
      let n = 0; for (let i = 0; i < N; i++) n += R[i]; out.sort((a, b) => b.room - a.room || b.squares - a.squares); return { size: [w, d], reached: n, traps: V.TRAP.reduce((a, b) => a + b, 0), spots: out.slice(0, 16), takes }; })()`);
    console.log(p, r.size.join('x'), 'reached', r.reached, 'no-way-back squares', r.traps); for (const t of r.takes) console.log('    stone', t); for (const o of r.spots) console.log('   ', JSON.stringify(o)); await g.close(); }
  await s.close(); })();
