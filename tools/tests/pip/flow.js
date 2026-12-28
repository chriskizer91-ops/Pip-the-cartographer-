/* Does Pip ever pop? 60 seconds of moves in random order in the real game, on flat made-up ground, 60 frames a second.
     node tools/tests/pip/flow.js <built game folder> [page] [seconds]
   Prints the biggest turn of each joint in one frame (degrees), what he was doing then, and how much planted boots slide. */
const K = require('../../shots/kit.js');
(async () => {
  const s = await K.serve(process.argv[2]), g = await K.open(s, (process.argv[3] || 'conch-cove.html') + '#play', { size: 'laptop' }), secs = +process.argv[4] || 60;
  const r = await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, M = LEVEL_TEST.MODELS, p = W.pip, u = p.userData, J = u.J; window.__noRender = true; W.intro = 1;
    W.surfAt = () => 16; W.isWater = () => false; W.wetAt = undefined; W.wetCell = undefined; W.trapAt = undefined; W.foes.length = 0; W.npcs = []; W.bounces = []; W.solids.length = 0; W.zones = []; W.items.length = 0; W.traps = []; W.chests = []; W.exits = [];
    for (const row of W.walls) if (Array.isArray(row)) for (let i = 0; i < row.length; i++) row[i] = '.';
    p.position.set(W.size[0] / 2, 16, W.size[1] / 2); W.py = 16; W.air = false; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const names = ['body', 'head', 'tail', 'armL', 'elbowL', 'handL', 'armR', 'elbowR', 'legL', 'kneeL', 'legR', 'kneeR'], prev = {}, big = {}, hist = {}, over = []; let last = '', rigP = u.rig.quaternion.clone(), rigMax = [0, ''], posMax = [0, ''], belly = () => u.rig.position.clone().set(0, .9, 0).applyQuaternion(u.rig.quaternion).add(u.rig.position), rp = belly(), nan = 0, counts = {};
    for (const n of names) { prev[n] = J[n].quaternion.clone(); big[n] = [0, '']; }
    const SW = new Set(['armL', 'elbowL', 'handL']), CUT = new Set(['attack', 'attack2', 'attack3', 'dashatk', 'airatk']); let next = 0, swMax = 0;
    for (let f = 0; f < ${secs} * 60; f++) {
      if (f >= next) { const k = Math.floor(rnd() * 15), a = rnd() * 6.28, m = rnd() < .5 ? 1 : rnd() < .5 ? .5 : 0; G.setStick(Math.sin(a) * m, Math.cos(a) * m); u.blocking = u.gliding = false; next = f + 4 + Math.floor(rnd() * 32);
        const act = ['jump', 'jump', 'attack', 'roll', 'dash', 'none', 'attack2', 'attack3', 'dashatk', 'airatk', 'throw', 'block', 'glide', 'hurt', 'victory'][k]; last = act; counts[act] = (counts[act] || 0) + 1;
        if (act === 'jump') G.jump(); else if (act === 'attack') G.attack(); else if (act === 'roll') G.roll(); else if (act === 'dash') G.dash(); else if (act !== 'none') { if (act === 'block') u.blocking = true; if (act === 'glide') u.gliding = true; M.pipPlay(p, act); } }
      if (p.position.x < 20 || p.position.x > W.size[0] - 20 || p.position.z < 20 || p.position.z > W.size[1] - 20) p.position.set(W.size[0] / 2, 16, W.size[1] / 2);
      __frame();
      for (const n of names) { const d = prev[n].angleTo(J[n].quaternion) * 57.2958; prev[n].copy(J[n].quaternion); if (!(d >= 0)) { nan++; continue; } if (SW.has(n) && CUT.has(u.act)) { swMax = Math.max(swMax, d); continue; } const tag = last + ' / ' + (u.act || '-') + ' @' + (u.actT || 0).toFixed(2) + (W.air ? ' air' : ''); if (d > big[n][0]) big[n] = [+d.toFixed(1), tag]; hist[n] = hist[n] || [0, 0, 0]; hist[n][d > 30 ? 2 : d > 20 ? 1 : 0]++; }
      const d = rigP.angleTo(u.rig.quaternion) * 57.2958; if (d > rigMax[0]) rigMax = [+d.toFixed(1), last + ' / ' + u.act + ' @' + u.actT.toFixed(2)]; rigP.copy(u.rig.quaternion); const by = belly(), q = rp.distanceTo(by); if (q > posMax[0]) posMax = [+q.toFixed(3), last + ' / ' + u.act + ' @' + u.actT.toFixed(2)]; rp.copy(by);
    }
    // planted boots: at a steady walk and run, how fast does the lowest corner of a boot move over the ground while it is down?
    const frac = x => x - Math.floor(x), slide = {}; for (const [name, push] of [['walk', .5], ['run', 1]]) { u.act = null; u.blocking = u.gliding = false; p.position.set(W.size[0] / 2, 16, W.size[1] / 2 + 20); W.vel.set(0, 0, 0); W.air = false; W.py = 16; G.setStick(0, push); for (let i = 0; i < 60; i++) __frame();
      let sum = 0, n = 0, worst = 0, low = 9; const V = p.position.clone(), pts = {}; for (const S of ['L', 'R']) pts[S] = null;
      const corners = [[0, -.43, .3], [0, -.43, -.17]]; for (let i = 0; i < 90; i++) { __frame(); p.updateWorldMatrix(false, true); for (const S of ['L', 'R']) { const k = J['knee' + S]; let best = null; corners.forEach((c, j) => { V.set(...c).applyMatrix4(k.matrixWorld); if (!best || V.y < best.y) best = { x: V.x, y: V.y, z: V.z, j }; }); low = Math.min(low, best.y - 16); const o = pts[S]; if (o && o.j === best.j && best.y < 16.012 && o.y < 16.012 && frac(u.mo.ph + (S === "L" ? 0 : .5)) < .28) { const v = Math.hypot(best.x - o.x, best.z - o.z) * 60; sum += v; n++; worst = Math.max(worst, v); } pts[S] = best; } }
      slide[name] = { speed: +Math.hypot(W.vel.x, W.vel.z).toFixed(2), bootSlide: +(sum / Math.max(1, n)).toFixed(2), worst: +worst.toFixed(2), framesDown: n, lowest: +low.toFixed(3), stepsPerSecond: 0 }; const s0 = u.steps; for (let i = 0; i < 120; i++) __frame(); slide[name].stepsPerSecond = (u.steps - s0) / 2; }
    return { counts, biggestTurnInAFrame: big, frames: hist, sword: +swMax.toFixed(1), wholeBody: rigMax, wholeBodyMove: posMax, nan, slide }; })()`);
  console.log(JSON.stringify(r, null, 1).replace(/\n\s+(?=[\d"\]])/g, ' ')); console.log('page errors:', g.errs.length, g.errs.slice(0, 3).join('\n')); await g.close(); await s.close();
})();
