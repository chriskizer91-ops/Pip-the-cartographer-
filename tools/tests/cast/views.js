/* The newcomers and the ruins where they stand in the real levels, as a player sees them, phone and laptop:
     node tools/tests/cast/views.js <dist> <out folder> [name …] */
const K = require('../../shots/kit.js'), path = require('path');
// name: [page, pip x, z, camera turn, tilt, distance, js run first, frames]
const at = (x, z, yaw, pitch = .3, dist = 11, y) => `{ const G = LEVEL_TEST.game, W = G.world, p = W.pip; p.position.set(${x}, 0, ${z}); W.py = ${y ?? `W.surfAt(${x}, ${z})`}; p.position.y = W.py; W.camPos.copy(p.position); W.camPos.y = W.py; G.cam.yaw = ${yaw}; G.cam.pitch = ${pitch}; G.cam.dist = ${dist}; p.rotation.y = ${yaw} + Math.PI; W.air = false; W.vy = 0; W.intro = 1; }`;
const V = {
  callisto: ['index.html', at(80, 170, 2.6, .22, 9)], europa: ['index.html', at(19.5, 205.8, .9, .22, 9)], racestart: ['index.html', at(84, 170, -1.75, .42, 13)],
  tower: ['index.html', at(132, 74, -1.1, .12, 17)], towerfar: ['index.html', at(100, 38.5, -1.9, .14, 15)], towerin: ['index.html', at(140, 72, -.9, .3, 11)], breach: ['index.html', at(103, 178, .1, .2, 12)],
  covegate: ['conch-cove-1.html', at(70.5, 217, 0, .16, 15)], covegate2: ['conch-cove-1.html', at(66, 194, 2.7, .2, 14)], covewall: ['conch-cove-1.html', at(58, 134, 0, .12, 18)], coveeuropa: ['conch-cove-1.html', at(149, 129, 2.3, .25, 9)],
  meretower: ['mirrormere.html', at(150, 102, 1.1, .14, 17)], mereoak: ['mirrormere.html', at(200, 220, .5, .14, 16)], meretowerjetty: ['mirrormere.html', at(168, 80, 1.35, .2, 14)],
  amberstump: ['amberfall.html', at(118, 372, -1.1, .16, 15)], ambercallisto: ['amberfall.html', at(107.5, 353, -.5, .25, 10)], amberstart: ['amberfall.html', at(70, 377, -1.45, .16, 14)],
  deepshrooms: ['lantern-deep.html', at(110, 158, -1.4, .16, 15)], deepshrooms2: ['lantern-deep.html', at(135, 172, .4, .2, 15)]
};
// looked at from anywhere, not from behind Pip: name: [page, camera, look at, fov]
const FREE = {
  f_europa: ['index.html', [21.5, 5.6, 208], [16.5, 4.4, 205.4], 40], f_callisto: ['index.html', [73.5, 7, 164], [78.5, 5.9, 166.5], 40], f_callistoamber: ['amberfall.html', [105, 6.5, 354], [110.5, 5.7, 357], 40], f_europacove: ['conch-cove-1.html', [146, 26.5, 124], [153, 25.6, 127.6], 38],
  f_tower: ['index.html', [112, 27, 92], [147, 27, 66], 45], f_towernear: ['index.html', [131, 24, 80], [147, 27, 65], 60], f_towerlow: ['index.html', [60, 14, 150], [120, 24, 84], 50], f_breach: ['index.html', [96, 9, 186], [106, 7, 168], 45], f_race: ['index.html', [70, 13, 182], [112, 5, 166], 50],
  f_gate: ['conch-cove-1.html', [62, 13, 232], [71, 16, 208], 50], f_gate2: ['conch-cove-1.html', [84, 17, 226], [70, 15, 208], 50], f_wall: ['conch-cove-1.html', [70, 24, 152], [48, 39, 116], 50], f_wall2: ['conch-cove-1.html', [30, 42, 134], [47, 38, 114], 55],
  f_mere: ['mirrormere.html', [150, 9, 102], [126, 9, 56], 50], f_mere2: ['mirrormere.html', [152, 7, 60], [126, 8, 54], 50], f_oak: ['mirrormere.html', [212, 8, 232], [192, 12, 206], 55],
  f_stump: ['amberfall.html', [122, 9, 378], [150, 8, 363], 50], f_stump2: ['amberfall.html', [150, 8, 342], [150, 8, 363], 60], f_shrooms: ['lantern-deep.html', [96, 8, 164], [120, 7, 155], 55], f_shrooms2: ['lantern-deep.html', [140, 12, 176], [118, 7, 154], 55]
};
module.exports = { at };
if (require.main === module) (async () => {
  const [dist, out, ...names] = process.argv.slice(2), s = await K.serve(dist), q = names.length ? names : [...Object.keys(V), ...Object.keys(FREE)], open = {};
  const work = async name => { const [n, size] = name.split(':'), v = V[n] || [FREE[n][0], ''], key = v[0] + (size || 'laptop'); let g = open[key]; if (!g) { g = open[key] = await K.open(s, v[0] + '?flags=met.europa#play', { size: size || 'laptop' }); await g.run(3); }
    await g.eval("if (!window.__st) { window.__st = 1; const s = document.createElement('style'); s.textContent = '#gCard{display:none!important}'; document.head.append(s); }"); await g.eval(v[1]); if (FREE[n]) await g.eval(`LEVEL_TEST.LEVEL.VIEWS.cast = { pos: ${JSON.stringify(FREE[n][1])}, look: ${JSON.stringify(FREE[n][2])}, fov: ${FREE[n][3]}, hazeNear: 90, hazeFar: 420 }; location.hash = 'x'; location.hash = 'cast'`); else if (/cast/.test(await g.eval('location.hash'))) await g.eval("location.hash = 'play'"); await g.pg.waitForTimeout(80); await g.run(v[1] ? 50 : 3, v[2] || ''); await g.shot(path.join(out, n + (size ? '_' + size : '') + '.png')); console.log(name, JSON.stringify(await g.eval('LEVEL_TEST.stats')), g.errs.splice(0).join('|').slice(0, 500)); };
  for (const n of q) await work(n); await s.close();
})();
