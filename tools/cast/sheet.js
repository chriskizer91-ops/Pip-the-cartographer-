/* Contact sheet of any GLB models, for choosing and checking them (headless Chrome).
     node tools/cast/sheet.js <three package folder> <out.png> [--cell 260] [--cols 5] [--views 1|2|4] [--tex <shared textures folder>] a.glb b.glb …
   The folder is an unpacked `three` npm package (it needs examples/jsm/loaders/GLTFLoader.js). */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const a = process.argv.slice(2), three = a.shift(), out = a.shift(); const o = { cell: 260, cols: 5, views: 1 }, files = []; let tex = '';
while (a.length) { const x = a.shift(); if (x === '--tex') tex = a.shift(); else if (x.startsWith('--')) o[x.slice(2)] = +a.shift(); else files.push(path.resolve(x)); }
const PAGE = `<!doctype html><body style="margin:0;background:#c9cdc4"><canvas id=c style="display:block"></canvas><script type="importmap">{"imports":{"three":"/three/build/three.module.js"}}</script>
<script type="module">import * as T from 'three'; import { GLTFLoader } from '/three/examples/jsm/loaders/GLTFLoader.js';
const o = ${JSON.stringify(o)}, n = ${files.length}, V = o.views, cols = o.cols * V, S = o.cell, rows = Math.ceil(n / o.cols);
const r = new T.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }); r.setSize(cols * S, rows * S); r.setScissorTest(true); r.autoClear = false;
const names = ${JSON.stringify(files.map(f => path.basename(f, '.glb')))};
window.info = [];
for (let i = 0; i < n; i++) { const g = await new GLTFLoader().loadAsync('/f/' + i); const s = new T.Scene(); s.background = new T.Color(0xc9cdc4);
  s.add(new T.HemisphereLight(0xffffff, 0x998877, 2.4)); const d = new T.DirectionalLight(0xffeedd, 2.4); d.position.set(3, 5, 4); s.add(d); s.add(g.scene);
  let tris = 0; g.scene.traverse(m => { if (m.isMesh) { tris += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; } });
  const b = new T.Box3().setFromObject(g.scene), z = b.getSize(new T.Vector3()), k = b.getCenter(new T.Vector3()), R = z.length() / 2; info.push([names[i], tris, z.toArray().map(x => +x.toFixed(2)), b.min.toArray().map(x => +x.toFixed(2))]);
  for (let v = 0; v < V; v++) { const cam = new T.PerspectiveCamera(30, 1, R / 50, R * 20), an = (V === 1 ? .5 : v * Math.PI * 2 / V + .25), D = R * 3.9; cam.position.set(k.x + Math.sin(an) * D, k.y + D * .22, k.z + Math.cos(an) * D); cam.lookAt(k);
    const x = ((i % o.cols) * V + v) * S, y = (rows - 1 - Math.floor(i / o.cols)) * S; r.setViewport(x, y, S, S); r.setScissor(x, y, S, S); r.clear(); r.render(s, cam); }
  const l = document.createElement('div'); l.textContent = names[i] + ' ' + tris; l.style.cssText = 'position:absolute;font:12px sans-serif;left:' + (i % o.cols) * V * S + 'px;top:' + Math.floor(i / o.cols) * S + 'px'; document.body.append(l); }
window.done = 1;</script>`;
(async () => {
  const srv = http.createServer((q, s) => { const u = q.url; if (u === '/') { s.setHeader('content-type', 'text/html'); return s.end(PAGE); }
    const f = u.startsWith('/textures/') ? path.join(tex, u.slice(10)) : u.startsWith('/three/') ? path.join(three, u.slice(7)) : u.startsWith('/f/') ? files[+u.slice(3)] : null; if (!f || !fs.existsSync(f)) { s.statusCode = 404; return s.end(); }
    if (f.endsWith('.js')) s.setHeader('content-type', 'text/javascript'); s.end(fs.readFileSync(f)); }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: o.cols * o.views * o.cell, height: Math.ceil(files.length / o.cols) * o.cell } }); p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => m.type() === 'error' && !/404|load texture/.test(m.text()) && console.log(m.text()));
  await p.goto('http://127.0.0.1:' + srv.address().port + '/'); await p.waitForFunction('window.done', null, { timeout: 90000 }); await p.screenshot({ path: out }); console.log((await p.evaluate('info')).map(x => JSON.stringify(x)).join('\n')); await b.close(); srv.close();
})();
