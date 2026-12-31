// bakes the wood's maps and tree list from layout.js -> assets/w_splat.webp w_mapb.webp w_tint.webp w_trees.bin
import fs from 'fs'; import { createCanvas } from '@napi-rs/canvas';
import * as L from '../src/layout.js'; import { causeway } from '../src/world_water.js';
const b = fs.readFileSync('assets/land.bin'); const tb0 = fs.readFileSync('assets/terr.bin'); L.setLand(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), tb0.buffer.slice(tb0.byteOffset, tb0.byteOffset + tb0.length));
const { SIZE, HALF, hash, fbm, height, slope, brookAt, pathDist, REGIONS, PLACE, PLACES, MERE, BROOK } = L;
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const RI = Object.fromEntries(REGIONS.map((r, i) => [r.id, i]));
export function regW(x, z) { const d = REGIONS.map(r => Math.hypot(x - r.x, z - r.z) / r.r + (fbm(x * .012 + r.x, z * .012, 2) - .5) * .35), m = Math.min(...d); let s = 0; const w = d.map(v => { const q = Math.exp(-9 * (v - m)); s += q; return q; }); return w.map(q => q / s); }
const CLEAR = { camp: 15, bridge: 13, oak: 24, mill: 30, tower: 25, falls: 20, needle: 20, dial: 34, toadstool: 22, isle: 14, log: 17, round: 37, last: 42 };
const WOOD = { hollow: .95, ember: 1, honeygold: .50, thread: .85, mill: .62, needle: .72, toad: .98, mere: .60, last: .72 }; // the Hollow's own thickness all over the mile, a little airier in the meadows
const merD = (x, z) => Math.hypot(x - MERE.x, z - MERE.z);
export function clearK(x, z) { let k = 1; for (const p of PLACES) { const r = CLEAR[p.id]; k = Math.min(k, ss(r * .86, r * 1.12, Math.hypot(x - p.x, z - p.z))); } return k; }
const rimE = (x, z) => Math.max(Math.abs(x), Math.abs(z)) / HALF;
export function woodAt(x, z, w, pd, br) {
  let v = 0; REGIONS.forEach((r, i) => v += WOOD[r.id] * w[i]);
  const g = fbm(x * .024 + 40, z * .024 + 7, 3); v *= mix(.38, 1.35, ss(.32, .56, g)); // glades and groves
  const md = Math.hypot(x - 330, z + 340); v *= mix(.12, 1, ss(38, 110, md)); v = Math.max(v, .85 * ss(.86, .95, rimE(x, z)));
  v *= clearK(x, z); const m = merD(x, z); v *= ss(MERE.r + 2, MERE.r + 14, m); return Math.min(1, Math.max(0, v)); }
// ---- trees: kinds as in src/world_trees.js (0 wist 1 wistB 2 slim 3 young 4 giant 5 green 6 weep 7 tall)
const KR = [1.25, 1.05, .74, .44, 1.9, 1.1, 1.05, 1.05];
const H = (i, j, k) => hash(i * 7 + k * 131, j * 13 - k * 77);
// the level keeps ground clear of trees: assets/level.json, clear: [[x, z, r], ...]
const LV = fs.existsSync('assets/level.json') ? JSON.parse(fs.readFileSync('assets/level.json')).clear || [] : [], lvClear = (x, z, r) => LV.some(c => Math.hypot(x - c[0], z - c[1]) < c[2] + r);
const T = []; const ST = 6.1, N = Math.floor((SIZE - 8) / ST); let cutE = 0;
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
  let x = -HALF + 4 + (i + .5 + (H(i, j, 1) - .5) * .94) * ST, z = -HALF + 4 + (j + .5 + (H(i, j, 2) - .5) * .94) * ST;
  const w = regW(x, z), pd = pathDist(x, z), br = brookAt(x, z), v = woodAt(x, z, w, pd, br); if (H(i, j, 3) > v) continue;
  const near = br ? br.d - br.hw : 99, gr = fbm(x * .03 + 90, z * .03, 2), r5 = H(i, j, 5), r6 = H(i, j, 6), r7 = H(i, j, 7), W = q => w[RI[q]];
  const mx = [2.6, 2.4, 2.2, 1.6, .35 + .5 * W('ember') + .5 * W('toad') + .4 * W('hollow'), .5 + 5 * W('mill') + 4 * W('honeygold') + 2 * W('mere'), .7 + 3 * W('mere') + 2.4 * W('hollow') * ss(18, 6, near), .8 + 5 * W('needle') + 4 * W('thread') + 1.2 * W('last')]; mx[3] *= gr > .5 ? 2 : .7; mx[2] *= gr < .5 ? 1.6 : .8; if (pd < 7) { mx[4] = 0; mx[3] *= 1.6; mx[2] *= 1.5; }
  let t = mx.reduce((a, b) => a + b, 0) * H(i, j, 4), kind = 0; for (let q = 0; q < 8; q++) { t -= mx[q]; if (t <= 0) { kind = q; break; } }
  let sc = .84 + r7 * .42; const R = () => KR[kind] * sc; if (pd < R() * 1.5 + 1.75) { kind = 3; sc = .8 + r7 * .4; if (pd < R() * 1.4 + 1.6) continue; } if (near < R() * 1.4 + .8) { if (near < 1.4) continue; kind = r5 < .5 ? 3 : 2; if (near < R() * 1.4 + .6) continue; }
  let ok = false; for (let a = 0; a < 5 && !ok; a++) { const X = x + (a ? Math.sin(a * 1.57 + i) * 1.9 : 0), Z = z + (a ? Math.cos(a * 1.57 + i) * 1.9 : 0), e = L.ledge(X, Z); if (Math.abs(e.d) > R() * 1.35 + .35 || e.h < .5) { x = X; z = Z; ok = true; } } if (!ok) { cutE++; if (r5 < .6) continue; kind = 3; const e = L.ledge(x, z); if (Math.abs(e.d) < .9) continue; }
  const s = slope(x, z), y = height(x, z); if (s > 1.1) continue; if (br && y < br.level + .25 && br.d < br.hw + 6) continue; if (merD(x, z) < 110 && y < MERE.level + .3) continue; if (pathDist(x, z) < R() * 1.4 + 1.5 || lvClear(x, z, R())) continue;
  let clash = false; for (let q = T.length - 1; q >= Math.max(0, T.length - 2 * N) && !clash; q--) { const o = T[q]; if (o[1] < z - 14) break; if (Math.hypot(o[0] - x, o[1] - z) < (KR[o[2]] * o[3] + R()) * 1.45 + .5) clash = true; } if (clash) continue;
  let tint = Math.floor(r6 * 3.99); if (kind === 5) tint = r6 < .5 ? 0 : 4 + (r6 > .75 ? 1 : 0); if (r7 * .999 < W('ember') * 1.15 - .1) tint = 6 + Math.floor(r6 * 3.99); else if (r5 * .9 + .05 < W('honeygold')) tint = 10 + (r6 > .5 ? 1 : 0); else if (r5 < W('needle') - .15) tint = 14 + (r6 > .5 ? 1 : 0); else if (W('last') > .4 && Math.hypot(x - 130, z - 645) < 60 + r6 * 90) tint = 12 + (r6 > .5 ? 1 : 0);
  T.push([x, z, kind, sc, H(i, j, 8), tint]); } console.log('left out at ledges', cutE);
const tb = Buffer.alloc(T.length * 8); T.forEach((t, i) => { tb.writeUInt16LE(Math.round((t[0] + HALF) / SIZE * 65535), i * 8); tb.writeUInt16LE(Math.round((t[1] + HALF) / SIZE * 65535), i * 8 + 2); tb[i * 8 + 4] = t[2]; tb[i * 8 + 5] = Math.round(t[3] * 128); tb[i * 8 + 6] = Math.floor(t[4] * 256); tb[i * 8 + 7] = t[5]; });
fs.writeFileSync('assets/w_trees.bin', tb); console.log('trees', T.length, 'kinds', [0, 1, 2, 3, 4, 5, 6, 7].map(k => T.filter(t => t[2] === k).length).join(' '));
// ---- maps
const N1 = 1024, st = SIZE / N1, can = new Float32Array(N1 * N1), CR = [6.4, 6.0, 4.4, 2.6, 8.6, 6.0, 5.8, 5.2];
for (const t of T) { const r = CR[t[2]] * t[3] * 1.15, i0 = Math.floor((t[0] + HALF - r * 1.6) / st), i1 = Math.ceil((t[0] + HALF + r * 1.6) / st), j0 = Math.floor((t[1] + HALF - r * 1.6) / st), j1 = Math.ceil((t[1] + HALF + r * 1.6) / st); for (let j = Math.max(0, j0); j < Math.min(N1, j1); j++) for (let i = Math.max(0, i0); i < Math.min(N1, i1); i++) { const d = Math.hypot((i + .5) * st - HALF - t[0], (j + .5) * st - HALF - t[1]) / r; can[j * N1 + i] = 1 - (1 - can[j * N1 + i]) * (1 - .62 * Math.exp(-d * d * 1.3)); } }
const enc = (n, f, d, q = 92) => { const c = createCanvas(n, n), x = c.getContext('2d'), im = x.createImageData(n, n); im.data.set(d); x.putImageData(im, 0, 0); fs.writeFileSync('assets/' + f, c.toBuffer('image/webp', q)); };
const u8 = v => Math.round(cl(v) * 255);
const GR = { hollow: [118, 142, 62], ember: [146, 124, 62], honeygold: [164, 154, 72], thread: [96, 128, 78], mill: [122, 152, 60], needle: [108, 122, 88], toad: [96, 124, 62], mere: [112, 144, 72], last: [134, 142, 104] }, GRA = REGIONS.map(r => GR[r.id]);
{ const n = N1, B = new Uint8ClampedArray(n * n * 4), W = []; const tn = 512, C = new Uint8ClampedArray(tn * tn * 4);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = (i + .5) * st - HALF, z = (j + .5) * st - HALF, k = j * n + i, w = regW(x, z), c = can[k], dl = Math.hypot(x - 130, z - 645) + (fbm(x * .03, z * .03, 3) - .5) * 60;
    const n1 = fbm(x * .05 + 3, z * .05, 3); let g = 1 - .62 * ss(.45, .95, c); g *= mix(.62, 1.12, ss(.3, .65, n1)); g *= 1 - .45 * w[RI.ember] * ss(.2, .7, c) - .3 * w[RI.needle] - .25 * w[RI.toad] * c + .3 * w[RI.honeygold]; g *= mix(.18, 1, ss(20, 120, dl)) * ss(1.25, .8, slope(x, z));
    B[k * 4] = u8(c); B[k * 4 + 1] = u8(g * .78); B[k * 4 + 2] = u8(Math.max(ss(150, 25, dl), causeway(x, z) * ss(11.75, 11.2, height(x, z)))); B[k * 4 + 3] = 255;
    if (!(i & 1) && !(j & 1)) { const q = (j >> 1) * tn + (i >> 1); let r = [0, 0, 0]; { let q = 0; const w5 = w.map(v => { const u = v * v; q += u; return u; }); GRA.forEach((G, a) => { for (let e = 0; e < 3; e++) r[e] += G[e] * w5[a] / q; }); } const v = mix(.86, 1.14, n1), wm = (fbm(x * .013, z * .013 + 60, 2) - .5) * 24; C[q * 4] = r[0] * v + wm; C[q * 4 + 1] = r[1] * v; C[q * 4 + 2] = r[2] * v * .95; C[q * 4 + 3] = 255; } }
  enc(n, 'w_mapb.webp', B); enc(tn, 'w_tint.webp', C); console.log('maps'); }
{ const n = 2048, s2 = SIZE / n, A = new Uint8ClampedArray(n * n * 4);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = (i + .5) * s2 - HALF, z = (j + .5) * s2 - HALF, k = (j * n + i) * 4, c = can[(j >> 1) * N1 + (i >> 1)], pd = pathDist(x, z), br = brookAt(x, z), nz = fbm(x * .16, z * .16, 3), n2 = fbm(x * .035 + 20, z * .035, 3);
    let p = ss(1.75, .75, pd) * .95 + .25 * ss(3, 1, pd) * ss(.45, .7, nz); for (const [id, r, a] of [['camp', 9, .55], ['bridge', 6, .5], ['oak', 9, .55], ['mill', 11, .7], ['tower', 13, .6], ['round', 27, .8], ['log', 8, .4], ['dial', 12, .3], ['falls', 9, .4], ['toadstool', 8, .35], ['needle', 10, .5]]) { const P = PLACE[id], d = Math.hypot(x - P.x, z - P.z) + (nz - .5) * 6; p = Math.max(p, a * ss(r, r * .55, d)); }
    let l = cl(ss(.42, .95, c) * mix(.35, 1.15, ss(.3, .62, n2)) + .25 * ss(.55, .75, nz) * ss(.2, .6, c)); const de = Math.hypot(x + 480, z + 400); if (de < 330) l = Math.max(l, ss(330, 200, de) * mix(.25, 1, ss(.3, .55, n2)) * mix(.55, 1, c)); l *= 1 - p * .8;
    let g = 0; if (br) { const h = height(x, z); g = ss(br.hw + 2.4, br.hw + .3, br.d + (nz - .5) * 3.4); g = Math.max(g, ss(br.level + .55, br.level + .05, h) * ss(br.hw + 9, br.hw + 3, br.d)); } const m = merD(x, z); if (m < 125) g = Math.max(g, ss(MERE.level + .55, MERE.level - .1, height(x, z)) * .8); const fl = Math.hypot(x + 134, z + 632); g = Math.max(g, ss(26, 12, fl + (nz - .5) * 8) * .75);
    if (g > .2) l *= 1 - g; A[k] = u8(p * (1 - g)); A[k + 1] = u8(l); A[k + 2] = u8(g); A[k + 3] = 255; }
  enc(n, 'w_splat.webp', A, 90); console.log('splat'); }
