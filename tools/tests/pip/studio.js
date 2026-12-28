/* Contact sheets of Pip's moves:  node tools/tests/pip/studio.js <out folder> <what...>
     what = a move (attack, roll, jump ...), 'walk', 'run', 'idle', 'all', or 'eval:<js file>' run inside the page.
   Each move is one row of 8 frames per camera. Builds the page itself (studio.py). */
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
