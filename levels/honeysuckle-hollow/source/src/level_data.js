// THE LEVEL'S PIECES as plain numbers: what each one is, where it is hard, and what lies on it. No three.js: the drawn world, the game and the tests all read the same assets/level.json (made by tools/bake_level.mjs).
// A piece: { t, x, y, z, yaw, s, h, l }: kind, foot (y = its foot), turn (0 = its front to +z), size in plan (1 = as made), h = its top above the foot, l = length (walk, log_bridge)
import * as L from './layout.js';
// native plan sizes and heights (spec/PROPS.md)
export const KIT = { step_a: { r: .95, h: 1.3 }, step_b: { r: 1.4, h: 2.5 }, sky_a: { r: 1.6, h: 7 }, sky_b: { r: 1.1, h: 5 }, gem_step: { r: .9, h: 1.2 }, flat: { r: 1.6, h: 2.4 }, bounce: { r: .85, h: .75 }, deck: { r: 1.9, h: 0 }, shelf_step: { r: .98, h: 0 }, log_hollow: { r: 1.32, h: 2.39 }, log_bridge: { r: .5, h: 0 }, walk: { r: .75, h: 0 }, boulder: { r: .8, h: 1.4 }, sign: { r: .12, h: 1.25 }, lantern: { r: 0, h: 0 }, pin: { r: .42, h: 1.7 } };
export const BOUNCE = 12.2; // throws him about 4.3 m up
// loose blocks at the foot of the models (kit.glb's own hints): [x, z, r, top] at size 1
const FOOT = { sky_a: [[.4, 1.29, .55, .74], [1.01, -.9, .62, 1.12], [-1.28, -.41, .5, .56]], step_a: [[.66, .78, .46, .67], [.45, -.95, .36, .42], [-1.03, -.12, .4, .88]], step_b: [[.56, 1.34, .7, 1.07], [1, -1.09, .62, .7], [-1.13, -.98, .55, 1.53], [-1.27, .85, .45, .47]] };
const dir = a => [Math.sin(a), Math.cos(a)];
// the hard parts of one piece
export function pieceSolids(p) { const { t, x, y, z } = p, s = p.s || 1, top = y + (p.h ?? KIT[t]?.h ?? 0), yaw = p.yaw || 0, [fx, fz] = dir(yaw), kind = { flat: 'moss', deck: 'wood', walk: 'wood', shelf_step: 'wood', log_hollow: 'wood', log_bridge: 'wood', bounce: 'moss', step_a: 'moss', step_b: 'moss', sky_a: 'moss', sky_b: 'moss' }[t] || 'stone', id = p.id;
  switch (t) {
    case 'step_a': case 'step_b': case 'sky_a': case 'sky_b': case 'gem_step': { const sy = (p.h ?? KIT[t].h) / KIT[t].h, c = Math.cos(yaw), q = Math.sin(yaw); return [{ x, z, r: KIT[t].r * s * 1.02, y0: y - 1.5, top, walk: 1, kind, id }, ...(FOOT[t] || []).map(([fx, fz, r, h]) => ({ x: x + (fx * c + fz * q) * s, z: z + (-fx * q + fz * c) * s, r: r * s * .92, y0: y - 1.5, top: y + h * sy, walk: 1, kind, id }))]; }
    case 'flat': return [{ x, z, r: KIT.flat.r * s * .96, y0: top - .42 * s, top, walk: 1, kind, id }, { x, z, r: .24 * s + .06, y0: y - 1, top: top - .30 * s, id }];
    case 'bounce': return [{ x, z, r: KIT.bounce.r * s, y0: y - .5, top: y + .75 * s, walk: 1, kind, bounce: BOUNCE, id }];
    case 'deck': return [{ x, z, r: 1.86 * s, y0: top - .3, top, walk: 1, kind, id }];
    case 'walk': return [{ x, z, hx: p.l / 2, hz: .72, yaw: yaw - Math.PI / 2, y0: Math.min(top, top + (p.dy || 0)) - .3, top: top, ...(p.dy ? { y1: top + p.dy } : {}), walk: 1, kind, id }];
    case 'log_bridge': return [{ x, z, hx: .52, hz: p.l / 2, yaw, y0: top - .9, top, walk: 1, kind, id }];
    case 'shelf_step': return [{ x: x + fx * .84 * s, z: z + fz * .84 * s, r: .98 * s, y0: top - .35, top, walk: 1, kind, id }]; // x, z = where it leaves the trunk
    case 'log_hollow': { const r = [fz, -fx], w = 1.16 * s, hl = 3 * s; return [-1, 1].map(e => ({ x: x + r[0] * w * e, z: z + r[1] * w * e, hx: .15 * s, hz: hl, yaw, y0: y - 1, top: y + 1.75 * s, id })).concat([{ x, z, hx: .92 * s, hz: hl, yaw, y0: y + 2.02 * s, top: y + 2.39 * s, walk: 1, kind, id }]); }
    case 'boulder': return [{ x, z, r: .82 * s, y0: y - 1, top: y + 1.4 * s, walk: 1, kind, id, crack: 1 }];
    case 'sign': return [{ x, z, r: .12, y0: y - 1, top: y + 1.3, id }]; case 'pin': return [{ x, z, r: .40, y0: y - .5, top: y + 1.6, id }]; }
  return []; }
export function chestSolid(c) { return { x: c.x, z: c.z, hx: .46, hz: .30, yaw: c.yaw || 0, y0: c.y - .5, top: c.y + .60, walk: 1, kind: 'wood', id: c.id }; }
// everything of the level into the list of hard things. Returns id -> solids, so a broken boulder can be switched off
export function levelSolids(level, solids) { const by = new Map(), put = (o, id) => { solids.add(o); if (id != null) (by.get(id) || by.set(id, []).get(id)).push(o); }; for (const p of level.pieces) for (const o of pieceSolids(p)) put(o, p.id); for (const c of level.chests) put(chestSolid(c), c.id); for (const b of level.boulders) for (const o of pieceSolids({ ...b, t: 'boulder' })) put(o, b.id); for (const p of level.pins) for (const o of pieceSolids({ ...p, t: 'pin' })) put(o, 'pin_' + p.id); return by; }
// the landmarks' hard parts, as world_marks.js adds them, for the tests
export function markSolids(J, solids) { for (const p of L.PLACES) { const d = J[p.id]; if (!d || typeof d !== 'object') continue; const Y = d.y !== undefined ? d.y : L.height(p.x, p.z), yaw = d.yaw || 0, c = Math.cos(yaw), s = Math.sin(yaw); for (const k of d.colliders || []) { if (k.type === 'cyl' && !k.r) continue; const y0 = Y + (k.y || k.y0 || 0); solids.add({ x: p.x + k.x * c + k.z * s, z: p.z - k.x * s + k.z * c, ...(k.type === 'box' ? { hx: k.hx, hz: k.hz, yaw: yaw + (k.yaw || 0) } : { r: k.r }), y0: y0 - 1, top: y0 + (k.h || 3) }); }
    for (const k of d.floors || []) { const top = Y + k.y0; solids.add({ x: p.x + k.x * c + k.z * s, z: p.z - k.x * s + k.z * c, ...(k.type === 'cyl' ? { r: k.r } : { hx: k.hx, hz: k.hz, yaw: yaw + (k.yaw || 0) }), top, ...(k.y1 !== undefined && k.y1 !== k.y0 ? { y1: Y + k.y1 } : {}), y0: top - .35, walk: 1, kind: 'stone' }); } } }
// the ground the level needs clear: footprints [x, z, r]. Plants keep off (plants.keep), loose stones too
export const footprints = level => level.keep;
let LV = null; export const setLevel = l => { LV = l; }, getLevel = () => LV;
export const levelFoes = () => LV ? LV.foes : [];
// how close he must be: p = his feet, q = the find's own height (a coin's middle, a chest's foot)
export const near = { coin: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < .95 && p.y > q.y - 1.9 && p.y < q.y + .45, heart: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < 1 && p.y > q.y - 1.9 && p.y < q.y + .5, chest: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < 1.35 && Math.abs(p.y - q.y) < .8, pin: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < 1.9 && Math.abs(p.y - q.y) < .7, boulder: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < 1.75 + .82 * (q.s || 1) - .6 && Math.abs(p.y - q.y) < 1.6, corner: (p, q) => Math.hypot(p.x - q.x, p.z - q.z) < 2 && Math.abs(p.y - q.y) < 1.2 };
