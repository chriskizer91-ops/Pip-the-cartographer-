/* What each level costs the phone's thinking: milliseconds of game logic a frame (nothing drawn) while Pip runs a square with
   foes about, the slowest one in a hundred, and the parts that take longest. With WARM=1 it also checks the warm-up: after the
   loading sheet, does a fight, a talk, a find, an item and the shop ever make the graphics build another shader?
     node tools/tests/play/speed.js <built game folder> [page,page]        one line per level */
const K = require('../../shots/kit.js');
const PAGES = (process.argv[3] || 'conch-cove,index,conch-cove-1,mirrormere,amberfall,lantern-deep').split(','), WARM = !!process.env.WARM;
(async () => { const s = await K.serve(process.argv[2]); let bad = 0;
  for (const page of PAGES) { const g = await K.open(s, `${page}.html?${WARM ? 'warm&' : ''}flags=item.spyglass,item.thistle_shield,item.ember_acorn,item.glowcap_lantern,item.gale_feather,item.star_compass#play`, { size: 'phone', dpr: 1 }); await g.run(30);
    if (!WARM) { const cd = await g.pg.context().newCDPSession(g.pg); await cd.send('Profiler.enable'); await cd.send('Profiler.start');
      const r = await g.eval(`(() => { const G = LEVEL_TEST.game, t = []; window.__noRender = true; for (let i = 0; i < 900; i++) { const a = Math.floor(i / 120) * 1.57; G.setStick(Math.sin(a), Math.cos(a)); if (i % 200 === 100) G.jump(); if (i % 150 === 50) G.attack(); const x = performance.now(); __frame(); t.push(performance.now() - x); } G.setStick(0, 0); t.sort((a, b) => a - b); let n = 0; G.scene.traverse(() => n++); return { avg: t.reduce((a, b) => a + b) / t.length, mid: t[450], p99: t[891], n }; })()`);
      const { profile } = await cd.send('Profiler.stop'), id = {}, own = {}; profile.nodes.forEach(n => { id[n.id] = n; }); profile.samples.forEach((q, i) => { const c = id[q].callFrame, k = c.functionName || '(small one)'; own[k] = (own[k] || 0) + profile.timeDeltas[i] / 900000; });
      const ok = r.mid < 3; if (!ok) bad++; console.log((ok ? 'ok    ' : 'FAIL  ') + `${page}: ${r.mid.toFixed(2)} ms a frame, ${r.p99.toFixed(1)} at the slowest hundredth, ${r.n} parts; most: ` + Object.entries(own).filter(([k]) => !/^\((program|idle|root)/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, 7).map(([k, v]) => k + ' ' + v.toFixed(2)).join(', ')); }
    else { const n0 = await g.eval('LEVEL_TEST.game.renderer.info.programs.map(p => p.name + p.id)');
      const t = await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, H = LEVEL_TEST.HUD, C = G.combat; let worst = 0; const go = (n, f) => { for (let i = 0; i < n; i++) { f && f(i); __frame(); } }; const f = W.foes.find(f => f.m.visible && f.D && !f.D.water), pl = (x, z) => { W.pip.position.set(x, 0, z); W.py = W.surfAt(x, z); W.air = false; W.camPos.copy(W.pip.position).setY(W.py); };
        if (f) { pl(f.m.position.x + 2, f.m.position.z); go(12, i => { W.hearts = 3; if (i % 4 === 0) G.attack(); }); C.hitFoe(f, 9, new W.camPos.constructor(1, 0, 0), 5, 'sword'); go(8); }
        for (const k of ['ember_acorn', 'glowcap_lantern', 'star_compass', 'thistle_shield']) { C.equip(k); C.use(); go(6); C.useEnd(); go(4); } G.jump(); go(20); C.equip('gale_feather'); C.use(); go(10); C.useEnd(); go(20);
        const n = W.npcs.find(n => n.lines && n.lines.length && n.m.visible); if (n) { pl(n.m.position.x + 1.6, n.m.position.z + 1.6); go(4); H.talk({ name: n.name, id: n.id, npc: n, lines: ['x'] }); go(12); } G.give('spyglass'); go(10); return 1; })()`);
      const n1 = await g.eval('LEVEL_TEST.game.renderer.info.programs.map(p => p.name + p.id)'), extra = n1.filter(x => !n0.includes(x)); const ok = !extra.length; if (!ok) bad++; console.log((ok ? 'ok    ' : 'FAIL  ') + `${page}: ${n0.length} shaders ready behind the loading sheet, ${extra.length} more made during play` + (ok ? '' : ' ' + extra.slice(0, 6))); }
    if (g.errs.length) { bad++; console.log('FAIL  console ' + g.errs.join(' | ').slice(0, 300)); } await g.close(); }
  await s.close(); process.exit(bad ? 1 : 0); })();
