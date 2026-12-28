/* A film strip of a moment, to look at: runs a set-up, then takes a picture every few frames.
     DIST=<built field> node tools/tests/combat/strip.js <moment> <out.png folder> [phone]
   The moments are listed below: { js: runs once, tick: before every frame, from, every, n }. */
const K = require('../../shots/kit.js'), path = require('path');
const ALL = 'item.thistle_shield,item.gale_feather,item.ember_acorn,item.glowcap_lantern,item.star_compass,item.spyglass,equip.item.';
const face = 'const P = W.pip.position; const at = (x, z) => { W.pip.rotation.y = Math.atan2(x - P.x, z - P.z); };';
const M = {
  combo: { js: "L.spawn('thornbug2', 32, 36.6, { r: 4, face: 0 }).cd = 99;", tick: 'if (i === 2 || i === 14 || i === 26) G.attack();', from: 4, every: 3, n: 16 },
  dive: { js: "L.spawn('thornbug2', 32, 35.6, { r: 4, face: 0 }).cd = 99; L.spawn('mosslug', 34.5, 36, { r: 4 }).cd = 99;", tick: 'if (i === 1) G.jump(); if (i === 22) G.attack();', from: 16, every: 4, n: 12 },
  bug: { js: "const f = L.spawn('thornbug2', 32, 35.4, { r: 4, face: 0 }); f.cd = 0; W.grace = 0;", tick: '', from: 6, every: 6, n: 24 },
  hog: { js: "const f = L.spawn('bramblehog', 32, 33, { r: 5, face: 0 }); f.cd = 0; W.grace = 0; W.pip.position.set(32, 0, 40);", tick: 'if (i === 95) G.dash();', from: 6, every: 8, n: 24 },
  puff: { js: "const f = L.spawn('puffcap', 32, 33.5, { r: 4, face: 0 }); f.cd = 0; W.grace = 0;", tick: '', from: 10, every: 8, n: 20 },
  slug: { js: "const f = L.spawn('mosslug', 32, 36.6, { r: 4, face: 0 }); f.cd = 9; W.grace = 0;", tick: 'if (i === 30 || i === 42 || i === 54 || i === 80) G.attack(); if (i === 110) f_cd();', from: 20, every: 8, n: 20 },
  moth: { js: "L.spawn('glimmerwing', 32, 34, { r: 4, face: 0 }); W.grace = 0;", tick: '', from: 6, every: 10, n: 12 },
  crab: { js: "const f = L.spawn('snapclaw', 32, 37.2, { r: 4, face: 0 }); W.grace = 0;", tick: 'if (i === 70) G.attack();', from: 6, every: 10, n: 16 },
  skater: { js: "L.spawn('pondskater', 48, 21, { r: 4, face: 0 }).cd = 0; W.pip.position.set(48, 0, 25.2); W.py = 2; W.camPos.copy(W.pip.position); W.grace = 0;", tick: '', from: 8, every: 8, n: 16 },
  acorn: { item: 'ember_acorn', js: "L.spawn('thornbug2', 32, 32.5, { r: 4, face: 0 }).cd = 99; L.spawn('thornbug2', 34, 32, { r: 4, face: 0 }).cd = 99;", tick: 'if (i === 2) G.use(); if (i === 4) G.useEnd();', from: 4, every: 5, n: 16 },
  shield: { item: 'thistle_shield', js: "const f = L.spawn('thornbug2', 32, 35.4, { r: 4, face: 0 }); f.cd = 0; W.grace = 0; window.F = f;", tick: "if (F.st === 'strike' && F.T > .06 && !window.DN) { window.DN = 1; G.use(); } if (i === 190) G.attack();", from: 90, every: 5, n: 24 },
  glide: { item: 'gale_feather', js: 'G.cam.yaw = 0; G.cam.dist = 14; G.setStick(0, 1);', tick: 'if (i === 10) G.jump(); if (i === 34) G.jump(); if (i === 40) G.use(); if (i === 130) G.useEnd();', from: 12, every: 9, n: 16 },
  gust: { item: 'gale_feather', js: "for (let k = 0; k < 3; k++) L.spawn('thornbug2', 30 + k * 2, 36, { r: 4, face: 0 }).cd = 99;", tick: 'if (i === 3) G.use();', from: 4, every: 4, n: 12 },
  lantern: { item: 'glowcap_lantern', js: 'W.pip.position.set(24, 0, 42); W.camPos.copy(W.pip.position);', tick: 'if (i === 3) G.use();', from: 4, every: 8, n: 12 },
  compass: { item: 'star_compass', js: '', tick: 'if (i === 3) G.use();', from: 6, every: 10, n: 8 },
  faint: { js: 'W.hearts = 1; L.spawn(\'thornbug2\', 32, 36, { r: 4, face: 0 }).cd = 0; W.grace = 0;', tick: '', from: 30, every: 12, n: 20 }
};
(async () => {
  const [, , name, out, size] = process.argv, m = M[name], s = await K.serve(process.env.DIST);
  const g = await K.open(s, 'index.html?flags=' + (m.item ? ALL + m.item + '=1' : 'equip.item.x=1') + '#play', { size: size === 'phone' ? 'phone' : 'laptop', ...(size === 'phone' ? {} : { width: 640, height: 480 }) });
  await g.eval('LEVEL_TEST.game.world.intro = 1'); await g.run(12); await g.eval("document.getElementById('stats').style.display = 'none'; document.getElementById('pad').style.display = 'none'; LEVEL_TEST.game.renderer.setSize(innerWidth, innerHeight, false); Object.assign(LEVEL_TEST.game.cam, { dist: 9, yaw: .95, pitch: .5 });");
  await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, L = LEVEL_TEST.LEVEL; window.__i = 0; ${m.js} })()`);
  const step = n => g.run(n, `const L = LEVEL_TEST.LEVEL, f_cd = () => { W.foes[0].cd = 0; }; { const i = window.__i++; ${m.tick} }`);
  await step(m.from); for (let k = 0; k < m.n; k++) { await g.shot(path.join(out, name + '_' + String(k).padStart(2, '0') + '.png')); await step(m.every); }
  console.log(name, JSON.stringify(await g.eval('({ foes: LEVEL_TEST.game.world.foes.map(f => [f.k, f.st, f.hp]), hearts: LEVEL_TEST.game.world.hearts, coins: LEVEL_TEST.game.world.coins, y: LEVEL_TEST.game.world.py, toast: document.getElementById("toast").textContent })')), g.errs.join('|').slice(0, 900));
  await s.close(); process.exit();
})();
