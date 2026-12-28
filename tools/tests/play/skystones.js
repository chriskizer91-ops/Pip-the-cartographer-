/* Every sky stone and glide-only place: Pip takes off from the ledge it was planned from, flies, lands, stays, opens the chest,
   and gets away again; and a running double jump from there falls short.
     node tools/tests/play/skystones.js <built game> [folder for pictures] */
const K = require('../../shots/kit.js');
(async () => { const s = await K.serve(process.argv[2]), pics = process.argv[3]; let bad = 0;
  const one = async p => { const g = await K.open(s, p + '.html?flags=#play', { size: 'laptop' }), N = p === 'index' ? 'windmill-rise' : p; await g.run(5);
    const spots = JSON.parse(await g.eval('JSON.stringify(GLIDE_TEST.SPOTS[LEVEL_TEST.game.world.id])'));
    for (let n = 0; n < spots.length; n++) { const q = spots[n];
      const fly = tap => `(() => { const G = LEVEL_TEST.game, W = G.world, p = W.pip, [X, Z] = [${q.at}], [fx, fz] = [${q.from}]; window.__noRender = true; for (const f of W.foes) { f.m.visible = false; f.respawn = 999; } W.pop = null; W.respawn = undefined; p.userData.act = null; W.vel.set(0, 0, 0); W.vy = 0; W.air = false; W.airDash = 1; W.airJumps = 1; W.dashT = W.dashCd = 0; W.hearts = 3;
        p.position.set(fx + .01, 0, fz + .01); W.py = W.surfAt(fx + .01, fz + .01); p.position.y = W.py; const y0 = W.py; G.setStick(0, 0); for (let i = 0; i < 25; i++) __frame(); const start = [p.position.x, W.py, p.position.z].map(v => +v.toFixed(1));
        const aim = () => { const dx = X - p.position.x, dz = Z - p.position.z, l = Math.hypot(dx, dz) || 1, c = Math.cos(G.cam.yaw), s = Math.sin(G.cam.yaw); G.setStick((c * dx - s * dz) / l, (-s * dx - c * dz) / l); return l; };
        let i = 0; for (; i < 6; i++) { aim(); __frame(); } G.jump(); let landed = false, top = 0; for (i = 0; i < 600; i++) { const l = aim(); if (l < 2.2) G.setStick(0, 0); if (i === 21) G.jump(); if (${tap} && i > 40 && i % 7 === 0 && l > 2.6) G.dash(); __frame(); top = Math.max(top, W.py); if (i > 10 && !W.air) { landed = true; break; } }
        const at = [p.position.x, W.py, p.position.z].map(v => +v.toFixed(1)), off = Math.hypot(at[0] - X, at[2] - Z); G.setStick(0, 0); for (let k = 0; k < 90; k++) __frame(); const stay = !W.pop && Math.hypot(p.position.x - at[0], p.position.z - at[2]) < 2 && Math.abs(W.py - at[1]) < 1;
        return { start, at, on: landed && off < 5 && Math.abs(at[1] - W.surfAt(X, Z)) < 1.2, stay, secs: +(i / 60).toFixed(1) }; })()`;
      const r = await g.eval(fly(true)); const c = await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, c = W.chests.find(c => c.flag === 'glide.${N}.${n}'), p = W.pip, b = W.coins, h = W.maxHearts; if (!c) return 'no chest'; const d = Math.hypot(c.m.position.x - p.position.x, c.m.position.z - p.position.z); G.openChest(c); return { chestAway: +d.toFixed(1), coins: W.coins - b, hearts: W.maxHearts - h, kept: LEVEL_TEST.J.has('glide.${N}.${n}') }; })()`);
      if (pics) { await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, p = W.pip; p.position.set(${q.from[0]}.01, 0, ${q.from[1]}.01); W.py = W.surfAt(p.position.x, p.position.z); W.camPos.copy(p.position).setY(W.py); p.rotation.y = Math.atan2(${q.at[0]} - ${q.from[0]}, ${q.at[1]} - ${q.from[1]}); G.resetCam(); })()`); await g.run(40); await g.shot(`${pics}/${N}_${n}.png`); }
      const j = await g.eval(fly(false)); const ok = r.on && r.stay && c.kept && !j.on; if (!ok) bad++;
      console.log((ok ? 'ok    ' : 'FAIL  ') + N + ' ' + n, 'fly', JSON.stringify(r), 'chest', JSON.stringify(c), 'by jumping', JSON.stringify({ on: j.on, at: j.at })); }
    if (g.errs.length) { bad++; console.log('FAIL  ' + N, g.errs.join(' | ').slice(0, 400)); } await g.close(); };
  const q = ['conch-cove', 'index', 'conch-cove-1', 'mirrormere', 'amberfall', 'lantern-deep']; await Promise.all([0, 1].map(async () => { while (q.length) { const p = q.shift(); try { await one(p); } catch (e) { bad++; console.log('FAIL  ' + p, e.message.slice(0, 500)); } } }));
  await s.close(); console.log(bad ? bad + ' failed' : 'all right'); process.exit(bad ? 1 : 0); })();
