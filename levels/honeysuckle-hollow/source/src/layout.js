// THE TRUE LAND. One mile square (1609.344 m). x = east, z = south, y = up, metres. North is -z.
// Everything (world, game, foes) asks this file where things are. Pure JS, no three.js.
export const SIZE = 1609.344, HALF = SIZE / 2;
const H2 = (x, z) => { let n = Math.imul(x, 73856093) ^ Math.imul(z, 19349663); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export const hash = H2;
const vn = (x, z) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); const a = H2(i, j), b = H2(i + 1, j), c = H2(i, j + 1), d = H2(i + 1, j + 1); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; };
export const fbm = (x, z, o = 4) => { let s = 0, a = .5, t = 0; for (let k = 0; k < o; k++) { s += a * vn(x + k * 17.3, z - k * 9.1); t += a; a *= .5; x *= 2.03; z *= 2.03; } return s / t; };
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;

// The brook, spring to outfall: [x, z, halfWidth, waterLevel]. The falls drop between points 2 and 3.
export const BROOK_PTS = [
 [-60,-800,2.6,66],[-95,-725,2.8,63],[-128,-668,3.2,61],[-133,-650,3.4,40],[-140,-610,9,39.6],[-150,-556,3.4,38.2],[-88,-470,3.4,35.6],[-168,-392,3.6,33],[-122,-300,3.6,30.6],[-28,-232,3.8,28.2],[-74,-142,3.8,25.8],[-34,-66,4,24],[-52,-4,4.2,22.8],[34,58,4.2,21.2],[14,122,4.2,19.8],[100,172,4.4,18.4],[52,252,4.6,17],[-58,268,4.6,15.6],[-128,342,4.8,14.2],[-226,346,5,13],[-300,384,8,12.4],[-380,404,14,12],[-420,470,8,11.8],[-392,520,5,11],[-326,572,5,9.6],[-250,602,5,8.4],[-184,690,5.2,7],[-206,806,5.4,5]];
export const MERE = { x: -380, z: 404, r: 78, level: 12, depth: 7.5, isle: { x: -404, z: 392, r: 13 } };
// smooth centre line (Catmull-Rom), about every 4 m
export const BROOK = (() => { const P = BROOK_PTS, out = []; for (let i = 0; i < P.length - 1; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(P.length - 1, i + 2)], n = Math.max(2, Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 4)); for (let k = 0; k < n; k++) { const t = k / n, q = [0, 1].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)); q.push(mix(b[2], c[2], t), i === 2 ? (t < .5 ? b[3] : c[3]) : mix(b[3], c[3], t)); out.push(q); } } out.push([...P[P.length - 1]]); let s = 0; out.forEach((q, i) => { if (i) s += Math.hypot(q[0] - out[i - 1][0], q[1] - out[i - 1][1]); q.push(s); }); return out; })();
const CELL = 32, grid = new Map(); BROOK.forEach((q, i) => { if (i < BROOK.length - 1) for (let a = -4; a <= 4; a++) for (let b = -4; b <= 4; b++) { const k = (Math.floor(q[0] / CELL) + a) * 4096 + Math.floor(q[1] / CELL) + b; let g = grid.get(k); if (!g) grid.set(k, g = []); g.push(i); } });
// nearest point of the brook within about 110 m: {d, hw, level, s, i} or null
export function brookAt(x, z) { const g = grid.get(Math.floor(x / CELL) * 4096 + Math.floor(z / CELL)); if (!g) return null; let D = 1e9, r = null; for (const i of g) { const a = BROOK[i], b = BROOK[i + 1], vx = b[0] - a[0], vz = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * vx + (z - a[1]) * vz) / (vx * vx + vz * vz + 1e-9))), dx = x - a[0] - vx * t, dz = z - a[1] - vz * t, q = dx * dx + dz * dz; if (q < D) { D = q; r = [i, t]; } } const a = BROOK[r[0]], b = BROOK[r[0] + 1], t = r[1]; return { d: Math.sqrt(D), hw: mix(a[2], b[2], t), level: mix(a[3], b[3], t), s: mix(a[4], b[4], t), i: r[0] }; }

export const REGIONS = [ // name, centre, radius, wood 0..1 (how thickly wooded), kinds {oak,birch,fir,elder}, flowers
 { id: 'hollow', name: 'Honeysuckle Hollow', x: 0, z: -10, r: 170, wood: .55, mix: { oak: 5, birch: 2, fir: 1, elder: 3 }, look: 'the showpiece: honeysuckle everywhere, ferns, foxgloves, one giant tree' },
 { id: 'ember', name: 'Emberwood', x: -480, z: -400, r: 250, wood: .85, mix: { oak: 6, birch: 1, fir: 2, elder: 1 }, look: 'old oaks turned copper and ember orange, deep leaf litter' },
 { id: 'honeygold', name: 'Honeygold', x: 560, z: 480, r: 240, wood: .12, mix: { oak: 2, birch: 3, fir: 0, elder: 1 }, look: 'open golden meadow, tall grass, daisies and yellow honeysuckle' },
 { id: 'thread', name: 'Threadfall', x: -130, z: -610, r: 170, wood: .6, mix: { oak: 1, birch: 3, fir: 6, elder: 0 }, look: 'firs, wet rock and spray under the falls' },
 { id: 'mill', name: 'Mill Down', x: 330, z: -340, r: 230, wood: .18, mix: { oak: 2, birch: 1, fir: 4, elder: 1 }, look: 'the green hill with the windmill, bright grass, flowers, firs at its feet' },
 { id: 'needle', name: 'The Needles', x: 630, z: -120, r: 190, wood: .4, mix: { oak: 0, birch: 1, fir: 7, elder: 0 }, look: 'dark iron crags, tall firs, heather' },
 { id: 'toad', name: 'Toadstool Dell', x: -610, z: 60, r: 210, wood: .75, mix: { oak: 3, birch: 1, fir: 3, elder: 4 }, look: 'damp shade, moss, red spotted toadstools up to house size, sunbeams' },
 { id: 'mere', name: 'Mirrormead', x: -390, z: 420, r: 200, wood: .3, mix: { oak: 1, birch: 5, fir: 0, elder: 3 }, look: 'the still mere, reeds, lilies, birches' },
 { id: 'last', name: 'The Last Acre', x: 130, z: 640, r: 190, wood: .5, mix: { oak: 1, birch: 4, fir: 3, elder: 1 }, look: 'pale quiet wood where the ink came through; colour thins out near the middle' }];
export function regionAt(x, z) { let b = null, B = 1e9; for (const r of REGIONS) { const d = Math.hypot(x - r.x, z - r.z) / r.r + (fbm(x * .012 + r.x, z * .012, 2) - .5) * .35; if (d < B) { B = d; b = r; } } return b; }

// Named places. top = metres above the ground that can be sighted. flat = level ground of that radius.
export const PLACES = [
 { id: 'camp', name: "Pip's camp", x: 128, z: 236, flat: 14, top: 4 },
 { id: 'bridge', name: 'Stone Bridge', x: 100, z: 172, top: 3, yaw: 0 },
 { id: 'oak', name: 'The Great Honeysuckle', x: 62, z: -48, flat: 16, top: 46 },
 { id: 'mill', name: 'The Old Mill', x: 330, z: -340, flat: 16, top: 22 },
 { id: 'tower', name: 'Honeysuckle Tower', x: -470, z: -330, flat: 18, top: 48 },
 { id: 'falls', name: 'Threadfall', x: -130, z: -648, top: 22 },
 { id: 'needle', name: 'The Lodestone', x: 640, z: -110, flat: 12, top: 34 },
 { id: 'dial', name: 'The Dial', x: 560, z: 470, flat: 24, top: 6 },
 { id: 'toadstool', name: 'The Great Toadstool', x: -600, z: 70, flat: 14, top: 15 },
 { id: 'isle', name: 'Pillar Isle', x: -404, z: 392, flat: 5, top: 7 },
 { id: 'log', name: 'The Fallen Giant', x: 285, z: 60, flat: 10, top: 5 },
 { id: 'round', name: "Rootback's Round", x: 40, z: -430, flat: 34, top: 9 },
 { id: 'last', name: 'The Last Acre', x: 130, z: 650, flat: 38, top: 0 }];
export const PLACE = Object.fromEntries(PLACES.map(p => [p.id, p]));

const HILLS = [[330,-340,210,52,1.25],[-470,-330,150,26,1.5],[640,-110,120,34,1.2],[560,470,260,9,1.4],[-250,-120,130,16,1.6],[300,180,150,15,1.5],[-150,130,90,9,1.6],[380,650,140,16,1.5],[-640,330,130,18,1.5],[140,-600,140,20,1.4],[-620,-120,120,10,1.5],[180,440,110,10,1.6]];
function base(x, z) {
  const n = fbm(x * .0042 + 5, z * .0042 + 11, 4) - .5, m = fbm(x * .02, z * .02, 3) - .5;
  let h = 26 - z * .0125 + n * 26 + m * 4.2;
  for (const [a, b, r, H, p] of HILLS) { const d = Math.hypot(x - a, z - b) / r; if (d < 1) h += H * Math.pow(.5 + .5 * Math.cos(Math.PI * d), p); }
  // the rim: wooded ridges close the mile in; the north shelf carries the brook to the falls
  const e = Math.pow(Math.pow(Math.abs(x) / HALF, 5) + Math.pow(Math.abs(z) / HALF, 5), .2) * .96, rim = ss(.8, 1.0, e + (fbm(x * .006, z * .006, 2) - .5) * .12); h += rim * 38;
  h = mix(h, 64 + n * 10, ss(-646, -668, z + (fbm(x * .02, 3, 2) - .5) * 26) * (1 - ss(150, 330, Math.abs(x + 120))));
  return h;
}
const flats = [];
export function heightRaw(x, z) {
  let h = base(x, z);
  for (const p of flats) { const d = Math.hypot(x - p.x, z - p.z); if (d < p.flat * 2.4) h = mix(p.y, h, ss(p.flat, p.flat * 2.4, d)); }
  const b = brookAt(x, z);
  if (b) { const v = mix(16, 46, fbm(x * .01, z * .01, 2)), k = ss(b.hw, b.hw + v, b.d); h = mix(b.level + .55 + (h > b.level ? 0 : 0), h, k); if (h < b.level + .35 && b.d > b.hw) h = mix(b.level + .35, h, ss(b.hw + 40, b.hw + 90, b.d)); if (b.d < b.hw * 1.35) { const q = b.d / (b.hw * 1.35); h = Math.min(h, b.level + .5 - (1.35 + b.hw * .08) * (1 - q * q * q)); } }
  const dm = Math.hypot(x - MERE.x, z - MERE.z) + (fbm(x * .03, z * .03, 2) - .5) * 26, mm = 1 - ss(MERE.r * .55, MERE.r * 1.25, dm);
  if (dm < MERE.r * 2.2) { h = mix(MERE.level + .7, h, ss(MERE.r * 1.02, MERE.r * 2.2, dm)); if (mm > 0) h = Math.min(h, MERE.level + .7 - mm * MERE.depth); }
  if (b && b.d < b.hw * 1.35 && dm > MERE.r * .6) { const q = b.d / (b.hw * 1.35); h = Math.min(h, b.level + .5 - (1.35 + b.hw * .08) * (1 - q * q * q)); }
  const di = Math.hypot(x - MERE.isle.x, z - MERE.isle.z); h = Math.max(h, MERE.level + 1.3 - Math.max(0, di - 8) * .35 - (di > 26 ? 99 : 0));
  return h;
}
for (const p of PLACES) if (p.flat && p.id !== 'isle') flats.push({ ...p, y: base(p.x, p.z) + (p.id === 'last' ? -1 : 0) });

// baked grids, 1025 x 1025: assets/land.bin the smooth land (Uint16, y = v/65535*LSPAN + LMIN), assets/terr.bin the ledges.
// THE LEDGES. Like Pip's own levels, the land goes up in steps: q counts the shelves (one every TS metres of climb), w says how sharp the step is
// here (0 on paths, by the water and round the places: a plain slope; 1: a sheer face of TS*TK = 2.6 m, which a double jump clears).
export const LN = 1025, LSTEP = SIZE / (LN - 1), LMIN = -10, LSPAN = 150, TS = 4.2, TK = .62, TJ = TS * TK; let G = null, TQ = null, TW = null, GPU = null;
export function setLand(buf, terr) { const u = new Uint16Array(buf), N = LN * LN; G = new Float32Array(N); for (let i = 0; i < N; i++) G[i] = u[i] / 65535 * LSPAN + LMIN; if (terr) setTerr(terr); }
export function setTerr(terr) { const N = LN * LN, q = new Uint16Array(terr, 0, N), w = new Uint8Array(terr, N * 2, N); TQ = new Float32Array(N); TW = new Float32Array(N); for (let i = 0; i < N; i++) { TQ[i] = q[i] / 65535 * 40 - 3; TW[i] = w[i] / 255; } GPU = null; }
export const landGrid = () => G, terrGrid = () => TQ && [TQ, TW];
// one picture for the graphics chip: smooth height, shelf count, sharpness
export function gpuGrid() { if (GPU) return GPU; const N = LN * LN; GPU = new Float32Array(N * 4); for (let i = 0; i < N; i++) { GPU[i * 4] = G[i]; GPU[i * 4 + 1] = TQ ? TQ[i] : .5; GPU[i * 4 + 2] = TW ? TW[i] : 0; GPU[i * 4 + 3] = 1; } return GPU; }
const at4 = (A, x, z) => { const u = Math.min(LN - 1.0001, Math.max(0, (x + HALF) / LSTEP)), v = Math.min(LN - 1.0001, Math.max(0, (z + HALF) / LSTEP)), i = u | 0, j = v | 0, f = u - i, g = v - j, k = j * LN + i, a = A[k], b = A[k + 1], c = A[k + LN], d = A[k + LN + 1]; return a + (b - a) * f + (c - a) * g + (a - b - c + d) * f * g; };
export const smooth = (x, z) => G ? at4(G, x, z) : heightRaw(x, z), shelfAt = (x, z) => TQ ? at4(TQ, x, z) : .5, sharpAt = (x, z) => TW ? at4(TW, x, z) : 0;
// true ground height, the only one anybody should use. It jumps where shelfAt passes a whole number
export function height(x, z) { if (!G) return heightRaw(x, z); const h = at4(G, x, z); if (!TQ) return h; const w = at4(TW, x, z); if (w <= 0) return h; const q = at4(TQ, x, z); return h - w * TJ * (q - Math.floor(q) - .5); }
// the height a point would have if it stood on shelf n (n = floor(shelfAt) or its neighbour): the two sides of a ledge
export function heightOn(x, z, n) { const w = sharpAt(x, z), q = Math.min(1, Math.max(0, shelfAt(x, z) - n)); return smooth(x, z) - w * TJ * (q - .5); }
// steepness of the walkable ground (ledges do not count)
export function slope(x, z) { const e = 1.2, n = Math.floor(shelfAt(x, z)), f = (a, b) => TQ ? heightOn2(a, b, n) : height(a, b); return Math.hypot(f(x + e, z) - f(x - e, z), f(x, z + e) - f(x, z - e)) / (2 * e); }
const heightOn2 = (x, z, n) => smooth(x, z) - sharpAt(x, z) * TJ * (shelfAt(x, z) - n - .5);
// how far to the nearest ledge line (metres, about right up to ~8 m), + on the upper side, - on the lower; and how tall the step is there
export function ledge(x, z) { if (!TQ) return { d: 99, h: 0 }; const e = 1.6, q = shelfAt(x, z), gx = (shelfAt(x + e, z) - shelfAt(x - e, z)) / (2 * e), gz = (shelfAt(x, z + e) - shelfAt(x, z - e)) / (2 * e), g = Math.max(.004, Math.hypot(gx, gz)), n = Math.round(q), d = (q - n) / g, k = Math.max(-8, Math.min(8, -d)); return { d, h: sharpAt(x + gx / g * k, z + gz / g * k) * TJ, n, gx: gx / g, gz: gz / g }; }
// water surface height here, or null on dry land
export function waterLevel(x, z) { const dm = Math.hypot(x - MERE.x, z - MERE.z); if (dm < MERE.r * 1.35) { return height(x, z) < MERE.level ? MERE.level : null; } const b = brookAt(x, z); return b && b.d < b.hw * 1.6 && height(x, z) < b.level ? b.level : null; }
// footpaths: [from, via..., to] as points, about 2.6 m wide
export const PATHS = [ // camp, over the bridge, along the west bank, across the stepping stones, to the oak
 [[121,231],[119,206],[117,184],[113.5,168.4],[100,172],[86.5,175.6],[62,182],[34,172],[-2,142],[-4,108],[14,80],[34,59],[58,40],[70,-8],[62,-26]],
 [[58,40],[110,48],[170,40],[240,52],[263,64.5],[285,60],[307,55.5],[330,-20],[310,-120],[352,-200],[300,-262],[350,-300],[332,-322]],
 [[70,-8],[90,-110],[60,-210],[70,-320],[44,-392]],[[30,-470],[-20,-540],[-92,-600],[-118,-622]],
 [[62,-26],[0,-90],[-10,-160],[-130,-190],[-230,-250],[-340,-270],[-446,-316]],
 [[-470,-306],[-540,-200],[-560,-80],[-590,50]],[[-596,88],[-540,190],[-500,300],[-462,372]],
 [[62,182],[10,206],[-70,212],[-150,262],[-250,300],[-330,286],[-420,290],[-500,300]],
 [[-150,372],[-60,300],[40,274],[110,248],[122,243]],[[-296,430],[-210,374],[-150,372]],
 [[330,-20],[430,-60],[520,-80],[618,-104]],[[640,-92],[660,60],[600,220],[566,350],[560,444]],
 [[128,250],[190,330],[320,380],[440,430],[534,462]],[[190,330],[170,450],[140,560],[130,612]]];
export function pathDist(x, z) { let D = 1e9; for (const P of PATHS) for (let i = 0; i < P.length - 1; i++) { const a = P[i], b = P[i + 1], vx = b[0] - a[0], vz = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * vx + (z - a[1]) * vz) / (vx * vx + vz * vz))), d = Math.hypot(x - a[0] - vx * t, z - a[1] - vz * t); if (d < D) D = d; } return D + (vn(x * .11, z * .11) - .5) * 1.8; }
// the ledge edges inside one block of the land grid (n x n grid cells from i0, j0), as lines of points {x, z, top, bot, nx, nz}; n points down hill, away from the wall
export function ledgeLines(i0, j0, n) { if (!TQ) return []; const seg = [], cl = v => Math.min(LN - 1, Math.max(0, v)), id = (i, j) => cl(j) * LN + cl(i); for (let j = j0; j < j0 + n; j++) for (let i = i0; i < i0 + n; i++) { if (i < 0 || j < 0 || i >= LN - 1 || j >= LN - 1) continue; const q = id(i, j), a = [i, j], b = [i, j + 1], c = [i + 1, j], d = [i + 1, j + 1], T = (i + j) & 1 ? [[a, b, c], [c, b, d]] : [[a, b, d], [a, d, c]];
  for (const t of T) { const k = t.map(p => id(p[0], p[1])), Qs = k.map(e => TQ[e]), lo = Math.min(...Qs), hi = Math.max(...Qs); for (let L0 = Math.floor(lo) + 1; L0 <= hi; L0++) { const e = []; for (let m = 0; m < 3; m++) { const o = (m + 1) % 3, qa = Qs[m], qb = Qs[o]; if ((qa >= L0) === (qb >= L0)) continue; const f = (L0 - qa) / (qb - qa), l = A => A[k[m]] + (A[k[o]] - A[k[m]]) * f, w = l(TW) * TJ, h = l(G); e.push({ x: (t[m][0] + (t[o][0] - t[m][0]) * f) * LSTEP - HALF, z: (t[m][1] + (t[o][1] - t[m][1]) * f) * LSTEP - HALF, top: h + w / 2, bot: h - w / 2, n: L0 }); } if (e.length === 2) { const x = i => t[i][0] * LSTEP, z = i => t[i][1] * LSTEP, D = (x(1) - x(0)) * (z(2) - z(0)) - (x(2) - x(0)) * (z(1) - z(0)), gx = ((Qs[1] - Qs[0]) * (z(2) - z(0)) - (Qs[2] - Qs[0]) * (z(1) - z(0))) / D, gz = ((Qs[2] - Qs[0]) * (x(1) - x(0)) - (Qs[1] - Qs[0]) * (x(2) - x(0))) / D, l = Math.hypot(gx, gz) || 1; for (const p of e) { p.nx = -gx / l; p.nz = -gz / l; } if ((e[1].x - e[0].x) * gz - (e[1].z - e[0].z) * gx < 0) e.reverse(); seg.push(e); } } } }
  // string the pieces together
  const key = p => p.n + ':' + Math.round(p.x * 50) + ':' + Math.round(p.z * 50), start = new Map(), end = new Map(); for (const s of seg) { start.set(key(s[0]), s); end.set(key(s[1]), s); } const used = new Set(), out = []; for (const s of seg) { if (used.has(s)) continue; let f = s, guard = 0; while (guard++ < 999) { const p = end.get(key(f[0])); if (!p || p === s || used.has(p)) break; f = p; } const line = [f[0]]; let c = f; while (c && !used.has(c)) { used.add(c); line.push(c[1]); c = start.get(key(c[1])); } for (let i = 1; i < line.length - 1; i++) { const a = line[i], b = line[i + 1]; const nx = a.nx + b.nx, nz = a.nz + b.nz, l = Math.hypot(nx, nz) || 1; a.nx = nx / l; a.nz = nz / l; } out.push(line); } return out; }
