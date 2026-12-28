/* Do the painted atlases bleed at the edges of their pieces?  node tools/tests/pip/seams.js <work folder> [sheet.png]
   Every baked character and item is drawn small (as far-off things are) with the game's smooth paint, and again as an exact
   answer: the sharp-pixel paint drawn eight times larger and averaged down. Prints how far apart they are (0..255); a seam
   shows up as many pixels far off. Also saves the ten worst, exact on the left and the game's on the right. */
const { open } = require('./studio.js'), fs = require('fs');
const DRAW = (px, big) => `(() => { const S = STUDIO, T = S.THREE, out = {}; const L = []; for (const k in S.MODELS) if (/^make[A-Z]/.test(k) && !/^make(Mat|Pip\\w*Mat|\\w*BakeMat|\\w*Fx\\w*|\\w*DepthMat|Sword|\\w*Mat)$/.test(k)) L.push(k);
  S.floor.visible = false; S.pip.visible = false; S.R.shadowMap.enabled = false; S.sun.position.set(6, 9, 3); S.sun.target.position.set(0, 0, 0); const P = ${px}, B = ${big}; window.__objs ||= {};
  for (const k of L) { let o = window.__objs[k]; if (o === undefined) { try { o = S.MODELS[k](); } catch (e) { o = null; } if (o && !o.isObject3D) o = null; window.__objs[k] = o; } }
  return Object.keys(window.__objs).filter(k => window.__objs[k]); })()`;
const SHOT = (k, px, big) => `(() => { const S = STUDIO, T = S.THREE, o = window.__objs[${JSON.stringify(k)}]; S.scene.add(o); o.updateWorldMatrix(true, true); const b = new T.Box3().setFromObject(o), c = b.getCenter(new T.Vector3()), r = Math.max(.05, b.getSize(new T.Vector3()).length() / 2), n = ${px * big};
  S.scene.background = new T.Color(0x8fae78); const cam = new T.OrthographicCamera(-r, r, r, -r, .01, r * 8); const rows = []; S.R.setPixelRatio(1); S.R.setSize(n, n); S.R.setScissorTest(false);
  for (const yaw of [.5, 2.6]) { cam.position.set(c.x + Math.sin(yaw) * r * 3, c.y + r * .9, c.z + Math.cos(yaw) * r * 3); cam.lookAt(c); S.R.setViewport(0, 0, n, n); S.R.clear(); S.R.render(S.scene, cam);
    const g = S.R.getContext(), a = new Uint8Array(n * n * 4); g.readPixels(0, 0, n, n, g.RGBA, g.UNSIGNED_BYTE, a); const w = ${px}, q = ${big}, d = new Array(w * w * 3).fill(0); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (Math.floor(y / q) * w + Math.floor(x / q)) * 3, j = (y * n + x) * 4; d[i] += a[j]; d[i + 1] += a[j + 1]; d[i + 2] += a[j + 2]; } rows.push(d.map(v => Math.round(v / q / q))); }
  S.scene.remove(o); return rows; })()`;
(async () => {
  const work = process.argv[2], app = require('path').join(__dirname, '../../../src/app.js'), tex = require('path').join(__dirname, '../../../src/tex.json'), px = 96, res = {};
  for (const [name, big] of [['retro', 8], ['smooth', 1]]) { const g = await open(work, name, [app, tex, name]); const L = await g.pg.evaluate(DRAW(px, big)); await g.pg.evaluate('new Promise(r => setTimeout(r, 2500))');
    for (const k of L) (res[k] ||= {})[name] = await g.pg.evaluate(SHOT(k, px, big)); await g.close(); }
  const rep = []; for (const k in res) { const a = res[k].retro, b = res[k].smooth; if (!a || !b) continue; let n = 0, far = 0, sum = 0, dark = 0; const bg = [0x8f, 0xae, 0x78];
    for (let v = 0; v < 2; v++) for (let y = 1; y < px - 1; y++) for (let x = 1; x < px - 1; x++) { let edge = false; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) { const q = ((y + j) * px + x + i) * 3; if (Math.abs(a[v][q] - bg[0]) + Math.abs(a[v][q + 1] - bg[1]) + Math.abs(a[v][q + 2] - bg[2]) < 24) edge = true; } if (edge) continue;
      const q = (y * px + x) * 3, d = (Math.abs(a[v][q] - b[v][q]) + Math.abs(a[v][q + 1] - b[v][q + 1]) + Math.abs(a[v][q + 2] - b[v][q + 2])) / 3; n++; sum += d; if (d > 30) far++; if (a[v][q] + a[v][q + 1] + a[v][q + 2] - b[v][q] - b[v][q + 1] - b[v][q + 2] > 100) dark++; }
    rep.push({ k, off: +(sum / Math.max(1, n)).toFixed(1), far: +(100 * far / Math.max(1, n)).toFixed(1), dark: +(100 * dark / Math.max(1, n)).toFixed(1), n }); }
  rep.sort((x, y) => y.dark - x.dark || y.far - x.far); console.log('model, average difference, % of pixels far off, % of pixels too dark (a seam)'); for (const r of rep) console.log(r.k.padEnd(26), String(r.off).padStart(5), String(r.far).padStart(6), String(r.dark).padStart(6));
  if (process.argv[3]) fs.writeFileSync(process.argv[3] + '.json', JSON.stringify(rep.slice(0, 10).concat(rep.filter(r => r.k === 'makePip')).map(r => ({ k: r.k, px, a: res[r.k].retro[0], b: res[r.k].smooth[0] }))));
})();
