/* Fights every kind of foe on the practice field, by the clock (1/60 s a frame), and says how it went.
     tools/tests/combat/run.sh fight.js
   For each kind: does it hurt a Pip who stands still; how long a player who only mashes Attack takes, and one who dodges
   the tells and strikes back; hearts lost each way. Then three Thornbugs at once, how many ever attack together, how long
   the shortest warning before a blow is, and sixty seconds of every kind chasing Pip about to see that none leaves its
   ground. Exits 1 if anything is wrong. */
const K = require('../../shots/kit.js');
const LIB = `window.T = (() => { const G = LEVEL_TEST.game, L = LEVEL_TEST.LEVEL, W = G.world, P = W.pip.position; window.__noRender = true; W.intro = 1; window.COMBAT = G.combat;
  let seed = 1; Math.random = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  const put = (x, z) => { P.set(x, 0, z); W.py = W.surfAt(x, z); W.air = false; W.vy = 0; W.vel.set(0, 0, 0); W.knock = null; W.pop = null; W.respawn = undefined; W.atk = W.airAtk = null; W.pip.userData.act = null; W.ouch = 0; W.hearts = 3; W.lastSafe = { x, y: W.py, z }; W.safeLog = []; W.target = null; W.grace = 0; G.setStick(0, 0); G.useEnd(); };
  const go = (dx, dz, run = 1) => { const l = Math.hypot(dx, dz) || 1, wx = dx / l, wz = dz / l, c = Math.cos(G.cam.yaw), s = Math.sin(G.cam.yaw); G.setStick((c * wx - s * wz) * run, (-s * wx - c * wz) * run); };
  let lost = 0, h0 = 3; const step = (n = 1, fn) => { for (let i = 0; i < n; i++) { if (fn && fn(i) === true) return i; __frame(); if (W.hearts < h0) lost += h0 - W.hearts; h0 = W.hearts; } return n; };
  const reset = s => { seed = s; L.clear(); put(32, 40); step(2); lost = 0; h0 = 3; W.hearts = 3; };
  const alive = () => W.foes.filter(f => f.m.visible && f.poof === undefined);
  const near = () => alive().sort((a, b) => a.m.position.distanceTo(P) - b.m.position.distanceTo(P))[0];
  // a player. careful: rolls out of a blow as it comes, keeps off a shut shell, goes round a stone one; else he only runs up and mashes; 2: an easy-going one,
  // who dawdles a third of the time, presses Attack about twice a second and never dodges
  function player(careful) { let cool = 0, side = 1; return i => { const f = near(); if (!f) return true; W.hearts = 3; h0 = 3; cool--; const dx = f.m.position.x - P.x, dz = f.m.position.z - P.z, d = Math.hypot(dx, dz), R = COMBAT.blade().reach;
    if (careful === 2 && i % 90 < 28) { G.setStick(0, 0); return; }
    if (careful === true) { const danger = alive().find(o => { const D = Math.hypot(o.m.position.x - P.x, o.m.position.z - P.z); return (o.st === 'strike' && !o.struck && o.k !== 'puffcap' && D < 3.4) || (o.st === 'pinch' && o.T > .42 && o.T < .6 && D < 3); }), shot = COMBAT.shots.find(s => s.on && !s.back && Math.hypot(s.tx - P.x, s.tz - P.z) < 1.7 && s.dur - s.T < .22);
      if ((danger || shot) && cool < 0) { const o = danger ? danger.m.position : { x: shot.tx + .01, z: shot.tz }; go((o.z - P.z) * side, -(o.x - P.x) * side); G.roll(); cool = 40; side = -side; return; } }
    if (W.pip.userData.act === 'roll') return; const shutUp = f.guard && (f.st === 'guard' || f.st === 'strike' || f.st === 'curl');
    if (f.k === 'snapclaw' && f.st !== 'tucked') { const ry = f.m.rotation.y, front = (Math.sin(ry) * -dx + Math.cos(ry) * -dz) / d; if (front > .3) { const s = (Math.cos(ry) * -dx - Math.sin(ry) * -dz) > 0 ? 1 : -1; const a = Math.atan2(-dx, -dz) + s * .9; go(f.m.position.x + Math.sin(a) * 2.2 - P.x, f.m.position.z + Math.cos(a) * 2.2 - P.z); if (cool < 0 && d < 3) { G.dash(); cool = 50; } return; } }
    if (careful === true && shutUp) { if (d < 4.2) go(-dx, -dz); else G.setStick(0, 0); return; } if (careful === true && f.st === 'tell' && d > 3.4) { G.setStick(0, 0); return; }
    if (f.D && f.D.water && d > R - .4) { const wet = LEVEL_TEST.game.world.wetAt(P.x + dx / d * .8, P.z + dz / d * .8); if (wet) { G.setStick(0, 0); if (d < R + 1.2 && i % 9 === 0) G.attack(); return; } }
    if (d > R - .5) go(dx, dz); else G.setStick(0, 0); if (d < R + .6 && i % (careful === 2 ? 26 : careful ? 9 : 7) === 0) G.attack(); }; }
  return { G, L, W, P, put, go, step, reset, alive, near, player, get lost() { return lost; }, set lost(v) { lost = v; } }; })();`;
const KINDS = ['thornbug2', 'puffcap', 'bramblehog', 'mosslug', 'pondskater', 'snapclaw', 'glimmerwing'];
const FN = {
  fight: `(k, n, careful, seeds) => { const out = []; for (const s of seeds) { T.reset(s * 7919); const water = k === 'pondskater'; if (water) T.put(47, 25.5); for (let i = 0; i < n; i++) T.L.spawn(k, (water ? 46 : 30) + i * 3 - (n - 1) * 1.5 + 2, water ? 20.5 : 33, { r: 4 }); let two = 0; const p = T.player(careful); const t = T.step(60 * 60, i => { two = Math.max(two, COMBAT.attackers); return p(i); }); out.push([+(t / 60).toFixed(1), T.lost, two, T.alive().length]); } return out; }`,
  still: `(k) => { T.reset(41); const water = k === 'pondskater'; if (water) T.put(47, 24.8); T.L.spawn(k, water ? 47 : 32, water ? 21 : 36.8, { r: 4 }); let w = 9, t0 = null, tell = null; const f = T.W.foes[0]; const n = T.step(60 * 20, () => { if (f.commit && t0 === null) t0 = 0; else if (f.commit) t0 += 1 / 60; else t0 = null; if (T.lost) { return true; } if (t0 !== null) tell = t0; }); return { hurt: T.lost > 0, after: +(n / 60).toFixed(1), warning: tell && +tell.toFixed(2) }; }`,
  roam: `(k) => { T.reset(97); const water = k === 'pondskater', { W, P } = T, cx = water ? 46 : k === 'thornbug2' ? 17 : 32, cz = water ? 15 : k === 'thornbug2' ? 33 : 26; const f = T.L.spawn(k, cx, cz, { r: 4 }); let out = 0, wet = 0, jump = 0, py = f.m.position.y, moved = 0, lx = cx, lz = cz, fought = 0; T.put(cx + 3, water ? 25 : cz + 3); let a = 0;
    T.step(3600, i => { W.hearts = 3; if (i % 50 === 0) a = Math.random() * 6.28; const hx = P.x - cx, hz = P.z - cz, far = Math.hypot(hx, hz) > 9; T.go(far ? -hx : Math.cos(a), far ? -hz : Math.sin(a), i % 300 < 200 ? .5 : 1); const m = f.m.position, b = f.box; if (!b) return; if (m.x < b[0] - .01 || m.x > b[2] + .01 || m.z < b[1] - .01 || m.z > b[3] + .01) out++;
      const w = W.wetAt(m.x, m.z); if (f.D.fly ? false : water ? !w : w) wet++; const g = W.surfAt(m.x, m.z); if (!f.D.fly && Math.abs(g - py) > .7) jump++; py = f.D.fly ? py : g; moved += Math.hypot(m.x - lx, m.z - lz); lx = m.x; lz = m.z; if (f.st !== 'idle' && f.st !== 'home' && f.st !== 'tucked') fought++; });
    return { off: out, wet, ledge: jump, metres: Math.round(moved), awake: Math.round(fought / 60) }; }` };
(async () => {
  const s = await K.serve(process.env.DIST), t0 = Date.now(), bad = [], say = (ok, line) => { console.log((ok ? '  ok   ' : '  BAD  ') + line); if (!ok) bad.push(line); };
  const job = async list => { const g = await K.open(s, 'index.html?flags=#play', { width: 200, height: 150 }); await g.eval(LIB); const out = []; for (const [fn, ...a] of list) out.push(await g.eval(`(${FN[fn]})(...${JSON.stringify(a)})`)); if (g.errs.length) bad.push(g.errs[0]); await g.close(); return out; };
  const seeds = [1, 2, 3, 4], avg = (r, i) => (r.reduce((a, b) => a + b[i], 0) / r.length).toFixed(1);
  const [still, mash, dodge, roam, three] = await Promise.all([job(KINDS.map(k => ['still', k])), job(KINDS.map(k => ['fight', k, 1, false, seeds])), job(KINDS.map(k => ['fight', k, 1, true, seeds])), job(KINDS.map(k => ['roam', k])), job([['fight', 'thornbug2', 3, false, seeds], ['fight', 'thornbug2', 3, true, seeds], ['fight', 'puffcap', 3, true, [1, 2]], ['fight', 'thornbug2', 3, 2, seeds], ['fight', 'thornbug2', 1, 2, seeds]])]);
  console.log('Standing still (does it hurt him, after how long, how long the warning was):');
  KINDS.forEach((k, i) => say(k === 'glimmerwing' ? !still[i].hurt : still[i].hurt && still[i].warning >= .45, k.padEnd(12) + JSON.stringify(still[i])));
  console.log('One foe: seconds to beat it and hearts lost, mashing | dodging:');
  KINDS.forEach((k, i) => say(mash[i].every(r => !r[3]) && dodge[i].every(r => !r[3]), k.padEnd(12) + avg(mash[i], 0) + ' s, ' + avg(mash[i], 1) + ' hearts | ' + avg(dodge[i], 0) + ' s, ' + avg(dodge[i], 1) + ' hearts'));
  console.log('Three at once:'); ['Thornbugs, mashing', 'Thornbugs, dodging', 'Puffcaps, dodging', 'Thornbugs, easy-going', '(one Thornbug, easy-going)'].forEach((n, i) => say(three[i].every(r => !r[3] && r[2] <= 2), n.padEnd(28) + avg(three[i], 0) + ' s, ' + avg(three[i], 1) + ' hearts, most attacking together: ' + Math.max(...three[i].map(r => r[2]))));
  console.log('Sixty seconds of Pip wandering about them (frames off its ground, in the wrong water, over a ledge):');
  KINDS.forEach((k, i) => say(!roam[i].off && !roam[i].wet && !roam[i].ledge, k.padEnd(12) + JSON.stringify(roam[i])));
  console.log(bad.length ? 'NOT RIGHT: ' + bad.length : 'all right', ((Date.now() - t0) / 1000).toFixed(0) + ' s'); await s.close(); process.exit(bad.length ? 1 : 0);
})();
