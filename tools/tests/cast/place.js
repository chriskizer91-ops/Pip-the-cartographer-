/* Is everything new where it should be? For every level: no new squares Pip can't get back from, the way through never blocked,
   every chest and person on ground he can reach, and Pip walked through the cove's gateway with the real stick.
     node tools/tests/cast/place.js <dist> */
const K = require('../../shots/kit.js');
const OLD = { 'index.html': 1721, 'conch-cove.html': 6, 'conch-cove-1.html': 2, 'mirrormere.html': 26, 'amberfall.html': 0, 'lantern-deep.html': 0 };   // trap squares before any of this was placed (Windmill Rise: 1634, and the 87 of the two islets a drawn bridge leads to; Mirrormere: 0, and the 26 of the islet in the south-east lake, which only a drawn bridge or a sky dash leads to and from)
(async () => { const dist = process.argv[2], s = await K.serve(dist); let bad = 0;
  for (const page of Object.keys(OLD)) { const g = await K.open(s, page + '?flags=met.europa#play'); await g.run(5);
    const r = await g.eval(`(() => { const V = LEVEL_TEST.LEVEL, W = LEVEL_TEST.game.world, w = V.W, at = (x, z) => Math.floor(z) * w + Math.floor(x), S = W.start, out = { traps: V.trapPatches().reduce((a, p) => a + p.squares, 0), route: 0, things: [] }, C = V.L && V.L.ruins, R = V.ROUTE.filter(p => Array.isArray(p) && typeof p[0] === 'number');
      for (let i = 0; i + 1 < V.ROUTE.length; i++) { const a = V.ROUTE[i], b = V.ROUTE[i + 1]; if (!Array.isArray(a) || !Array.isArray(b) || typeof a[0] !== 'number' || typeof b[0] !== 'number') continue; const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1])); for (let k = 0; k <= n; k++) if (V.WALK[at(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)] > 200) out.route++; }
      const off = (x, z) => { let d = 1e9; for (let i = 0; i + 1 < R.length; i++) d = Math.min(d, LEVEL_TEST.LAND.segT(x, z, R[i], R[i + 1])[1]); return +d.toFixed(1); };
      const look = (n, x, z) => { const i = at(x, z); out.things.push([n, x, z, V.WALK[i] > 200 ? 'IN A WALL' : V.WET[i] && V.WALK[i] === V.G[i] ? 'IN WATER' : V.BACK[i] ? 'ok' : 'CUT OFF', off(x, z)]); };
      W.npcs.filter(n => /callisto|europa/.test(n.id)).forEach(n => look(n.id, n.m.position.x, n.m.position.z)); const walk = W.chests.filter(c => !c.flag), c = walk[walk.length - 1];   // (not the glide-only ones: tools/tests/play/skystones.js has those)
      if (c) look('new chest', c.m.position.x, c.m.position.z); return out; })()`);
    const ok = r.traps <= OLD[page] && !r.things.some(t => t[3] !== 'ok'); if (!ok) bad++; console.log(ok ? 'ok ' : 'BAD', page, 'trap squares', r.traps, '(before: ' + OLD[page] + ')', 'route squares shut', r.route, JSON.stringify(r.things), g.errs.join('|').slice(0, 200));
    if (page === 'conch-cove-1.html') { await g.eval("{ const W = LEVEL_TEST.game.world, p = W.pip; W.foes.length = 0; p.position.set(60, 0, 218.6); W.py = W.surfAt(60, 218.6); W.camPos.copy(p.position); LEVEL_TEST.game.cam.yaw = 0; window.K0 = 0; window.P0 = [[70.5, 214], [70.5, 206], [70.5, 194], [60, 187.8]]; }");
      await g.run(900, "{ const p = W.pip.position, t = P0[K0]; if (t) { const dx = t[0] - p.x, dz = t[1] - p.z, l = Math.hypot(dx, dz); G.setStick(dx / l, -dz / l); if (l < .8) K0++; } else G.setStick(0, 0); }"); const k = await g.eval('K0'); console.log(k === 4 ? 'ok ' : 'BAD', 'walked through the gateway and up the ramp:', k, 'of 4 points'); if (k !== 4) bad++; }
    await g.close(); }
  await s.close(); process.exit(bad ? 1 : 0); })();
