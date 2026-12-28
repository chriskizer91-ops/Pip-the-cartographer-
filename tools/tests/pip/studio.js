/* Contact sheets of Pip's moves:  node tools/tests/pip/studio.js <work folder> <picture.png> <names...>
     a name is a move (attack, attack2, attack3, dashatk, airatk, throw, block, glide, plant, read, roll, jump, hurt, victory),
     a little idle (look, map, scratch, tap, shoulder, sit), or: idle walk run dash flip land teeter splash. Add + for a view from behind.
   Each is one row of 8 frames per camera. Builds the page itself (studio.py). open() and sheet() are for other scripts. */
const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process'), http = require('http');
const kit = require('../../shots/kit.js');
async function open(out, name = 'studio', pyArgs = []) {
  execFileSync('python3', [path.join(__dirname, 'studio.py'), out, ...pyArgs], { stdio: ['ignore', 'ignore', 'inherit'] });
  const s = await kit.serve(out), ctx = await s.browser.newContext({ viewport: { width: 1800, height: 900 } }), pg = await ctx.newPage(), errs = [];
  pg.on('pageerror', e => errs.push('PAGEERROR ' + (e.stack || e))); pg.on('console', m => { if (m.type() === 'error' || m.type() === 'warning' && /shader|THREE/.test(m.text())) errs.push(m.text()); });
  await pg.goto(`http://127.0.0.1:${s.port}/${name}.html`); await pg.waitForFunction('window.STUDIO', null, { timeout: 60000 }).catch(() => {});
  if (errs.length) console.log(errs.join('\n').slice(0, 3000));
  await pg.evaluate('STUDIO.newPip(); STUDIO.step(); new Promise(r => setTimeout(r, 900))');
  return { s, pg, errs, close: () => s.close() };
}
/* one row: {play, dur, pre(js), each(js, sees f = frame number), speed, moving, cams, n, w, h} */
const ROW = `window.ROW = (rows, w, h, n) => { let y = 0; const tot = rows.reduce((a, r) => a + r.cams.length, 0); STUDIO.size(w * n, h * tot);
  for (const r of rows) { const S = STUDIO, p = S.newPip(), u = p.userData; const pre = r.pre ? new Function('u', 'p', 'S', r.pre) : 0, each = r.each ? new Function('u', 'p', 'S', 'f', r.each) : 0;
    if (r.speed) u.speed = r.speed; for (let i = 0; i < (r.warm ?? 40); i++) { S.step(1 / 60, !!r.speed); } if (pre) pre(u, p, S); if (r.play) S.MODELS.pipPlay(p, r.play);
    const fr = Math.max(n, Math.round(r.dur * 60)); let c = 0; for (let f = 0; f < fr; f++) { if (each) each(u, p, S, f); S.step(1 / 60, !!(r.moving ?? r.speed)); if (c < n && f >= Math.round((c + (r.at0 ?? .5)) * fr / n) - 1) { r.cams.forEach((cam, k) => S.tile(c, y + k, cam, w, h)); c++; } }
    y += r.cams.length; } }`;
async function sheet(g, file, rows, { w = 210, h = 260, n = 8 } = {}) {
  await g.pg.evaluate(ROW); await g.pg.evaluate(`ROW(${JSON.stringify(rows)}, ${w}, ${h}, ${n})`);
  const b = await g.pg.evaluate(`document.getElementById('cv').toDataURL('image/png')`); fs.writeFileSync(file, Buffer.from(b.split(',')[1], 'base64')); if (g.errs.length) console.log(g.errs.splice(0).join('\n').slice(0, 2000));
}
module.exports = { open, sheet };
if (require.main === module) (async () => {
  const [, , work, file, ...names] = process.argv, g = await open(work), dur = await g.pg.evaluate('(() => { const M = STUDIO.PIPMOTION, d = { ...M.DUR }; for (const k in M.IDLES) d[k] = M.IDLES[k].dur; return d; })()'), air = 'u.W = { air: true, vy: -3, hearts: 3 }; p.position.y = .5;';
  const own = { idle: { dur: 5 }, walk: { dur: 1.3 / 3.6, speed: 3.6, warm: 60 }, run: { dur: 2.51 / 8.2, speed: 8.2, warm: 60 }, sit: { play: 'sit', dur: 24, warm: 5 }, block: { play: 'block', dur: .4, pre: 'u.blocking = true' }, glide: { play: 'glide', dur: .8, pre: air + 'u.gliding = true' }, airatk: { play: 'airatk', dur: .5, pre: air, each: 'if (f === 16) { u.W.air = false; p.position.y = 0; }' },
    dash: { dur: .22, speed: 18, warm: 0, pre: 'u.speed = 8.2; for (let i = 0; i < 30; i++) S.step(1 / 60, true); u.speed = 18; u.W = { dashT: .2, hearts: 3 }' }, flip: { dur: .5, pre: 'u.W = { air: true, vy: 13, hearts: 3, flip: 0 }; p.position.y = .5', each: 'u.W.flip += 1 / 60; u.W.vy -= 34 / 60' }, land: { dur: .4, pre: 'u.W = { air: true, vy: -19, hearts: 3 }; for (let i = 0; i < 20; i++) S.step(); u.W.air = false; u.W.vy = 0' },
    teeter: { dur: 1.6, pre: 'u.W = { hearts: 3, surfAt: (x, z) => z > .3 ? -5 : 0 }' }, splash: { dur: .4, pre: "u.W = { hearts: 3, pop: { why: 'water' } }" } };
  await sheet(g, file, names.map(n => { const b = n.replace('+', ''); return { warm: 20, ...(own[b] || { play: b, dur: dur[b] }), cams: n === b ? ['q', 'side'] : ['back'] }; })); await g.close();
})();
