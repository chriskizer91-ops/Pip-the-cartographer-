/* Pip thrown about: from spots all over each level he runs, jumps twice, dashes, rolls and strikes in random directions for a few
   seconds. He must never end up inside a wall or under the ground, never be held fast, never jump up or down by himself, and his
   feet must glide over half-metre steps.
     node tools/tests/play/tumble.js <built game folder> [page,page] [spots]          one line per level */
const K = require('../../shots/kit.js');
const PAGES = (process.argv[3] || 'conch-cove,index,conch-cove-1,mirrormere,amberfall,lantern-deep').split(','), N = +process.argv[4] || 50;
(async () => { const s = await K.serve(process.argv[2]); let bad = 0;
  const one = async page => { const g = await K.open(s, page + '.html?flags=item.spyglass#play', { size: 'phone' }); await g.run(3);
    const r = JSON.parse(await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, V = LEVEL_TEST.LEVEL, p = W.pip.position, [w, d] = W.size; window.__noRender = true; for (const f of W.foes) f.m.visible = false; W.exits = []; let seed = ${+process.env.SEED || 11}; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
      const o = { n: 0, wall: [], jolt: [], fast: [], held: [], pops: 0, nan: 0, secs: 0 }; let tries = 0;
      while (o.n < ${N} && tries++ < 9000) { const x = 1 + rnd() * (w - 2), z = 1 + rnd() * (d - 2), i = Math.floor(z) * w + Math.floor(x); if (V.BACK && !V.BACK[i]) continue; if (!G.placeAt(x, z, rnd() * 6)) continue; o.n++; W.air = false; W.atk = W.airAtk = W.pop = null; W.dashT = 0; W.pip.userData.act = null; let far = 0, a = rnd() * 6.28; const y0 = W.py;
        for (let k = 0; k < 240; k++) { if (k % 40 === 0) a = rnd() * 6.28; G.setStick(Math.sin(a), Math.cos(a)); const q = rnd(); if (q < .03) G.jump(); else if (q < .04) G.dash(); else if (q < .05) G.roll(); else if (q < .06) G.attack(); W.hearts = 3;
          const ox = p.x, oy = W.py, oz = p.z, air = W.air, pop = !!W.pop; __frame(); o.secs += 1 / 60; if (W.pop && !pop) o.pops++; if (!isFinite(p.x + p.z + W.py)) { o.nan++; break; } far = Math.max(far, Math.hypot(p.x - x, p.z - z)); if (W.pop || pop) continue;
          const s = W.surfAt(p.x, p.z), mv = Math.hypot(p.x - ox, p.z - oz); if (!W.air && s > W.py + .95 && s < 90 || s > 90) o.wall.push([+p.x.toFixed(1), +p.z.toFixed(1), +W.py.toFixed(1), +s.toFixed(1)]);
          if (!air && !W.air && Math.abs(W.py - oy) > .3 && !W.onMover(p.x, p.z)) o.jolt.push([+p.x.toFixed(1), +p.z.toFixed(1), +(W.py - oy).toFixed(2)]); if (mv > .75 && !W.onMover(p.x, p.z)) o.fast.push([+p.x.toFixed(1), +p.z.toFixed(1), +mv.toFixed(2), "from " + ox.toFixed(1) + "," + oz.toFixed(1) + "," + oy.toFixed(1) + (air ? " air" : ""), "to y " + W.py.toFixed(1) + (W.air ? " air" : "") + (W.dashT > 0 ? " dash" : ""), W.surfAt(Math.floor(ox), Math.floor(oz)).toFixed(1), W.wetAt(ox, oz)]); }
        if (far < 1) { // held? try every way out, with jumps, before saying so
          let out = false; for (let q = 0; q < 12 && !out; q++) { G.setStick(Math.sin(q * .524), Math.cos(q * .524)); for (let k = 0; k < 40; k++) { if (k === 4 || k === 18) G.jump(); __frame(); if (Math.hypot(p.x - x, p.z - z) > 1.5) out = true; } } if (!out) o.held.push([+x.toFixed(1), +z.toFixed(1), +y0.toFixed(1)]); } }
      G.setStick(0, 0); return JSON.stringify(o); })()`));
    const ok = !r.wall.length && !r.held.length && !r.nan && r.jolt.length < 3 && !r.fast.length; if (!ok) bad++;
    console.log((ok ? 'ok    ' : 'FAIL  ') + `${page}: ${r.n} spots, ${Math.round(r.secs)} s of tumbling; inside a wall ${r.wall.length}, held fast ${r.held.length}, jolts ${r.jolt.length}, leaps through space ${r.fast.length}, blinks back ${r.pops}` + ['wall', 'held', 'jolt', 'fast'].filter(k => r[k].length).map(k => ' ' + k + ' ' + JSON.stringify(r[k].slice(0, 4))).join(''));
    if (g.errs.length) { bad++; console.log('FAIL  console ' + g.errs.join(' | ').slice(0, 300)); } await g.close(); };
  const q = PAGES.slice(); await Promise.all([0, 1].map(async () => { while (q.length) await one(q.shift()); })); await s.close(); process.exit(bad ? 1 : 0); })();
