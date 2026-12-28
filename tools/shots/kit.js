/* Headless screenshots and by-hand frame stepping for any built page (Playwright, software graphics).
     const K = require('./kit.js');  const s = await K.serve(distFolder);
     const g = await K.open(s, 'index.html#play', { size: 'phone' | 'laptop', dpr: 1, manual: true });
     await g.run(60, 'js run before each frame; i is the frame number');   exactly 1/60 s a frame, not real time
     await g.shot('/path/a.png');  await g.eval('LEVEL_TEST.game.world.coins');  g.errs;  await g.close();  await s.close();
   From the shell:  node tools/shots/kit.js <dist> <jobs.json>
     jobs: [{ page, size, out, js, frames, js2, frames2, ret, dpr }]  (js runs once, then `frames` frames, then the picture)
   With manual the page draws nothing by itself: frames only happen in run() and shot(). Only the last frame of a run is
   drawn, so a long run is quick. */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const TYPES = { '.js': 'text/javascript', '.html': 'text/html', '.png': 'image/png', '.json': 'application/json' };
const FAKE = `(() => { let t = 0, on = false; const q = []; window.__ms = 1000 / 60;
  window.requestAnimationFrame = cb => { q.push(cb); if (!on && !window.__manual) { on = true; setTimeout(pump, 0); } return q.length; };
  function pump() { on = false; if (!window.__manual) frame(); }
  function frame() { t += window.__ms; const cbs = q.splice(0); for (const cb of cbs) cb(t); }
  window.__frame = frame; })();`;
async function serve(dist) {
  const srv = http.createServer((q, r) => { const f = path.join(dist, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); });
  await new Promise(s => srv.listen(0, '127.0.0.1', s));
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  return { port: srv.address().port, browser, close: async () => { await browser.close(); srv.close(); } };
}
async function open(s, page, { size = 'laptop', dpr = 1, manual = true, width, height } = {}) {
  const phone = size === 'phone', ctx = await s.browser.newContext({ viewport: { width: width || (phone ? 412 : 1280), height: height || (phone ? 915 : 720) }, hasTouch: phone, isMobile: phone, deviceScaleFactor: dpr });
  const pg = await ctx.newPage(), errs = [];
  pg.on('pageerror', e => errs.push('PAGEERROR ' + (e.stack || e))); pg.on('console', m => { if (m.type() === 'error' && !/404|ERR_/.test(m.text())) errs.push(m.text()); });
  if (manual) await pg.addInitScript(FAKE);
  await pg.goto(`http://127.0.0.1:${s.port}/${page}`, { timeout: 90000 });
  // stop as soon as the page has failed, and say why
  const t0 = Date.now(); while (!(await pg.evaluate('!!(window.LEVEL_TEST && LEVEL_TEST.game.world)'))) { if (errs.some(e => e.startsWith('PAGEERROR')) || Date.now() - t0 > 90000) { const why = errs.join(' | ') || 'no LEVEL_TEST after 90 s'; await ctx.close(); throw new Error(page + ' did not start: ' + why); } await pg.waitForTimeout(100); }
  if (manual) await pg.evaluate('window.__manual = true; if (window.LEVEL_TEST && !/^#?$|title/.test(location.hash)) LEVEL_TEST.game.world.intro = 1;');
  const g = { pg, errs,
    run: (n, js) => pg.evaluate(`(() => { const G = LEVEL_TEST.game, W = G.world; window.__noRender = true; const f = i => { ${js || ''} }; for (let i = 0; i < ${n}; i++) { if (i === ${n} - 1) window.__noRender = false; f(i); __frame(); } window.__noRender = false; })()`),
    eval: js => pg.evaluate(js), shot: out => pg.screenshot({ path: out }), close: () => ctx.close() };
  return g;
}
module.exports = { serve, open };
if (require.main === module) (async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[3])), s = await serve(process.argv[2]);
  const one = async j => { let g; try { g = await open(s, j.page, j); } catch (e) { console.log(path.basename(j.out), 'FAILED', e.message.slice(0, 700)); return; } const t0 = Date.now(); try { if (j.js) await g.eval(j.js); await g.run(j.frames || 40); if (j.js2) { await g.eval(j.js2); await g.run(j.frames2 || 20); } await g.shot(j.out); console.log(path.basename(j.out), JSON.stringify(await g.eval(j.ret || 'LEVEL_TEST.stats')), ((Date.now() - t0) / 1000).toFixed(1) + 's', g.errs.join(' | ').slice(0, 900)); } catch (e) { console.log(path.basename(j.out), 'FAILED', e.message.slice(0, 500), g.errs.join('|').slice(0, 600)); } await g.close(); };
  const q = jobs.slice(), n = Math.min(3, q.length); await Promise.all(Array.from({ length: n }, async () => { while (q.length) await one(q.shift()); }));
  await s.close();
})();
