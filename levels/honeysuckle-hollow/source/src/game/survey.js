// The survey: everything on the sheet comes from here, and everything here comes from Pip's own readings.
// Raw frame: metres from the camp cairn, turned the way the compass needle says north is. sheet = camp + turn(raw, -corr).
import { height, slope, PLACE, PLACES, BROOK, brookAt, waterLevel, HALF, regionAt, REGIONS } from '../layout.js';
export const D2R = Math.PI / 180, PACE = .82, DECL = 9; // DECL: the needle points 9 degrees off everywhere in this wood
export const ORIGIN = { x: PLACE.camp.x, z: PLACE.camp.z };
export const bearing = (dx, dz) => (Math.atan2(dx, -dz) / D2R + 360) % 360;
export const dirOf = b => [Math.sin(b * D2R), -Math.cos(b * D2R)];
export const angDiff = (a, b) => ((a - b + 540) % 360) - 180;
export const turn = (x, z, deg) => { const c = Math.cos(deg * D2R), s = Math.sin(deg * D2R); return [x * c - z * s, x * s + z * c]; };
// how many degrees the needle is out at a place: the whole wood's 9, plus the pull of the Lodestone near it
export function pull(x, z) { const n = PLACE.needle, d = Math.hypot(x - n.x, z - n.z); return 30 * Math.exp(-((d / 135) ** 2)) * (.72 + .28 * Math.sin(Math.atan2(z - n.z, x - n.x) * 2)); }
export const needleErr = (x, z) => DECL + pull(x, z);
// what can be sighted. y = height of the tip above the sea of the map
export const TARGETS = [['oak', 'the Great Honeysuckle'], ['mill', 'the windmill'], ['tower', 'the Tower'], ['needle', 'the Lodestone'], ['toadstool', 'the Great Toadstool'], ['camp', 'your camp flag'], ['dial', 'the standing stones'], ['isle', 'the pillar on the mere'], ['falls', 'the white of the falls'], ['bridge', 'the stone bridge'], ['round', 'the odd hill']].map(([id, call]) => ({ id, call, x: PLACE[id].x, z: PLACE[id].z, top: Math.max(6, PLACE[id].top) }));
export const TARGET = Object.fromEntries(TARGETS.map(t => [t.id, t]));
export const KEY = ['oak', 'mill', 'tower', 'needle', 'toadstool'];
export const LOOK_UP = 27; // the brass ring goes up on its long staff, over the crowns
export function sees(x, z, t) { const y0 = height(x, z) + LOOK_UP, y1 = height(t.x, t.z) + t.top, d = Math.hypot(t.x - x, t.z - z); if (d < 9) return false; if (t.id === 'round' && d > 190) return false; if ((t.id === 'bridge' || t.id === 'camp' || t.id === 'isle' || t.id === 'dial' || t.id === 'falls') && d > 700) return false; const n = Math.ceil(d / 14); for (let i = 1; i < n; i++) { const k = i / n; if (height(x + (t.x - x) * k, z + (t.z - z) * k) + 1 > y0 + (y1 - y0) * k) return false; } return true; }
export const CAUSEWAY = { a: [-289, 428], b: [-404, 392], w: 4.2, bed: 11.55 };
// the way out to the pillar winds as the world builder laid it (same points as world_water.js)
const CP = [[-290, 429], [-302, 425], [-316, 431], [-330, 424], [-342, 409], [-355, 402], [-368, 409], [-381, 408], [-391, 398], [-400, 393]];
export const CAUSE_WAY = CP.slice(0, -1).flatMap((b, i) => { const a = CP[Math.max(0, i - 1)], c = CP[i + 1], d = CP[Math.min(CP.length - 1, i + 2)]; return [0, 1, 2, 3, 4, 5].map(k => { const t = k / 6; return [0, 1].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)); }); }).concat([CP.at(-1)]);
export function causewayAt(x, z) { if (x < -412 || x > -282 || z < 384 || z > 440) return -99; let D = 1e9; for (let i = 0; i < CAUSE_WAY.length - 1; i++) { const a = CAUSE_WAY[i], b = CAUSE_WAY[i + 1], vx = b[0] - a[0], vz = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * vx + (z - a[1]) * vz) / (vx * vx + vz * vz))); D = Math.min(D, Math.hypot(x - a[0] - vx * t, z - a[1] - vz * t)); } return D < 2.7 ? CAUSEWAY.bed : -99; }

const kindAt = (x, z) => { const r = regionAt(x, z); return REGIONS.indexOf(r); };
export const blank = () => ({ corr: 0, paceK: 0, chain: null, est: { x: 0, z: 0, r: 0, lost: false }, leg: 0, Q: 0, marks: {}, pegs: [], spots: [], sounds: [], heights: {}, bearings: [], blots: [], trail: [], cairns: {}, seed: 7, n1: 0, n2: 0, shifts: 0 });
export class Survey {
  constructor(data) { this.d = data || blank(); this.rev = 1; }
  rnd() { let s = this.d.seed = (this.d.seed * 1664525 + 1013904223) >>> 0; return s / 4294967296; }
  gauss() { return (this.rnd() + this.rnd() + this.rnd() + this.rnd() - 2) * 1.73; }
  // a true move of Pip (metres), as the paces and the needle report it
  step(x, z, dx, dz, wade) {
    const d = this.d, L = Math.hypot(dx, dz); if (L < 1e-5) return; const e = d.est, k0 = Math.exp(-L / 90), q = Math.sqrt(1 - k0 * k0);
    d.n1 = d.n1 * k0 + q * this.gauss() * .02; d.n2 = d.n2 * k0 + q * this.gauss() * 1.9;
    const s = slope(x, z), kk = (d.paceK || 1) * (1 + d.n1 * (wade ? 3 : 1)) * Math.sqrt(1 + Math.min(1, s * s) * .25), [rx, rz] = turn(dx * kk, dz * kk, needleErr(x, z) + d.n2);
    e.x += rx; e.z += rz; e.r = Math.min(150, e.r + L * (wade ? .04 : .013) * (1 + Math.min(1, s)) + L * pull(x, z) * .008); d.Q += L; if (!e.lost && (this.tr = (this.tr || 0) + L) > 24) { this.tr = 0; d.trail.push({ x: e.x, z: e.z, r: 0, leg: d.leg, q: d.Q, k: kindAt(x, z) }); if (d.trail.length > 900) d.trail.splice(0, 100); this.rev += .001; }
  }
  toSheet(rx, rz) { const [a, b] = turn(rx, rz, -this.d.corr); return [ORIGIN.x + a, ORIGIN.z + b]; }
  get me() { const e = this.d.est; const [x, z] = this.toSheet(e.x, e.z); return { x, z, r: e.r, lost: e.lost }; }
  known(id) { if (id === 'camp') return { x: 0, z: 0, sig: 0, ok: true }; const m = this.d.marks[id]; return m && m.ok ? m : null; }
  // Pip is truly standing dx,dz from a known mark: the paces are put right, and the fault is shared out along the walk since the last good place (Bowditch's rule)
  fixAt(kx, kz, sig) {
    const d = this.d, e = d.est, mx = kx - e.x, mz = kz - e.z, off = Math.hypot(mx, mz);
    if (!e.lost && d.Q > 5) { const share = a => { for (const o of a) if (o.leg === d.leg) { const t = o.q / d.Q; o.x += mx * t; o.z += mz * t; o.r = Math.min(o.r, sig + 4 + e.r * .35); } }; share(d.trail); share(Object.values(d.cairns)); share(d.pegs); share(d.spots); share(d.sounds); for (const id in d.marks) { share(d.marks[id].rays); share(d.marks[id].stood); this.solve(id); } }
    e.x = kx; e.z = kz; e.r = sig + 1; e.lost = false; d.leg++; d.Q = 0; this.rev++; return off;
  }
  atCairn(id) { const e = this.d.est; if (e.lost) return; const c = this.d.cairns[id]; if (!c || c.r > e.r) this.d.cairns[id] = { ...this.station() }; }
  carriedTo(id, dx, dz) { const c = this.d.cairns[id] || { x: 0, z: 0, r: 4 }, e = this.d.est; e.x = c.x + dx; e.z = c.z + dz; e.r = c.r + 3; e.lost = false; this.d.leg++; this.d.Q = 0; this.rev++; }
  mark(id) { return this.d.marks[id] ||= { rays: [], stood: [], x: 0, z: 0, sig: 0, ok: false, cross: 0 }; }
  station() { const e = this.d.est; return { x: e.x, z: e.z, r: Math.max(1.5, e.r), leg: this.d.leg, q: this.d.Q }; }
  addRay(id, reading, tx, tz, tag) { const m = this.mark(id), s = this.station(); m.rays = m.rays.filter(r => Math.hypot(r.x - s.x, r.z - s.z) > 14); m.rays.push({ ...s, b: reading, pulled: pull(tx, tz) > 2.5, tag }); if (m.rays.length > 6) m.rays.shift(); this.solve(id); this.rev++; return m; }
  stand(id) { const m = this.mark(id), s = this.station(); if (m.stood.some(o => o.leg === s.leg)) return m; m.stood.push(s); if (m.stood.length > 3) m.stood.sort((a, b) => a.r - b.r).length = 3; this.solve(id); this.rev++; return m; }
  // least squares crossing of all rays and visits
  solve(id) {
    const m = this.d.marks[id]; if (!m) return; const R = m.rays.filter(r => !r.out), P = m.stood; m.cross = 0;
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { let a = Math.abs(angDiff(R[i].b, R[j].b)); if (a > 90) a = 180 - a; m.cross = Math.max(m.cross, a); }
    if (!P.length && (R.length < 2 || m.cross < 4)) { m.ok = false; m.thin = R.length > 1; return; }
    let x = m.x, z = m.z, have = !!(x || z), A, B, C; if (!have) { if (P.length) { x = P[0].x; z = P[0].z; } }
    for (let it = 0; it < 6; it++) { A = B = C = 0; let u = 0, v = 0; for (const r of R) { const [sx, sz] = dirOf(r.b), nx = -sz, nz = sx, dist = have ? Math.max(20, Math.hypot(x - r.x, z - r.z)) : 400, s = r.r * r.r + (dist * .9 * D2R) ** 2 + (r.pulled ? (dist * .3) ** 2 : 0), w = 1 / s, c = nx * r.x + nz * r.z; A += w * nx * nx; B += w * nx * nz; C += w * nz * nz; u += w * nx * c; v += w * nz * c; } for (const p of P) { const w = 1 / (p.r * p.r); A += w; C += w; u += w * p.x; v += w * p.z; } const D = A * C - B * B; if (D < 1e-12) { m.ok = false; return; } x = (u * C - v * B) / D; z = (A * v - B * u) / D; have = true; }
    // behind a station? then the crossing is nonsense
    if (!P.length) for (const r of R) { const [sx, sz] = dirOf(r.b); if ((x - r.x) * sx + (z - r.z) * sz < 0) { m.ok = false; m.thin = true; return; } }
    const D = A * C - B * B, a = C / D, b = -B / D, c = A / D, tr = (a + c) / 2, dt = Math.sqrt(((a - c) / 2) ** 2 + b * b); m.x = x; m.z = z; m.sig = Math.sqrt(tr + dt); m.sig2 = Math.sqrt(Math.max(.2, tr - dt)); m.ax = Math.atan2(tr + dt - a, b || 1e-9);
    m.thin = !P.length && m.cross < 20; m.ok = !m.thin;
  }
  // where three (or two) sights back to known places cross: resection
  resect(L) { let A = 0, B = 0, C = 0, u = 0, v = 0; for (const { id, b } of L) { const k = this.known(id); if (!k) continue; const [sx, sz] = dirOf(b), nx = -sz, nz = sx, c = nx * k.x + nz * k.z, w = 1; A += w * nx * nx; B += w * nx * nz; C += w * nz * nz; u += w * nx * c; v += w * nz * c; } const D = A * C - B * B; if (D < .02) return null; const x = (u * C - v * B) / D, z = (A * v - B * u) / D; let r = 0; for (const { id, b } of L) { const k = this.known(id); if (!k) continue; const [sx, sz] = dirOf(b); r = Math.max(r, Math.abs(-sz * (k.x - x) + sx * (k.z - z))); } return { x, z, fat: r }; }
  addPeg(tx, tz) { const s = this.station(), b = brookAt(tx, tz); this.d.pegs.push({ ...s, s: b.s }); this.d.pegs.sort((a, c) => a.s - c.s); this.rev++; }
  addSpot(tx, tz) { this.d.spots.push({ ...this.station(), h: Math.round((height(tx, tz) + this.gauss() * .8) * 2) / 2 }); this.rev++; }
  addSound(tx, tz, ex, ez, depth) { const s = this.station(); const [a, b] = turn(tx - ex, tz - ez, needleErr(ex, ez)); this.d.sounds.push({ ...s, x: s.x + a, z: s.z + b, h: depth }); this.rev++; }
  // put the needle right: every line on the sheet swings
  correct(deg) { this.d.corr = deg; for (const id in this.d.marks) { for (const r of this.d.marks[id].rays) if (r.pulled) r.out = true; this.solve(id); } this.rev++; }
  // ---- how true is it? (only asked when the sheet is signed)
  brookLine() { const P = this.d.pegs.map(p => this.toSheet(p.x, p.z)); return spline(P); }
  judge() {
    const out = { marks: [], brook: null, relief: null }; for (const t of TARGETS) { const m = this.known(t.id); if (!m || t.id === 'camp' || t.id === 'round') continue; const [x, z] = this.toSheet(m.x, m.z); out.marks.push({ id: t.id, name: PLACE[t.id].name, err: Math.hypot(x - t.x, z - t.z), x, z }); }
    const L = this.brookLine(); if (L.length > 4) { const s0 = this.d.pegs[0].s, s1 = this.d.pegs.at(-1).s; let S = 0, n = 0; for (const q of BROOK) if (q[4] >= s0 && q[4] <= s1) { let D = 1e9; for (let i = 0; i < L.length - 1; i++) D = Math.min(D, segD(q[0], q[1], L[i], L[i + 1])); S += D; n++; } if (n) out.brook = S / n; }
    if (this.d.spots.length) { let S = 0; for (const p of this.d.spots) { const [x, z] = this.toSheet(p.x, p.z); S += Math.abs(height(x, z) - p.h); } out.relief = S / this.d.spots.length; }
    const v = out.marks.map(m => m.err); if (out.brook != null) v.push(out.brook); out.avg = v.length ? v.reduce((a, b) => a + b, 0) / v.length : 999;
    out.grade = out.avg < 15 ? ["A Master's Sheet", 'The Guild will hang it by the door.'] : out.avg < 29 ? ["A Journeyman's Sheet", 'A stranger could walk home by it.'] : out.avg < 48 ? ["A 'Prentice's Sheet", 'True where it matters, bold where it wobbles.'] : ['An Honest First Draft', 'Every line was walked. That is the hard part.']; return out;
  }
}
const segD = (x, z, a, b) => { const vx = b[0] - a[0], vz = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * vx + (z - a[1]) * vz) / (vx * vx + vz * vz + 1e-9))); return Math.hypot(x - a[0] - vx * t, z - a[1] - vz * t); };
export function spline(P, step = 6) { if (P.length < 2) return P.map(p => [...p]); const o = []; for (let i = 0; i < P.length - 1; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(P.length - 1, i + 2)]; for (let k = 0; k < step; k++) { const t = k / step; o.push([0, 1].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); } } o.push([...P.at(-1)]); return o; }
