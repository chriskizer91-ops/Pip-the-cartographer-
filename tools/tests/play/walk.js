/* A robot thumb walks every level's own route with the stick, turning with the camera as a player does, and jumps when a
   ledge stops it. It watches the camera on the way: does it ever jump, shake or spin; and Pip: does he get stuck, fall in, stutter.
     node tools/tests/play/walk.js <built game folder> [page,page] [seconds]        one line per level */
const K = require('../../shots/kit.js');
const PAGES = (process.argv[3] || 'conch-cove,index,conch-cove-1,mirrormere,amberfall,lantern-deep').split(','), SEC = +process.argv[4] || 150;
(async () => { const s = await K.serve(process.argv[2]); let bad = 0;
  const one = async page => { const g = await K.open(s, page + '.html?flags=item.spyglass#play', { size: process.env.SIZE || 'phone' }); await g.run(3);
    const r = JSON.parse(await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, V = LEVEL_TEST.LEVEL, p = W.pip.position, V3 = p.constructor; window.__noRender = true; for (const f of W.foes) f.m.visible = false; W.exits = [];
      const R = (V.ROUTE || []).filter(q => Array.isArray(q) && typeof q[0] === 'number'), out = { way: R.length, got: 1, jumps: 0, pops: 0, camPop: [], shake: 0, turn: 0, stuck: [], dist: 0, skip: 0, steps: 0 }; if (R.length < 2) return JSON.stringify(out);
      p.set(R[0][0], 0, R[0][1]); W.py = W.surfAt(R[0][0], R[0][1]); W.camPos.copy(p).setY(W.py); G.resetCam(); let k = 1, still = 0, lost = 0, was = null, popping = false; const c0 = new V3(), rel = new V3(), r0 = new V3(), d0 = new V3(), d1 = new V3(); let seen = 0;
      for (let i = 0; i < ${SEC} * 60 && k < R.length; i++) { const dx = R[k][0] - p.x, dz = R[k][1] - p.z, L = Math.hypot(dx, dz); if (L < 1.6) { k++; still = lost = 0; out.got = k; continue; }
        const wx = dx / L, wz = dz / L, a = G.cam.yaw, m = L < 4 ? .7 : 1; G.setStick((Math.cos(a) * wx - Math.sin(a) * wz) * m, (-Math.sin(a) * wx - Math.cos(a) * wz) * m);
        const ox = p.x, oz = p.z, oy = W.py; __frame(); W.hearts = W.maxHearts; const mv = Math.hypot(p.x - ox, p.z - oz); out.dist += mv; if (Math.abs(W.py - oy) > .32 && !W.air && !W.pop) out.steps++;
        const pop = !!W.pop; if (pop && !popping) out.pops++; popping = pop; if (pop) seen = 0;
        // the camera against Pip: how it moved this frame, and whether that changed direction sharply
        rel.copy(G.camera.position).sub(W.camPos); if (seen > 1) { d1.copy(rel).sub(r0); const j = d1.length(); if (j > .7) out.camPop.push([+p.x.toFixed(0), +p.z.toFixed(0), +j.toFixed(2)]); if (d1.dot(d0) < -.0004 && j > .03) out.shake++; d0.copy(d1); } r0.copy(rel); seen++;
        still = mv < .015 ? still + 1 : 0; if (still === 12 || still === 40) { G.jump(); out.jumps++; } if (still === 24 || still === 52) G.jump(); lost++; if (still > 110 || lost > 900) { out.stuck.push([k, R[k][0], R[k][1], 'at ' + p.x.toFixed(1) + ',' + p.z.toFixed(1)]); p.set(R[k][0], 0, R[k][1]); W.py = W.surfAt(p.x, p.z); W.air = false; W.camPos.copy(p).setY(W.py); if (W.eye) W.eye.snap = true; seen = 0; k++; still = lost = 0; out.skip++; } }
      G.setStick(0, 0); return JSON.stringify(out); })()`));
    const ok = !r.camPop.length && r.skip <= 2; if (!ok) bad++;
    console.log((ok ? 'ok    ' : 'FAIL  ') + `${page}: ${r.got} of ${r.way} waypoints, ${Math.round(r.dist)} m; camera jumps ${r.camPop.length}, shakes ${r.shake}; hops ${r.jumps}, blinks back ${r.pops}, sudden steps ${r.steps}, given up ${r.skip}` + (r.camPop.length ? ' jumps at ' + JSON.stringify(r.camPop.slice(0, 5)) : '') + (r.stuck.length ? ' stuck ' + JSON.stringify(r.stuck.slice(0, 5)) : ''));
    if (g.errs.length) { bad++; console.log('FAIL  console ' + g.errs.join(' | ').slice(0, 300)); } await g.close(); };
  const q = PAGES.slice(); await Promise.all([0, 1, 2].map(async () => { while (q.length) await one(q.shift()); })); await s.close(); process.exit(bad ? 1 : 0); })();
