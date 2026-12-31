// Twelve foes, all from Pip's own sheets. Logic only: each foe carries `st` and `clip` for whoever draws it, `tele` for what it is about to hit.
import { ledge, PLACE, REGIONS, BROOK, MERE, height, waterLevel, regionAt, slope, HALF, pathDist, brookAt } from '../layout.js';
// v walking speed (kept to what the feet can do), near = how close it comes to strike, ring = where it circles while it waits its turn, see = notices Pip
export const KINDS = {
  thornbug: { hp: 5, r: .42, h: .75, see: 11, v: 2.0, near: 1.3, ring: 2.7, cd: 1.5, strike: [.56, .8], dur: 1.4, reach: 1.35 },
  puffcap: { hp: 4, r: .38, h: 1, see: 9.5, v: 1.15, near: 7.5, ring: 5, cd: 3.4, strike: [.6, .7], dur: 1.4, reach: 0 },
  glimmerwing: { hp: 3, r: .4, h: 1.1, see: 11, v: 2.9, near: 4.6, ring: 3.9, cd: 3.4, strike: [.56, .88], dur: 1.25, reach: 6, fly: .9, strafe: 1 },
  bramblehog: { hp: 5, r: .4, h: .85, see: 14, v: 1.55, near: 8.5, ring: 5.5, cd: 1.7, strike: [.95, 2.25], dur: 2.8, reach: 1.1 },
  mosslug: { hp: 5, r: .62, h: 1.35, see: 8, v: .9, near: 1.6, ring: 2.8, cd: 1.5, strike: [.94, 1.2], dur: 1.95, reach: 1.8 },
  snapclaw: { hp: 5, r: .5, h: .95, see: 4.2, v: 2.2, near: 1.3, ring: 2.5, cd: 1.2, strike: [.56, .8], dur: 1.75, reach: 1.45, turn: 1.9, strafe: 2 },
  pondskater: { hp: 3, r: .6, h: .7, see: 14, v: 2.8, near: 4.2, ring: 5, cd: 2, strike: [.56, .82], dur: 1.3, reach: 1.35, strafe: 1 },
  gustling: { hp: 4, r: .42, h: 1, see: 12, v: 1.75, near: 5.6, ring: 4.6, cd: 2.8, strike: [.8, 1.18], dur: 1.6, reach: 6.5 },
  blotling: { hp: 3, r: .4, h: .55, see: 11, v: 2.4, near: 1.15, ring: 2.8, cd: 1.5, strike: [.6, .82], dur: 1.3, reach: 1.25 },
  rootback: { hp: 12, r: 3.2, h: 5.2, see: 60, v: 1.35, near: 9, cd: 1.5, strike: [1.22, 1.45], dur: 2.3, reach: 5, boss: 'Old Rootback', room: 16, fly: .01, head: [4.4, 1.35] },
  gnomon: { hp: 16, r: 1.35, h: 4.6, see: 60, v: 1.6, near: 3.5, cd: 1.0, strike: [.82, 1.05], dur: 2.3, reach: 4, boss: 'The Gnomon', room: 6, turn: 1.1 },
  greatblot: { hp: 16, r: 1.9, h: 5, see: 80, v: 1.35, near: 5, cd: 1.1, strike: [1.06, 1.35], dur: 2.1, reach: 5, boss: 'The Great Blot', room: 17 } };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), rnd = (a, b) => a + Math.random() * (b - a);
const rng = seed => () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
// where each kind lives. list: [{kind, x, z, y?}] from the level; without it, the wood's own places. The three great ones sleep in theirs either way
export function placeFoes(list) {
  const great = add => { add('rootback', PLACE.round.x, PLACE.round.z, { sleep: true, boss: true }); add('gnomon', PLACE.dial.x, PLACE.dial.z, { sleep: true, boss: true }); add('greatblot', PLACE.last.x, PLACE.last.z, { sleep: true, boss: true }); };
  if (list) { const L = [], add = (kind, x, z, o = {}) => L.push({ id: L.length, kind, x, z, home: [x, z], ...o }); great(add); list.forEach((q, i) => { if (!KINDS[q.kind] || KINDS[q.kind].boss) return; const { kind, x, z, home, id, ...o } = q; add(kind, x, z, { ...(kind === 'snapclaw' ? { hide: true } : kind === 'pondskater' ? { wet: true } : {}), ...o, id: 3 + i }); }); return L; }
  const R = rng(4242), L = []; let id = 0; const add = (kind, x, z, o = {}) => { const f = { id: id++, kind, x, z, home: [x, z], ...o }; L.push(f); return f; };
  const dry = (x, z) => waterLevel(x, z) == null && slope(x, z) < .6 && !(ledge(x, z).h > .3 && Math.abs(ledge(x, z).d) < 1) && Math.hypot(x - PLACE.camp.x, z - PLACE.camp.z) > 70;
  const near = (kind, x, z, n, spread) => { let k = 0, t = 0; while (k < n && t++ < 200) { let a = R() * 6.28, r = (.35 + .65 * R()) * spread, X = x + Math.cos(a) * r, Z = z + Math.sin(a) * r; if (kind === 'puffcap' && k) { const b = L[L.length - k]; X = b.x + Math.cos(a) * 1.6; Z = b.z + Math.sin(a) * 1.6; } /* puffcaps live in rings */ if (dry(X, Z)) { add(kind, X, Z, { gi: k, gn: n, gc: [x, z] }); k++; } } };
  near('thornbug', 60, 40, 2, 26); near('thornbug', 232, 34, 2, 22); near('thornbug', 312, -210, 3, 30); near('thornbug', 470, 400, 3, 40); near('thornbug', 340, 400, 2, 30);
  near('gustling', 330, -300, 3, 38); near('gustling', 590, 250, 2, 40); near('gustling', 520, -70, 2, 26);
  near('bramblehog', 60, -330, 3, 36); near('bramblehog', 430, -50, 2, 24); near('bramblehog', -330, -262, 3, 34); near('bramblehog', 640, 100, 2, 34);
  near('mosslug', -92, -590, 2, 26); near('mosslug', -560, -60, 2, 32); near('mosslug', -20, -190, 2, 28); near('mosslug', -120, 300, 1, 18);
  near('puffcap', -590, 30, 4, 36); near('puffcap', -540, 170, 2, 30); near('puffcap', -10, -140, 2, 24); near('puffcap', 300, 60, 2, 24);
  near('glimmerwing', -560, 110, 2, 40); near('glimmerwing', 20, -90, 2, 34); near('glimmerwing', -440, -230, 2, 40); near('glimmerwing', 170, 470, 2, 34);
  near('blotling', -470, -260, 3, 26); near('blotling', -520, -370, 3, 26); near('blotling', 150, 560, 3, 24); near('blotling', 90, 610, 2, 16);
  // on the brook's banks
  const bank = (kind, s, n) => { const q = BROOK.find(b => b[4] >= s); for (let i = 0; i < n; i++) { let t = 0; while (t++ < 60) { const a = R() * 6.28, X = q[0] + Math.cos(a) * (q[2] + 1.5 + R() * 7), Z = q[1] + Math.sin(a) * (q[2] + 1.5 + R() * 7); if (waterLevel(X, Z) == null) { add(kind, X, Z, { hide: true }); break; } } } };
  bank('snapclaw', 360, 2); bank('snapclaw', 640, 2); bank('snapclaw', 980, 2); bank('snapclaw', 1500, 2);
  for (const s of [520, 860, 1390, 1640]) { const q = BROOK.find(b => b[4] >= s); add('pondskater', q[0], q[1], { wet: true }); }
  for (const [x, z] of [[-340, 400], [-350, 440], [-372, 372], [-430, 420]]) add('pondskater', x, z, { wet: true });
  great(add);
  // a few more beside the ways everybody walks, so every kind is met (added last: the numbers of the others are written in saves)
  near('puffcap', -97, -607, 3, 2); near('puffcap', 88, -44, 3, 2); near('glimmerwing', -272, 414, 2, 6); near('glimmerwing', 98, 104, 2, 8); near('mosslug', 236, -238, 1, 6); near('thornbug', 196, 118, 2, 7); near('gustling', 236, -206, 2, 7); near('gustling', 608, -94, 2, 3); bank('snapclaw', 178, 2);
  add('thornbug', 43, -120); add('thornbug', 85, -132); // the first one on the way north: alone, in the open
  return L;
}
const TIP = { gnomon: 'Its face is stone. Go round the back.', snapclaw: 'All shell in front. Get behind it, or wait for it to miss.', mosslug: 'It pulls in its head. Let it bite first.', greatblot: 'Wait for its heart to show.', bramblehog: 'Step aside and let it roll itself dizzy.', blotling: 'Only a puddle now. Wait until it rises.' };
export class Foe {
  constructor(o, game) { Object.assign(this, o); this.g = game; this.k = KINDS[o.kind]; this.info = { ...this.k }; this.hp = this.k.hp; this.yaw = Math.random() * 6.28; this.st = o.sleep ? 'sleep' : o.hide ? 'hide' : 'idle'; this.t = Math.random() * 3; this.cd = 0; this.y = 0; this.vx = this.vz = 0; this.clip = this.st; this.seq = 0; this.spd = 0; this.gone = false; this.side = Math.random() < .5 ? -1 : 1; this.flip = this.glow = this.big = 0; this.ct = 0; this.vy = 0; this.y = o.y ?? 1e4; this.place(); this.hy = this.y; this.x1 = this.x; this.z1 = this.z; }
  tune(j) { if (!j) return; this.J = j; const I = this.info; if (this.kind !== 'bramblehog' && j.strike) { I.strike = j.strike; I.dur = Math.max(this.k.dur, j.clips?.attack || 0); } if (j.radius && !this.k.boss) I.r = j.radius; if (j.height) I.h = j.height; this.base = { strike: I.strike, dur: I.dur }; }
  place() { const w = this.g.world, wl = w.water(this.x, this.z); this.y = this.wet && wl != null ? wl : w.floor(this.x, this.z, this.y + .1, .5); if (this.wing) this.y = this.over1(this.x, this.z); }
  get wing() { return this.k.fly === .9; }
  // a flyer's height: over the highest ground near it, so that it clears a ledge before it gets there
  over1(x, z) { const w = this.g.world; let y = -1e4; for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) y = Math.max(y, w.floor(x + a, z + b, 1e4, 0)); return y; }
  // it stands on the ground, climbs small steps, falls off a brink; never in the air, never in the earth
  settle(dt) { const w = this.g.world; if (this.wet) { this.y = w.water(this.x, this.z) ?? this.y; return; } if (this.wing) { const t = this.over1(this.x, this.z); this.y += (t - this.y) * Math.min(1, dt * (t > this.y ? 7 : 2.5)); return; } const f = w.floor(this.x, this.z, this.y + .1, .5); if (this.boss) { this.y = Math.abs(f - this.y) > 3 ? f : this.y + (f - this.y) * Math.min(1, dt * 9); return; } if (f >= this.y - .05) { if (this.vy < -4) { this.sq = .8; this.g.fx('scuff', this); } this.vy = 0; this.y = f - this.y > .7 ? f : this.y + (f - this.y) * Math.min(1, dt * 18); return; } this.vy -= 17.3 * dt; this.y = Math.max(f, this.y + this.vy * dt); }
  set(st, clip) { this.st = st; this.t = 0; this.did = 0; this.clip = clip || st; this.seq++; this.tele = null; if (st !== 'attack') { this.big = 0; this.glow = 0; } }
  play(c) { if (this.clip !== c) { this.clip = c; this.seq++; } }
  // Rootback is a body and a head, both solid: dist() is measured so that dist - r is the gap to whichever is nearer
  headOut() { return this.k.head && !['sleep', 'shell', 'wake'].includes(this.st); }
  dist() { const p = this.g.p, d = Math.hypot(p.x - this.x, p.z - this.z); if (!this.headOut()) return d; const [f, r] = this.k.head; return Math.min(d, Math.hypot(p.x - this.x - Math.sin(this.yaw) * f, p.z - this.z - Math.cos(this.yaw) * f) - r + this.info.r); }
  solid() { const p = this.g.p, out = (x, z, R) => { const dx = p.x - x, dz = p.z - z, d = Math.hypot(dx, dz) || .01; if (d < R) { p.x = x + dx / d * R; p.z = z + dz / d * R; } }, [f, r] = this.k.head; if (this.headOut()) { const s = Math.sin(this.yaw), c = Math.cos(this.yaw), hx = this.x + s * f, hz = this.z + c * f, dx = p.x - hx, dz = p.z - hz; let F = dx * s + dz * c, S = dx * c - dz * s; if (Math.hypot(F, S) < r + .3) { if (F < .2) { S = (S < 0 ? -1 : 1) * (r + .32); p.x = hx + s * F + c * S; p.z = hz + c * F - s * S; } else out(hx, hz, r + .3); } } /* never pinned under the chin */ out(this.x, this.z, this.info.r + (this.headOut() ? .3 : .75)); }
  aim() { const p = this.g.p; return Math.atan2(p.x - this.x, p.z - this.z); }
  face(a, k = 1) { const m = (this.k.turn || (this.boss ? 1.2 : 5)) * this.dt; this.yaw += Math.max(-m, Math.min(m, wrap(a - this.yaw) * Math.min(1, k))); }
  go(a, v, dt) { let X = this.x + Math.sin(a) * v * dt, Z = this.z + Math.cos(a) * v * dt; if (this.boss && this.k.room) { const dx = X - this.home[0], dz = Z - this.home[1], d = Math.hypot(dx, dz), R = this.k.room; if (d > R) { X = this.home[0] + dx / d * R; Z = this.home[1] + dz / d * R; } } const w = this.g.world, wl = w.water(X, Z), wet = wl != null && wl - w.height(X, Z) > .25; if (this.wet ? !wet : wet && this.kind !== 'gustling' && this.kind !== 'glimmerwing' && !this.boss) { return false; } const q = { x: X, y: this.y, z: Z }; if (this.wet || this.boss) { this.x = X; this.z = Z; return true; } const hit = w.collide(q, this.info.r * .8, this.wing ? 3.4 : .45, this.info.h); if (!this.wing) { const f = w.floor(q.x, q.z, this.y + .1, .5); if (f > this.y + .5) return false; if (f < this.y - .55 && this.vy === 0) { const D = this.y - f, bold = this.kx || this.kz || ['chase', 'attack', 'flee', 'stun', 'hurt', 'splat'].includes(this.st) && this.g.p.y < this.y - .8; if (D > 3.1 || !bold || w.water(q.x, q.z) != null) return false; } } this.x = q.x; this.z = q.z; return !hit; }
  // walk where it looks; strafers keep their eyes on Pip. The crab goes sideways, as crabs do
  walk(a, v, dt, k = 5) { if (this.k.strafe === 2) { const s = Math.sin(a - this.yaw) >= 0 ? 1 : -1; this.face(a - s * 1.57, dt * k); return this.go(this.yaw + s * 1.57, v, dt); } if (this.k.strafe) { this.face(this.aim(), dt * k); return this.go(a, v, dt); } this.face(a, dt * k); return this.go(this.yaw, v * Math.max(.25, Math.cos(wrap(a - this.yaw))), dt); }
  get soft() { // can a blow hurt it now, and from this side?
    const s = this.st, t = this.t, S = this.info.strike, back = Math.cos(this.aim() - this.yaw) < .3;
    switch (this.kind) {
      case 'bramblehog': return !(s === 'attack' && this.mode === 'roll' && t > .3 && t < S[1] + .15);
      case 'mosslug': return s === 'attack' || s === 'stun' || s === 'hurt' || s === 'guard' && t > 1.75;
      case 'snapclaw': return s !== 'hide' && (back || s === 'stun' || s === 'hurt' || s === 'attack' && t > S[1]);
      case 'blotling': return s !== 'splat' || t > .95;
      case 'gnomon': return s !== 'wake' && (back || s === 'stun');
      case 'greatblot': return s === 'open' && t > .35 && t < this.openT - .3;
      case 'rootback': return s !== 'shell' && s !== 'friend' && s !== 'sleep' && s !== 'wake'; }
    return true; }
  hit(n, fx, fz) {
    const g = this.g, s = this.st, k = this.kind; if (s === 'sleep' || s === 'faint' || s === 'friend' || s === 'wake') return 0;
    if (s === 'hide') { this.set('alert'); g.sfx('pip_sword_clink'); g.fx('spark', this); return -1; }
    if (!this.soft) { g.sfx('pip_sword_clink'); g.fx('spark', this); this.sq = .35; if (k === 'mosslug' && s !== 'guard') this.set('guard'); if (k === 'mosslug' && s === 'guard' && this.t > .5 && this.t < 1.2) this.t = .6; this.clinks = (this.clinks || 0) + 1; if (this.clinks === 2 && !g.s.tip?.[k]) { (g.s.tip ||= {})[k] = 1; if (TIP[k]) g.toast(TIP[k]); } return -1; }
    const wind = s === 'attack' && this.t < this.info.strike[0] && this.t > .12, a = Math.atan2(fx, fz);
    if (wind && (k === 'thornbug' || k === 'gustling')) n++; // reared up: its belly is soft
    this.bore = 0; this.hp -= n; g.sfx('pip_sword_hit'); g.fx('hit', this, { a }); this.flash = 1; this.sq = 1; this.frz = n > 1 ? .1 : .06; if (n > 1) g.shake(.22);
    if (this.hp <= 0) { this.down(a); return 1; }
    if (this.boss) { this.phase(); return 1; }
    this.kx = Math.sin(a) * (n > 1 ? 6.5 : 4.6); this.kz = Math.cos(a) * (n > 1 ? 6.5 : 4.6);
    if (wind && k === 'thornbug') { this.set('stun', 'move'); this.stunT = 1.9; this.over = 1; g.fx('leaves', this); return 1; }
    if (wind && k === 'gustling') { this.set('stun', 'dizzy'); this.stunT = 2.5; this.kx *= 2.6; this.kz *= 2.6; this.whizz = .7; g.sfx('gust', this); g.fx('pop', this); return 1; }
    if (wind && k === 'glimmerwing') { this.set('stun', 'perch'); this.stunT = 1.9; return 1; }
    if (s === 'stun') { this.t = Math.max(this.t, (this.stunT || 2) - 1.1); return 1; }
    this.row = g.t - (this.rowAt ?? -9) < 1.3 ? (this.row || 0) + 1 : 1; this.rowAt = g.t; if (this.row >= 2 && k !== 'mosslug') { this.row = 0; this.kx *= 1.75; this.kz *= 1.75; this.cd = Math.min(this.cd, .45); }
    this.set('hurt'); return 1; }
  phase() { // the great ones change their mind as they tire
    const g = this.g, q = this.hp / (this.max || this.k.hp);
    if (this.kind === 'rootback' && this.hp <= this.k.hp / 2 && !this.shelled) { this.shelled = true; g.shots = []; this.set('shell'); g.shake(.6); g.sfx('wall_break', this); g.fx('leaves', this); g.toast('He pulls in his head. Something is moving in his oak!'); this.hogs = [0, 1].map(i => g.spawn('bramblehog', this.x + Math.cos(i * 3.1 + .6) * 6.5, this.z + Math.sin(i * 3.1 + .6) * 6.5, { summoned: true, st0: 'alert' })); }
    if (this.kind === 'gnomon') { const n = q <= .34 ? 2 : q <= .67 ? 1 : 0; if (n > (this.wave || 0)) { this.wave = n; g.shake(.5); g.sfx('bell'); g.fx('dust', this); g.toast(n === 1 ? 'It hears you behind it now. When it spins, keep clear.' : 'Its hour is nearly up. The shadow runs fast.'); if (this.st !== 'attack') { this.set('hurt'); } } }
    if (this.kind === 'greatblot') { const n = q < .33 ? 2 : q < .66 ? 1 : 0; if (n > (this.wave || 0)) { this.wave = n; for (let i = 0; i < 2; i++) g.spawn('blotling', this.x + (i ? 5 : -5), this.z + 3, { summoned: true, st0: 'alert' }); g.shake(.5); g.fx('ink', this); g.toast(n === 1 ? 'It sheds two little ones, and starts to sweep.' : 'Its heart burns hot. It strikes twice now.'); } } }
  down(a) { const g = this.g; this.kx = this.kz = 0; if (this.kind === 'rootback') { if (!this.shelled) { this.hp = 1; this.phase(); return; } this.hp = 0; this.tame = 1; g.shots = []; this.set('friend'); g.sfx('find_big'); g.fx('heal', this); return; }
    if (!this.boss && a != null) { this.kx = Math.sin(a) * 4; this.kz = Math.cos(a) * 4; } const c = { greatblot: 'dissolve', gnomon: 'kneel' }[this.kind]; this.set('faint', c); this.over = 0; g.sfx(this.boss ? 'wall_break' : 'foe_poof', this); if (this.blot != null) { g.sv.d.blots = g.sv.d.blots.filter(b => b.id !== this.blot); g.sv.rev++; g.toast('The piece it drank is back on your sheet.'); } if (this.boss) { g.shots = []; g.shake(1); for (const f of g.foes) if (f.summoned && f.st !== 'faint') f.set('faint'); } else { g.fainted(this); g.fly = null; } }
  // only what stands at its own height can be bitten: a jump clears a small foe, a ledge is out of reach
  hurtPip(n = 1, kx, kz) { const p = this.g.p, up = p.y - this.y; if (this.boss ? up > 1.5 && p.on === false : up > Math.min(1.1, this.info.h * .8) + (this.wing ? .9 : 0) || up < -1.4) return false; const a = kx == null ? Math.atan2(p.x - this.x, p.z - this.z) : Math.atan2(kx, kz); return this.g.hurtPip(n, Math.sin(a), Math.cos(a), this); }
  turnOK() { const g = this.g; let n = 0; for (const f of g.foes) if (f !== this && f.st === 'attack' && !f.k.boss) n++; const E = g.boss ? 0 : g.green; return n < (g.boss || E > 0 ? 1 : 2) && g.t - (g.lastAtk ?? -9) > .55 + 1.5 * E; }
  update(dt) {
    const g = this.g, I = this.info; this.dt = dt; if (this.flash) this.flash = Math.max(0, this.flash - dt * 5); if (this.sq) this.sq = Math.max(0, this.sq - dt * 4.5); if (this.frz > 0) { this.frz -= dt; return; }
    this.slo = this.st === 'attack' && !this.boss && this.t < this.info.strike[0] ? 1 - .42 * g.green : 1; this.t += dt * this.slo; this.cd -= dt; const d = this.dist(), x0 = this.x, z0 = this.z; this.flip += ((this.over && this.st === 'stun' ? 1 : 0) - this.flip) * Math.min(1, dt * 11);
    let kn = 0; if (this.kx || this.kz) { kn = 1; this.go(Math.atan2(this.kx, this.kz), Math.hypot(this.kx, this.kz), dt); const f = Math.exp(-dt * (this.whizz > 0 ? 3 : 7)); this.kx *= f; this.kz *= f; if (this.whizz > 0) { this.whizz -= dt; this.yaw += dt * 21; } if (Math.abs(this.kx) + Math.abs(this.kz) < .1) this.kx = this.kz = 0; }
    if (this.k.head) this.solid(); if (d < 26 && !this.boss && this.st !== 'hide' && this.st !== 'faint') this.apart(dt); const x1 = this.x, z1 = this.z; this.think(dt, d); this.settle(dt); const mx = this.x - x1, mz = this.z - z1, sp = Math.hypot(mx, mz) / dt; this.spd += (Math.min(sp, 12) - this.spd) * Math.min(1, dt * 12); this.dir = this.k.strafe === 2 && mx * Math.cos(this.yaw) - mz * Math.sin(this.yaw) < 0 ? -1 : 1; }
  apart(dt) { for (const f of this.g.foes) { if (f === this || f.st === 'faint' || f.gone) continue; const dx = this.x - f.x, dz = this.z - f.z, R = this.info.r + f.info.r + (this.k.fly ? .5 : .12); if (Math.abs(dx) > R || Math.abs(dz) > R) continue; const D = Math.hypot(dx, dz) || .01; if (D < R) this.go(Math.atan2(dx, dz || .01), Math.min(3, (R - D) * 6), dt); } }
  think(dt, d) {
    const g = this.g, I = this.info, t = this.t;
    switch (this.st) {
      case 'sleep': return;
      case 'friend': if (this.stroll) { const L = this.lead; let v = .7, a = this.way + Math.sin(this.t * .5) * .25; if (this.t > 26) { v = 0; if (this.t > 60 && d > 45) { this.gone = true; return; } } if (L) { const dx = L.x - Math.sin(L.yaw) * 1.05 - this.x, dz = L.z - Math.cos(L.yaw) * 1.05 - this.z, D = Math.hypot(dx, dz); a = Math.atan2(dx, dz); v = D < .12 ? 0 : clamp(D * 2.4, .3, 2.2); } this.clip = v ? 'move' : 'idle'; if (v) { this.face(a, dt * 6); this.go(this.yaw, v, dt); } return; } if (this.tame && t > 2.6) { this.tame = 0; g.fainted(this); } return;
      case 'hide': if (this.sulk > 0) { this.sulk -= dt; return; } if (d < I.see && !g.safe) { this.set('alert', 'pop'); g.sfx('foe_alert', this); } return;
      case 'faint': { const T = { greatblot: 3.3, gnomon: 3.6 }[this.kind] || 2.35; if (!this.boss && !this.flew && t > T - .5) { this.flew = 1; g.fly = { kind: this.kind, x: this.x, y: this.y + .5, z: this.z, at: g.t }; } if (t > T) { this.gone = true; if (this.boss) g.fainted(this); } return; }
      case 'shell': this.clip = t < .8 ? 'shell' : 'tucked'; if (this.hogs && !this.hogs.some(h => !h.gone && h.st !== 'faint')) { this.hogs = null; this.set('hurt', 'untuck'); this.long = 1.2; this.cd = .6; g.toast('Out comes his head again. He is tired. One more push!'); } return;
      case 'hurt': if (t > (this.long || .42)) { this.long = 0; if (this.kind === 'blotling' && d < 4) { this.set('splat'); this.la = this.aim() + this.side * .5; return; } if (this.kind === 'puffcap') return this.flee(1.5); if (this.kind === 'snapclaw' && this.hp === 1 && !this.hid) { this.hid = 1; this.sulk = 2.2; this.set('hide'); return; } this.set('chase'); this.cd = Math.min(this.cd, .5); } return;
      case 'stun': if (t > .5 && (this.clip === 'uncurl' || this.clip === 'hurt')) this.play('idle'); if (t > (this.stunT || 2.2)) { this.over = 0; this.set('chase'); this.cd = .7; } return;
      case 'guard': this.play(t < .55 ? 'guard' : t < 1.6 ? 'guarded' : 'unguard'); if (t > 2.45) { this.set('chase'); this.cd = 0; } return;
      case 'splat': // a puddle that slips round behind you, then rises
        if (t < .75) { this.yaw = this.la; this.go(this.la, t < .15 ? 0 : 4.2, dt); } else { this.face(this.aim(), 1); this.play('rise'); } if (t > 1.65) { this.set('chase'); this.cd = 0; } return;
      case 'open': { const T = this.openT; this.play(t < 1.1 ? 'open' : t < T - .8 ? 'opened' : 'close'); this.glow = t < T - .5 ? 1 : 0; if (t > T) { this.set('chase'); this.cd = .5; } return; }
      case 'wake': if (this.kind === 'rootback' && t > 1 && !this.did) { this.did = 1; g.shake(.8); g.fx('leaves', this); g.fx('dust', this); } if (t > ({ rootback: 3, gnomon: 2.5 }[this.kind] || 1.6)) { this.set('chase'); this.cd = .8; } return;
      case 'alert': this.face(this.aim(), dt * 8); if (t > .62) { this.set('chase'); this.cd = rnd(.2, .9); } return;
      case 'flee': { if (this.t > this.fleeT || d > 13) { this.set('chase'); this.cd = Math.max(this.cd, .6); return; } this.clip = 'move'; if (this.t < this.fleeT - .5) { if (!this.walk(this.aim() + Math.PI + Math.sin(g.t * 1.7 + this.id) * .6, I.v * (this.kind === 'puffcap' ? 1.05 : 1.15), dt)) this.side = -this.side; } else { this.clip = 'idle'; this.face(this.aim(), dt * 6); } return; }
      case 'idle': return this.live(dt, d);
      case 'chase': return this.hunt(dt, d);
      case 'attack': return this.strike(dt, d); } }
  flee(T) { this.set('flee', 'move'); this.fleeT = T; }
  // ---- what they do when nobody bothers them
  live(dt, d) {
    const g = this.g, I = this.info, k = this.kind; if (this.calmT > 0) this.calmT -= dt; if (d > 60 && Math.abs(this.y - this.hy) > 1 && !this.stroll) { this.x = this.home[0]; this.z = this.home[1]; this.y = this.hy; return; } /* off its own shelf: back home once nobody looks */ if (d < (this.calmT > 0 ? 1.6 : I.see) && Math.abs(g.p.y - this.y) < 4 && !g.safe) { this.set(this.boss ? 'wake' : 'alert', k === 'blotling' && this.puddle ? 'rise' : null); this.puddle = 0; g.sfx('foe_alert', this); return; }
    const H = this.home, hx = H[0] - this.x, hz = H[1] - this.z, hd = Math.hypot(hx, hz); this.busy = 0;
    if (k === 'puffcap' && this.gn > 1 && hd < 14) { // a ring dance round nothing at all
      if (!this.rc) { const w = g.world, c = this.gc; let bx = H[0], bz = H[1]; const b = g.foes.find(f => f.kind === k && f.gc && f.gc[0] === c[0] && f.gc[1] === c[1] && f.gi === 0); if (b) { bx = b.home[0]; bz = b.home[1]; } this.rc = [bx, bz]; H[0] = bx; H[1] = bz; }
      const T = g.t % 11, R = .75 + this.gn * .36, a = this.gi / this.gn * 6.283 + (T < 5 ? T : 10 - T > 0 && T > 6 ? 11 - T : 5) * .42, X = this.rc[0] + Math.sin(a) * R, Z = this.rc[1] + Math.cos(a) * R, D = Math.hypot(X - this.x, Z - this.z); if (D > .25) { this.clip = 'move'; this.walk(Math.atan2(X - this.x, Z - this.z), Math.min(1.1, D * 3), dt, 6); } else { this.clip = 'idle'; this.face(Math.atan2(this.rc[0] - this.x, this.rc[1] - this.z), dt * 5); } return; }
    if (k === 'glimmerwing') { // round the honeysuckle
      if (!this.rc) { let b = null, B = 45; for (const n of g.nect || []) { const q = Math.hypot(n.x - H[0], n.z - H[1]); if (q < B) { B = q; b = n; } } this.rc = b ? [b.x, b.z] : [H[0], H[1]]; } const a = Math.atan2(this.x - this.rc[0], this.z - this.rc[1]) + .7 * this.side, R = 2.1 + Math.sin(g.t * .7 + this.id) * .6, X = this.rc[0] + Math.sin(a) * R, Z = this.rc[1] + Math.cos(a) * R, h = Math.atan2(X - this.x, Z - this.z); this.clip = 'move'; this.face(h, dt * 4); if (!this.go(h, 1.3, dt)) this.side = -this.side; return; }
    if (k === 'pondskater') { // push, glide, push, glide
      const q = (g.t * .55 + this.id * .37) % 1; if (q < .06 && !this.push) { this.push = 1; this.wa = hd > 9 ? Math.atan2(hx, hz) : (this.wa ?? this.yaw) + rnd(-1, 1); } if (q > .5) this.push = 0; this.face(this.wa ?? this.yaw, dt * 3); const v = 2.6 * Math.exp(-q * 3.2); if (!this.go(this.yaw, v, dt)) this.wa = Math.atan2(hx, hz) + rnd(-.5, .5); this.clip = q < .45 ? 'move' : 'idle'; return; }
    if (k === 'blotling' && d < 24 && Math.cos(Math.atan2(this.x - g.p.x, this.z - g.p.z) - g.p.yaw) > .4) { this.puddle = 1; this.clip = 'splat'; return; } this.puddle = 0;
    if (this.t > (this.wait || 3)) { this.wait = rnd(2.4, 6); this.t = 0; this.wa = Math.random() < .62 ? hd > 5 ? Math.atan2(hx, hz) + rnd(-.6, .6) : this.yaw + rnd(-1.6, 1.6) : null; if (k === 'blotling') { let B = 1e9; for (let i = 0; i < 8; i++) { const a = i * .785, q = pathDist(this.x + Math.sin(a) * 3, this.z + Math.cos(a) * 3) + (Math.abs(wrap(a - this.yaw)) > 1.8 ? 2 : 0) + (hd > 14 && Math.cos(a - Math.atan2(hx, hz)) < 0 ? 30 : 0); if (q < B) { B = q; this.wa = a; } } } }
    if (this.wa != null && this.t < 2.1) { this.clip = 'move'; if (!this.walk(this.wa, I.v * (k === 'blotling' ? .6 : .45), dt, 3)) this.wa += 1.4 * this.side; return; }
    this.clip = 'idle'; if (d < I.see * 1.7 && this.t > 2.2 && k !== 'mosslug') { this.face(this.aim(), dt * 2.5); return; } // it stops and looks over at Pip
    if (k === 'thornbug' || k === 'bramblehog' || k === 'mosslug') this.busy = 1; if (k === 'gustling' && this.t > 2.2) { this.busy = 2; this.clip = 'move'; if (Math.random() < dt * 5) g.fx('bath', this); } }
  // ---- Pip is here: come near, circle, hesitate, take turns
  hunt(dt, d) {
    const g = this.g, I = this.info, k = this.kind, a = this.aim(), home = Math.hypot(this.x - this.home[0], this.z - this.home[1]);
    if (!this.boss && !this.summoned && (home > 42 || d > I.see * 2.4 || g.safe)) { this.set('idle'); this.rc = null; this.wait = 4; this.wa = Math.atan2(this.home[0] - this.x, this.home[1] - this.z); if (!g.safe && d > 12) this.hp = this.k.hp; return; }
    if (this.boss) return this.stalk(dt, d, a); if ((this.bore = (this.bore || 0) + dt) > 13) { this.bore = 0; this.calmT = 45; this.set('idle'); this.wait = 4; this.wa = a + Math.PI; return; } // it cannot get at Pip: it loses interest
    const dy = g.p.y - this.y, far = !this.wing && dy > 1.2 && g.p.on !== false; if (dy < -1.1 && !this.wing) { this.clip = 'move'; if (!this.walk(a, I.v, dt)) { this.clip = 'idle'; this.face(a, dt * 6); } return; } /* Pip is below: down after him, one shelf at the most */ const ready = this.cd <= 0 && !far && this.turnOK(), out = k === 'pondskater' && !this.g.world.water(g.p.x, g.p.z) && d > 5.5; let R = I.ring;
    if (ready && !out) { if (d < I.near && Math.abs(wrap(a - this.yaw)) < (this.k.strafe === 2 ? .9 : .5) && !(k === 'puffcap' && d > 2.2 && d < 3.4 && Math.random() < .5)) return this.attack(d); if (d > I.near * .92) { this.clip = 'move'; if (!this.k.strafe || k !== 'snapclaw' || d > 2.4) { if (!this.walk(a + Math.sin(g.t * .9 + this.id * 2) * (d > 5 ? .3 : .05), I.v * 1.12, dt)) this.walk(a + 1.25 * this.side, I.v, dt); } else { this.face(a, dt * 7); this.go(a, I.v * .5, dt); } return; } this.clip = 'idle'; this.face(a, dt * 7); return; }
    if (d > R + 1.6 && !out) { this.clip = 'move'; if (!this.walk(a + Math.sin(g.t * .9 + this.id * 2) * .35, I.v, dt)) { this.side = -this.side; this.walk(a + 1.25 * this.side, I.v, dt); } return; }
    this.ct -= dt; if (this.ct <= 0) { this.pause = !this.pause; this.ct = this.pause ? rnd(.45, 1.1) : rnd(.7, 1.7); if (!this.pause && Math.random() < .35) this.side = -this.side; }
    if (this.pause && d > R * .55) { this.clip = 'idle'; this.face(a, dt * 6); return; }
    this.clip = 'move'; const h = a + this.side * (1.57 + clamp((R - d) * .55, -.9, .95)); if (!this.walk(h, I.v * (d < R * .6 ? 1.1 : .75), dt)) this.side = -this.side; }
  attack(d) {
    const g = this.g, I = this.info, B = this.base || this.k; this.mode = null; I.strike = B.strike; I.dur = B.dur; this.set('attack'); this.bore = 0; this.cd = I.cd + Math.random() * .8; g.lastAtk = g.t; this.la = this.aim();
    if (this.kind === 'bramblehog') { this.mode = d < 1.5 && !this.butted ? 'butt' : 'roll'; this.butted = this.mode === 'butt'; I.strike = this.butted ? [.54, .86] : [.95, 2.25]; I.dur = this.butted ? 1.35 : 2.8; if (!this.butted) this.clip = 'curl'; }
    if (this.kind === 'puffcap') this.mode = d < 3 ? 'ring' : 'lob'; }
  strike(dt, d) {
    const g = this.g, I = this.info, [a, b] = I.strike, t = this.t, on = t >= a && t <= b, p = g.p, k = this.kind; if (t < a - .14 && !(k === 'bramblehog' && this.mode === 'roll')) this.face(this.aim(), dt * 5); const front = Math.cos(wrap(this.aim() - this.yaw));
    if (this.boss) return this.great(dt, d, front);
    switch (k) {
      case 'thornbug': if (on) this.go(this.yaw, 1.6, dt); break;
      case 'bramblehog': if (this.mode === 'roll') { this.clip = t < .5 ? 'curl' : t < b ? 'roll' : 'uncurl'; if (t < a) { this.face(this.aim(), dt * 9); if (t > .55 && Math.random() < dt * 14) g.fx('scuff', this); this.v = 2.2; } else if (t < b) { this.v = Math.min(7.6, this.v + dt * 16); if (d > 1.4 && front > .2) this.yaw += clamp(wrap(this.aim() - this.yaw), -1, 1) * dt * 1.1; if (Math.random() < dt * 9) g.fx('scuff', this); if (!this.go(this.yaw, this.v, dt) && t > a + .12) { this.set('stun', 'uncurl'); this.stunT = 2.7; this.kx = -Math.sin(this.yaw) * 3.5; this.kz = -Math.cos(this.yaw) * 3.5; g.sfx('wall_break', this); g.shake(.3); g.fx('leaves', this); return; } if (!this.did && d < I.reach) { this.did = 1; if (this.hurtPip(1, Math.sin(this.yaw), Math.cos(this.yaw))) this.t = b; } } if (t > b + .5) { this.set('stun', 'idle'); this.stunT = this.did ? .5 : 1.25; } return; } break;
      case 'pondskater': if (on) this.go(this.yaw, 7, dt); if (on && !this.did && p.wade > .45 && d < I.reach + .3) { // out of his depth: it shoves him back to the shallows, where he can stand and fight
          this.did = 1; let B = 1e9, q = this.yaw; for (let i = 0; i < 12; i++) { const h = i * .5236, D = g.depth(p.x + Math.sin(h) * 3.5, p.z + Math.cos(h) * 3.5, p.y + 1) * 2 + g.depth(p.x + Math.sin(h) * 7, p.z + Math.cos(h) * 7, p.y + 1); if (D < B) { B = D; q = h; } } p.kx = Math.sin(q) * 13; p.kz = Math.cos(q) * 13; g.sfx('splash', this); g.fx('lead', p); g.shake(.25); } break;
      case 'puffcap': if (on && !this.did) { this.did = 1; g.sfx('mushroom_bounce', this); if (this.mode === 'ring') { g.shots.push({ kind: 'spore', x: this.x, y: this.y, z: this.z, tx: this.x, tz: this.z, x0: this.x, z0: this.z, t: 1.7, T: .01 }); } else { const m = g.moveV || p, L = .35; g.shots.push({ kind: 'spore', x: this.x, y: this.y + 1, z: this.z, tx: p.x + Math.sin(p.yaw) * p.speed * L, tz: p.z + Math.cos(p.yaw) * p.speed * L, t: 0, T: 1.35 + .55 * g.green, x0: this.x, z0: this.z }); } } break;
      case 'glimmerwing': this.glow = t < a ? t / a * .5 : clamp(1.5 - (t - a) * 3, 0, 1.4); if (on && !this.did) { this.did = 1; g.fx('flash', this); if (d < I.reach && Math.cos(Math.atan2(this.x - p.x, this.z - p.z) - p.yaw) > .1 && !(p.st === 'roll' && p.t < .44)) { g.dazzle = 1; g.sv.d.est.r += 8; g.sv.rev++; g.toast((g.s.tip ||= {}).moth ? 'Dazzled! You lose count of your paces.' : 'Dazzled! Turn your back when the wings light up.', 'count'); g.s.tip.moth = 1; for (const f of g.foes) if (f !== this && f.st === 'idle' && Math.hypot(f.x - this.x, f.z - this.z) < 24) f.set('alert'); } } break;
      case 'gustling': this.big = t < a ? clamp(t / a, 0, 1) : 0; if (on) { if (!this.did) { this.did = 1; g.sfx('gust', this); g.fx('gust', this); g.shake(.18); } if (d < I.reach && Math.abs(p.y - this.y) < 1.6 && front > .75 && !p.safe && !(p.st === 'roll' && p.t < .44)) { p.kx += Math.sin(this.yaw) * 42 * dt * (1.25 - d / I.reach); p.kz += Math.cos(this.yaw) * 42 * dt * (1.25 - d / I.reach); if (this.did === 1) { this.did = 2; g.sv.d.est.r += 6; if (d < 2.2) this.hurtPip(1); if (g.loose.length) { g.scatter(); } } } } break;
      case 'blotling': if (on && !this.did && d < I.reach + .1 && front > .3) { this.did = 1; if (this.hurtPip(1)) { if (this.blot == null && !this.summoned) this.blot = g.steal(this.id); this.sly = 1; } } break;
    }
    if (on && !this.did && d < I.reach && front > .35 && ['thornbug', 'mosslug', 'snapclaw', 'pondskater', 'bramblehog'].includes(k)) { this.did = 1; this.hurtPip(1); }
    if (t > I.dur) { if (k === 'glimmerwing') return this.flee(2.4); if (k === 'puffcap') return d < 4 ? this.flee(1.6) : this.set('chase'); if (this.sly) { this.sly = 0; return this.flee(2.6); } if (k === 'pondskater') return this.flee(1.1); this.set('chase'); } }
  // ---- the three great ones
  stalk(dt, d, a) {
    const g = this.g, I = this.info, k = this.kind; this.clip = 'move'; if (k === 'gnomon') this.shadow(dt); const front = Math.abs(wrap(a - this.yaw)), n = this.wave || 0;
    this.face(a, dt * 4); if (k === 'gnomon' && front > 1.7 && d < 3.6 && this.cd <= .2 && n > 0) return this.swing('spin'); const stop = { rootback: 4.2, gnomon: 2.9, greatblot: 3.8 }[k]; if (d > stop && front < 1.2) { if (!this.go(this.yaw, I.v * (k === 'greatblot' && n ? 1.2 : 1), dt)) this.yaw += dt; } else if (front < .3) this.clip = 'idle';
    if (this.cd <= 0 && front < (k === 'gnomon' ? 1.45 : .55)) { this.n = (this.n || 0) + 1; if (k === 'gnomon' && d < I.near) return this.swing('pound'); if (k === 'rootback' && d < 13) return this.swing(this.shelled && (this.n % 2 || d > 9) ? 'ram' : 'stomp'); if (k === 'greatblot') { if (d > 7.5 || n && this.n % 4 === 0) { if (d < 24) return this.swing('drip'); } else if (n && this.n % 3 === 2) return this.swing('sweep'); else if (d < I.near + .4) return this.swing('slam'); } } }
  swing(m) {
    const I = this.info, E = this.J?.extra || {}, C = this.J?.clips || {}, k = this.kind; this.mode = m; this.set('attack', { slam: 'attack', pound: 'attack', stomp: 'attack', drip: 'drip' }[m] || m); this.la = this.aim();
    const S = { pound: E.poundStrike || [.82, 1.05], spin: E.spinStrike || [.8, 1.45], stomp: E.stompStrike || [1.22, 1.45], ram: E.ramStrike || [.78, 1.05], slam: E.slamStrike || [1.06, 1.35], sweep: E.sweepStrike || [.9, 1.25], drip: [E.spitAt || .74, 1.0] }[m]; I.strike = m === 'ram' ? [S[0], S[0] + .5] : S;
    I.dur = { pound: this.wave > 1 && !this.twice ? 1.2 : 2.15, spin: 2.05, stomp: 2.3, ram: 1.7, slam: this.wave > 1 && !this.twice ? 1.65 : 1.95, sweep: 2.0, drip: 1.35 }[m];
    this.tele = { pound: { kind: 'disc', f: 1.9, r: 2.1 }, spin: { kind: 'disc', f: 0, r: 3.3 }, stomp: { kind: 'disc', f: 2.6, r: 3 }, ram: { kind: 'lane', f: 2, r: 1.75, len: 10.5 }, slam: { kind: 'disc', f: 2.7, r: 2.6 }, sweep: { kind: 'arc', f: 0, r: 4.6, w: 1.35 } }[m] || null; if (this.tele) Object.assign(this.tele, { T: I.strike[0], k }); }
  inTele() { const T = this.tele, p = this.g.p; if (!T) return false; const dx = p.x - this.x, dz = p.z - this.z, s = Math.sin(this.yaw), c = Math.cos(this.yaw), F = dx * s + dz * c, S = dx * c - dz * s; if (p.on === false && p.y > this.y + 1) return false; if (T.kind === 'disc') return Math.hypot(F - T.f, S) < T.r; if (T.kind === 'arc') return Math.hypot(F, S) < T.r && Math.abs(Math.atan2(S, F)) < T.w; return F > 0 && F < T.f + T.len && Math.abs(S) < T.r; }
  great(dt, d, front) {
    const g = this.g, I = this.info, [a, b] = I.strike, t = this.t, m = this.mode, k = this.kind; if (k === 'gnomon' && m !== 'spin') this.shadow(dt); if (this.tele) this.tele.t = t;
    if (t >= a && !this.did) { this.did = 1; const at = { x: this.x + Math.sin(this.yaw) * (this.tele?.f || 0), z: this.z + Math.cos(this.yaw) * (this.tele?.f || 0), y: this.y, info: { h: .4 }, kind: k, yaw: this.yaw };
      if (m === 'stomp') { g.shake(1); g.sfx('wall_break', this); g.fx('dust', at); g.fx('leaves', at); if (this.inTele()) this.hurtPip(1); g.shots.push({ kind: 'ring', x: at.x, z: at.z, y: this.y, r: 1, R: 16, v: 9.5, t: 0, T: 1.6 }); }
      if (m === 'pound') { g.shake(.75); g.sfx('wall_break', this); g.fx('dust', at); if (this.inTele()) this.hurtPip(1); }
      if (m === 'spin') { g.shake(.4); g.sfx('gust', this); g.fx('dust', this); }
      if (m === 'slam') { g.shake(.9); g.sfx('splash', this); g.fx('ink', at); if (this.inTele()) this.hurtPip(1); }
      if (m === 'sweep') { g.shake(.3); g.sfx('splash', this); g.fx('ink', at); }
      if (m === 'drip') { const p = g.p, N = 3 + (this.wave || 0); for (let i = 0; i < N; i++) { const r = i ? rnd(2.2, 4.6) : 0, q = Math.random() * 6.28; g.shots.push({ kind: 'drip', x: p.x + Math.cos(q) * r, z: p.z + Math.sin(q) * r, y: p.y, t: -i * .26, T: 1.15 }); } g.sfx('splash', this); }
      if (m === 'ram') { g.shake(.4); g.sfx('gust', this); } }
    if (t >= a && t <= b && this.did === 1) { if (m === 'ram') { this.go(this.yaw, 11, dt); if (d < I.r + .8) { this.did = 2; this.hurtPip(1); } } else if (m === 'spin' ? d < 3.3 : m === 'sweep' && this.inTele()) { if (this.hurtPip(1)) this.did = 2; } }
    if (t > b) this.tele = null;
    if (t > I.dur) { this.cd = I.cd + Math.random() * .5; const again = (m === 'pound' || m === 'slam') && this.wave > 1 && !this.twice; if (again) { this.twice = 1; return this.swing(m); } this.twice = 0;
      if (m === 'spin') { this.set('stun', 'hurt'); this.stunT = 2.1; return; } if (m === 'slam' || m === 'sweep' && this.wave < 2) { this.set('open'); this.openT = 3.7 - (this.wave || 0) * .3; g.sfx('find_small', this); return; } this.set('chase'); } }
  shadow(dt) { // the Gnomon's long shadow, a clock hand that sweeps round it; close in, under its feet, there is no shadow. In its last hour the hand runs fast and turns back
    const n = this.wave || 0; this.sd ??= 1; if (n > 1) { this.sw = (this.sw || 5) - dt; if (this.sw < 0) { this.sw = rnd(4, 6.5); this.sd = -this.sd; this.g.sfx('bell'); } } this.sv ??= 0; this.sv += (this.sd * [.5, .66, .86][n] - this.sv) * Math.min(1, dt * 2.5); this.sa = (this.sa ?? this.yaw + 2.6) + dt * this.sv; const p = this.g.p, d = this.dist(), a = Math.atan2(p.x - this.x, p.z - this.z); this.toll = (this.toll || 0) - dt; if (d < 13 && d > 3.8 && Math.abs(wrap(a - this.sa)) < .62 / d + .04 && this.toll <= 0) { if (this.hurtPip(1)) { this.toll = 3; this.g.sfx('bell'); } } }
}
