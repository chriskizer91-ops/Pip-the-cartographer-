/* ======================= builder/editor.js =======================
   The level builder: a top-down map of the room file. Everything it edits is the room file itself
   (shared/room.js), and Play reads that file back through the same loader the game uses. */
{
const ART = window.__ROOMART, $ = id => document.getElementById(id);
const SAVE_KEY = 'pip.builder.room.v1';
const PAINTS = ['g', 'd', 'c'];
const WALLKINDS = ['#', '-', 'x', '.'];
const WALLNAME = { '#': 'Wall', '-': 'Low wall', 'x': 'Cracked wall', '.': 'Remove' };
const CATS = {
  nature: { name: 'Trees', kinds: ['oak', 'pine'] },
  creatures: { name: 'Creatures', kinds: ['start', 'thornbug'] },
  treasure: { name: 'Treasure', kinds: ['chest', 'coin', 'ember_acorn', 'gale_feather', 'glowcap_lantern', 'thistle_shield', 'star_compass'] },
  traps: { name: 'Traps', kinds: ['spikes'] }
};
const SPACING = { oak: 2.6, pine: 2.1, coin: 1.2 };   // drag-to-scatter gap, in squares
const LIST = { prop: 'props', foe: 'foes', item: 'items', chest: 'chests', trap: 'traps' };
const kindOf = k => ROOM.PROPS[k] ? 'prop' : ROOM.FOES[k] ? 'foe' : PIECES.ITEMS[k] ? 'item' : k === 'chest' ? 'chest' : k === 'spikes' ? 'trap' : 'start';
const nameOf = k => k === 'start' ? 'Pip start' : k === 'chest' ? 'Chest' : k === 'spikes' ? 'Spikes' : (ROOM.PROPS[k] || ROOM.FOES[k])?.name || PIECES.ITEMS[k];
const HOLDNAME = { coins: '5 coins', ...PIECES.ITEMS };

const game = PLAY.create({ canvas: $('cv'), wrap: $('view'),
  onTris: n => { $('ptriN').textContent = n.toLocaleString(); $('pbar').style.width = Math.max(.6, n / 1e6 * 100) + '%'; },
  onHud: h => { $('hearts').innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < h.hearts ? 'on' : ''}"><path d="M12 21s-7.5-4.6-9.5-9.3C1 8 3.2 4.5 6.8 4.5c2.1 0 3.6 1.1 5.2 3 1.6-1.9 3.1-3 5.2-3 3.6 0 5.8 3.5 4.3 7.2C19.5 16.4 12 21 12 21z"/></svg>`).join('');
    $('coins').textContent = h.coins; $('finds').textContent = h.found.length ? '★ ' + h.found.length : ''; },
  onMsg: m => toast(m) });

/* ---------- state ---------- */
let room = loadSaved() || ROOM.blank();
let tool = 'paint', paint = 'g', brush = 1, wallK = '#', wallBox = false, cat = 'nature', placeK = 'oak', grid = true, sel = null;
const undo = [], redo = [];
function loadSaved() { try { const t = localStorage.getItem(SAVE_KEY); return t ? ROOM.parse(t) : null; } catch (e) { return null; } }
let saveT = 0;
function changed() { clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(room)); } catch (e) { } }, 300); updateTris(); $('undoBtn').disabled = !undo.length; draw(); }
function remember(before) { undo.push(before); if (undo.length > 100) undo.shift(); redo.length = 0; }
function doUndo(from, to) { if (!from.length) return; to.push(JSON.stringify(room)); room = ROOM.normalize(JSON.parse(from.pop())); sel = null; layersAll(); showSel(); changed(); }
const W = () => room.size[0], D = () => room.size[1];

/* ---------- pictures: ground and wall tiles, and shots of the real models ---------- */
const img = {}; let imgsLeft = 0;
const loadImg = (k, u) => { const im = new Image(); imgsLeft++; im.onload = () => { if (--imgsLeft === 0) { layersAll(); draw(); } }; im.src = u; img[k] = im; };
for (const [k, u] of Object.entries(ART.tiles)) loadImg(k, u);
loadImg('wallTop', ART.walls.top); loadImg('crackTop', ART.walls.crackTop);
const SPR = {};
function sprites() {
  const shot = (mk, half, o = {}) => ({ top: game.snapshot(mk(), { px: 128, half }), icon: game.snapshot(mk(), { px: 96, half: o.ih || half, tilt: o.tilt || 30, lookY: o.ly || 0 }), half, mapIcon: !!o.mapIcon });
  SPR.oak = shot(() => ROOM.PROPS.oak.make(7, MODELS.makeMat({ grain: 9 })), 2.3, { ih: 2.3, ly: 1.9, tilt: 25 });
  SPR.pine = shot(() => ROOM.PROPS.pine.make(9, MODELS.makeMat({ grain: 9 })), 1.75, { ih: 2.2, ly: 2, tilt: 20 });
  SPR.thornbug = shot(() => { const m = MODELS.makeThornbug(); m.scale.setScalar(ROOM.FOES.thornbug.scale); return m; }, 1.5, { ih: 1.3, ly: .4, tilt: 35 });
  SPR.start = shot(() => MODELS.makePip(), 1.0, { ih: 1.25, ly: 1.05, tilt: 12 });
  SPR.chest = shot(() => PIECES.MAKE.chest(), .65, { ih: .75, ly: .35, tilt: 30 });
  SPR.spikes = shot(() => { const m = PIECES.MAKE.spikes(); m.userData.spikes.position.y = -.2; return m; }, .55, { ih: .6, ly: .1, tilt: 45 });
  for (const k of Object.keys(PIECES.ITEMS)) SPR[k] = shot(() => PIECES.MAKE[k](), .5, { ih: .5, ly: .5, tilt: 15, mapIcon: true });
}

/* ---------- the map ---------- */
const cv = $('map'), ctx = cv.getContext('2d');
let dpr = 1, cw = 0, ch = 0;
const view = { x: 24, z: 24, s: 8, fitted: false };
const G = document.createElement('canvas'), gx = G.getContext('2d');      // the ground at 16 pixels a square
const WL = document.createElement('canvas'), wx = WL.getContext('2d');    // the walls, same size, drawn over it
const toS = (x, z) => [(x - view.x) * view.s + cw / 2, (z - view.z) * view.s + ch / 2];
const toW = (sx, sy) => [(sx - cw / 2) / view.s + view.x, (sy - ch / 2) / view.s + view.z];
function insets() { const top = $('top').getBoundingClientRect().bottom + 6, bot = ch - $('bottom').getBoundingClientRect().top + 6; return { top, bot }; }
function fit() {
  const { top, bot } = insets(), aw = cw - 16, ah = ch - top - bot;
  view.s = Math.max(2, Math.min(aw / W(), ah / D())); view.x = W() / 2; view.z = D() / 2 - ((top + (ch - bot)) / 2 - ch / 2) / view.s; draw();
}
function groundCell(x, z) { const k = room.ground[z][x], im = img[k] || img.g; if (im?.complete) gx.drawImage(im, (x % 4) * 16, (z % 4) * 16, 16, 16, x * 16, z * 16, 16, 16); }
const tall = c => c === '#' || c === 'x';
function wallCell(x, z) {
  if (x < 0 || z < 0 || x >= W() || z >= D()) return;
  wx.clearRect(x * 16, z * 16, 16, 16);
  const c = room.walls[z][x]; if (c === '.') return;
  const im = c === 'x' ? img.crackTop : img.wallTop; if (!im?.complete) return;
  wx.drawImage(im, (x % 4) * 16, (z % 4) * 16, 16, 16, x * 16, z * 16, 16, 16);
  if (c === '-') { wx.fillStyle = 'rgba(255,250,235,.28)'; wx.fillRect(x * 16, z * 16, 16, 16); }
  // dark edges where the wall drops to lower ground; a thicker one on the side facing the camera
  const lower = (i, j) => { const n = ROOM.wallAt(room, x + i, z + j); return c === '-' ? n === '.' : !tall(n); };
  wx.fillStyle = 'rgba(40,28,20,.55)';
  if (lower(0, -1)) wx.fillRect(x * 16, z * 16, 16, 2);
  if (lower(-1, 0)) wx.fillRect(x * 16, z * 16, 2, 16);
  if (lower(1, 0)) wx.fillRect(x * 16 + 14, z * 16, 2, 16);
  if (lower(0, 1)) { wx.fillRect(x * 16, z * 16 + (c === '-' ? 13 : 11), 16, c === '-' ? 3 : 5); }
}
function layersAll() {
  for (const C of [G, WL]) if (C.width !== W() * 16 || C.height !== D() * 16) { C.width = W() * 16; C.height = D() * 16; }
  for (let z = 0; z < D(); z++) for (let x = 0; x < W(); x++) { groundCell(x, z); wallCell(x, z); }
}
function resize() {
  dpr = Math.min(3, devicePixelRatio || 1); cw = cv.clientWidth; ch = cv.clientHeight; cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr);
  if (!view.fitted && cw) { view.fitted = true; fit(); } draw();
}
let drawQ = false;
function draw() { if (drawQ) return; drawQ = true; requestAnimationFrame(render); }
let hover = null;
function render() {
  drawQ = false; if (!cw) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = '#24301f'; ctx.fillRect(0, 0, cw, ch); ctx.imageSmoothingEnabled = false;
  const s = view.s, [ox, oz] = toS(0, 0);
  ctx.drawImage(G, ox, oz, W() * s, D() * s);
  if (grid && s >= 7) {
    ctx.beginPath(); for (let x = 1; x < W(); x++) { const X = Math.round(ox + x * s) + .5; ctx.moveTo(X, oz); ctx.lineTo(X, oz + D() * s); }
    for (let z = 1; z < D(); z++) { const Y = Math.round(oz + z * s) + .5; ctx.moveTo(ox, Y); ctx.lineTo(ox + W() * s, Y); }
    ctx.strokeStyle = 'rgba(30,20,10,.16)'; ctx.lineWidth = 1; ctx.stroke();
  }
  ctx.drawImage(WL, ox, oz, W() * s, D() * s);
  ctx.strokeStyle = '#f5e7d3'; ctx.lineWidth = 2; ctx.strokeRect(ox - 1, oz - 1, W() * s + 2, D() * s + 2);
  // patrol boxes
  room.foes.forEach((f, i) => {
    const [px, pz, pw, pd] = f.patrol, [a, b] = toS(px, pz), on = sel && sel.t === 'foe' && sel.i === i;
    ctx.setLineDash(on ? [] : [6, 5]); ctx.lineWidth = on ? 3 : 2; ctx.strokeStyle = on ? '#e9741f' : 'rgba(233,116,31,.85)'; ctx.fillStyle = 'rgba(233,116,31,.10)';
    ctx.fillRect(a, b, pw * s, pd * s); ctx.strokeRect(a, b, pw * s, pd * s); ctx.setLineDash([]);
    if (on) { const [hx, hy] = toS(px + pw, pz + pd); ctx.beginPath(); ctx.arc(hx, hy, 13, 0, 7); ctx.fillStyle = '#e9741f'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); }
  });
  // things: traps lie on the floor, everything else back to front
  const things = [];
  room.traps.forEach((t, i) => things.push({ z: -1e6 + t.z, t: 'trap', i, k: 'spikes', x: t.x, zz: t.z, sc: 1, rot: 0 }));
  room.props.forEach((p, i) => things.push({ z: p.z, t: 'prop', i, k: p.k, x: p.x, sc: p.s, rot: -p.rot * Math.PI / 180 }));
  room.foes.forEach((f, i) => things.push({ z: f.z, t: 'foe', i, k: f.k, x: f.x, sc: 1, rot: 0 }));
  room.items.forEach((it, i) => things.push({ z: it.z, t: 'item', i, k: it.k, x: it.x, sc: 1, rot: 0, hidden: it.hidden }));
  room.chests.forEach((c, i) => things.push({ z: c.z, t: 'chest', i, k: 'chest', x: c.x, sc: 1, rot: -c.rot * Math.PI / 180, hidden: c.hidden }));
  things.push({ z: room.start.z, t: 'start', k: 'start', x: room.start.x, sc: 1, rot: (room.start.face - 180) * Math.PI / 180 });
  things.sort((a, b) => a.z - b.z);
  ctx.imageSmoothingEnabled = s < 14;
  for (const o of things) {
    const spr = SPR[o.k]; if (!spr) continue;
    const z = o.zz ?? o.z, [X, Y] = toS(o.x, z), on = sel && sel.t === o.t && sel.i === o.i;
    const sz = Math.max(o.t === 'prop' ? 6 : 20, spr.half * 2 * s * o.sc * (spr.mapIcon ? 1.5 : 1));
    if (on) { ctx.beginPath(); ctx.arc(X, Y, sz * .45 + 4, 0, 7); ctx.fillStyle = 'rgba(255,244,228,.35)'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); }
    if (o.hidden) { ctx.globalAlpha = .45; }
    ctx.save(); ctx.translate(X, Y); ctx.rotate(o.rot); ctx.drawImage(spr.mapIcon ? spr.icon : spr.top, -sz / 2, -sz / 2, sz, sz); ctx.restore();
    ctx.globalAlpha = 1;
    if (o.hidden) { ctx.setLineDash([4, 4]); ctx.beginPath(); ctx.arc(X, Y, sz * .5 + 3, 0, 7); ctx.lineWidth = 2; ctx.strokeStyle = '#46c2a8'; ctx.stroke(); ctx.setLineDash([]); }
    if (o.t === 'start') {   // which way Pip faces
      const a = room.start.face * Math.PI / 180, r = sz * .62 + 6, ax = X + Math.sin(a) * r, ay = Y - Math.cos(a) * r;
      ctx.save(); ctx.translate(ax, ay); ctx.rotate(a); ctx.beginPath(); ctx.moveTo(0, -9); ctx.lineTo(8, 5); ctx.lineTo(-8, 5); ctx.closePath(); ctx.fillStyle = '#1f8a77'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); ctx.restore();
    }
  }
  // the box being dragged out, or the brush under the mouse
  if (G1 && G1.box) { const [x0, z0, x1, z1] = boxOf(G1.box), [a, b] = toS(x0, z0); ctx.setLineDash([6, 4]); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.strokeRect(a, b, (x1 - x0 + 1) * s, (z1 - z0 + 1) * s); ctx.setLineDash([]); }
  else if (hover && (tool === 'paint' || tool === 'walls') && !(tool === 'paint' ? brush === 'box' : wallBox)) { const n = tool === 'paint' ? brush : 1, h = (n - 1) / 2, [a, b] = toS(Math.floor(hover[0]) - h, Math.floor(hover[1]) - h); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.strokeRect(a, b, n * s, n * s); }
}

/* ---------- tools ---------- */
const snap = v => Math.round(v * 2) / 2, inRoom = (x, z) => [Math.min(W() - .5, Math.max(.5, x)), Math.min(D() - .5, Math.max(.5, z))];
const mid = v => Math.floor(v) + .5;
function paintAt(x, z) {
  const n = brush === 'box' ? 1 : brush, h = (n - 1) / 2, cx = Math.floor(x), cz = Math.floor(z); let any = false;
  for (let j = -h; j <= h; j++) for (let i = -h; i <= h; i++) if (ROOM.setCell(room, cx + i, cz + j, paint)) { groundCell(cx + i, cz + j); any = true; }
  return any;
}
function wallAt(x, z) { const cx = Math.floor(x), cz = Math.floor(z); if (!ROOM.setWall(room, cx, cz, wallK)) return false; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) wallCell(cx + i, cz + j); return true; }
const boxOf = ([a, b, c, d]) => [Math.max(0, Math.min(a, c)), Math.max(0, Math.min(b, d)), Math.min(W() - 1, Math.max(a, c)), Math.min(D() - 1, Math.max(b, d))];
function applyBox() {
  const [x0, z0, x1, z1] = boxOf(G1.box); let any = false;
  for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) {
    if (tool === 'paint') { if (ROOM.setCell(room, x, z, paint)) { groundCell(x, z); any = true; } }
    else if (x === x0 || x === x1 || z === z0 || z === z1) any = wallAt(x + .5, z + .5) || any;   // walls: just the outline, a room
  }
  return any;
}
function addProp(k, x, z) {
  [x, z] = inRoom(snap(x), snap(z));
  if (room.props.some(p => Math.hypot(p.x - x, p.z - z) < 1.2)) return false;
  room.props.push({ k, x, z, rot: Math.floor(Math.random() * 8) * 45, s: Math.round((.85 + Math.random() * .35) * 20) / 20, seed: 1 + Math.floor(Math.random() * 9999) });
  return true;
}
function addThing(k, x, z) {
  const t = kindOf(k);
  if (t === 'prop') return addProp(k, x, z) ? { t } : null;
  if (t === 'trap') { const cx = mid(x), cz = mid(z); if (cx > W() || cz > D() || room.traps.some(p => p.x === cx && p.z === cz)) return null; room.traps.push({ k, x: cx, z: cz }); return { t, i: room.traps.length - 1 }; }
  [x, z] = inRoom(snap(x), snap(z));
  if (t === 'item') { if (room.items.some(p => Math.hypot(p.x - x, p.z - z) < .9)) return null; room.items.push({ k, x, z }); return { t, i: room.items.length - 1 }; }
  if (t === 'chest') { room.chests.push({ x, z, rot: 0, holds: 'coins' }); return { t, i: room.chests.length - 1 }; }
  if (t === 'foe') { room.foes.push({ k, x, z, patrol: ROOM.fitBox([x - 5, z - 5, 10, 10], W(), D()) }); return { t, i: room.foes.length - 1 }; }
  room.start.x = x; room.start.z = z; return { t: 'start' };
}
function hitTest(sx, sy) {
  if (sel && sel.t === 'foe') { const f = room.foes[sel.i], [hx, hy] = toS(f.patrol[0] + f.patrol[2], f.patrol[1] + f.patrol[3]); if (Math.hypot(sx - hx, sy - hy) < 26) return { t: 'patrol', i: sel.i }; }
  let best = null, bd = 1e9;
  const test = (t, i, x, z, r) => { const [X, Y] = toS(x, z), d = Math.hypot(sx - X, sy - Y); if (d < Math.max(22, r * view.s) && d <= bd) { bd = d; best = { t, i }; } };
  room.traps.forEach((p, i) => test('trap', i, p.x, p.z, .55));
  room.props.forEach((p, i) => test('prop', i, p.x, p.z, .9 * p.s));
  room.foes.forEach((f, i) => test('foe', i, f.x, f.z, 1.2));
  room.items.forEach((p, i) => test('item', i, p.x, p.z, .6));
  room.chests.forEach((p, i) => test('chest', i, p.x, p.z, .7));
  test('start', undefined, room.start.x, room.start.z, .9);
  return best;
}
const objOf = h => h.t === 'start' || h.t === 'patrol' ? room.start : room[LIST[h.t]][h.i];
function showSel() {
  const on = !!sel && tool === 'move', o = sel && objOf(sel);
  $('selbar').hidden = !on;
  if (on) {
    $('turnBtn').hidden = !['prop', 'start', 'chest'].includes(sel.t);
    $('holdBtn').hidden = sel.t !== 'chest'; if (sel.t === 'chest') $('holdBtn').textContent = 'Holds: ' + HOLDNAME[o.holds];
    $('hideBtn').hidden = !['item', 'chest'].includes(sel.t); $('hideBtn').textContent = o.hidden ? 'Unhide' : 'Hide';
    $('delBtn').hidden = sel.t === 'start';
  }
  draw();
}

/* a gesture is one finger (or the mouse) doing the current tool; two fingers always move and zoom the map */
let G1 = null;
function begin(sx, sy) {
  const [x, z] = toW(sx, sy), before = JSON.stringify(room);
  G1 = { before, last: [x, z], ls: [sx, sy], did: false };
  if (tool === 'paint') { if (brush === 'box') G1.box = [Math.floor(x), Math.floor(z), Math.floor(x), Math.floor(z)]; else G1.did = paintAt(x, z); }
  else if (tool === 'walls') { if (wallBox) G1.box = [Math.floor(x), Math.floor(z), Math.floor(x), Math.floor(z)]; else G1.did = wallAt(x, z); }
  else if (tool === 'place') {
    const h = addThing(placeK, x, z);
    if (h) { G1.did = true; if (h.t === 'foe' || h.t === 'chest' || h.t === 'start') G1.drag = { ...h, dx: 0, dz: 0 }; if (h.t === 'foe') sel = h; }
    G1.lastPlaced = [x, z];
  } else if (tool === 'move') {
    const h = hitTest(sx, sy);
    if (h) { sel = h.t === 'patrol' ? { t: 'foe', i: h.i } : h; const o = objOf(h); G1.drag = { ...h, dx: o.x - x, dz: o.z - z }; }
    else { sel = null; G1.pan = true; }
    showSel();
  }
  if (G1.did) changed(); else draw();
}
function move(sx, sy) {
  if (!G1) return;
  const [x, z] = toW(sx, sy);
  if (G1.pan) { view.x -= (sx - G1.ls[0]) / view.s; view.z -= (sy - G1.ls[1]) / view.s; G1.ls = [sx, sy]; draw(); return; }   // the map follows the finger
  if (G1.box) { G1.box[2] = Math.floor(x); G1.box[3] = Math.floor(z); draw(); }
  else if (tool === 'paint' || tool === 'walls') {
    const [lx, lz] = G1.last, n = Math.ceil(Math.hypot(x - lx, z - lz) * 3); let any = false;
    for (let i = 1; i <= n; i++) { const px = lx + (x - lx) * i / n, pz = lz + (z - lz) * i / n; any = (tool === 'paint' ? paintAt(px, pz) : wallAt(px, pz)) || any; }
    if (any) { G1.did = true; changed(); }
  } else if (G1.drag) {
    const d = G1.drag;
    if (d.t === 'patrol') { const f = room.foes[d.i]; f.patrol = ROOM.fitBox([f.patrol[0], f.patrol[1], snap(x) - f.patrol[0], snap(z) - f.patrol[1]], W(), D()); }
    else { const o = objOf(d); let [nx, nz] = inRoom(snap(x + d.dx), snap(z + d.dz));
      if (d.t === 'trap') { nx = Math.min(W() - .5, mid(x + d.dx)); nz = Math.min(D() - .5, mid(z + d.dz)); }
      if (d.t === 'foe') o.patrol = ROOM.fitBox([o.patrol[0] + nx - o.x, o.patrol[1] + nz - o.z, o.patrol[2], o.patrol[3]], W(), D());
      o.x = nx; o.z = nz; }
    G1.did = true; changed();
  } else if (tool === 'place') {
    const [px, pz] = G1.lastPlaced, k = placeK, t = kindOf(k), gap = SPACING[k] || (t === 'trap' ? 1 : 0);
    if (gap && Math.hypot(x - px, z - pz) >= gap) {
      const a = Math.random() * 6.28, j = t === 'prop' ? gap * .35 : 0;
      if (addThing(k, x + Math.cos(a) * j, z + Math.sin(a) * j)) { G1.did = true; changed(); }
      G1.lastPlaced = [x, z];
    }
  }
  G1.last = [x, z];
}
function end() {
  if (!G1) return;
  if (G1.box) { G1.did = applyBox(); G1.box = null; }
  if (G1.did) { remember(G1.before); changed(); }
  if (tool === 'place' && kindOf(placeK) === 'foe' && G1.did) toast('Move tool: drag the orange dot to set its patrol');
  if (tool === 'place' && kindOf(placeK) === 'chest' && G1.did) toast('Move tool: tap the chest to choose what it holds');
  G1 = null; draw();
}
function cancel() { if (G1 && G1.did) { room = JSON.parse(G1.before); layersAll(); changed(); } G1 = null; draw(); }

/* ---------- pointers ---------- */
const P = new Map(); let pinch = null, mousePan = null;
cv.addEventListener('pointerdown', e => {
  cv.setPointerCapture(e.pointerId); P.set(e.pointerId, [e.offsetX, e.offsetY]);
  if (e.pointerType === 'mouse' && e.button !== 0) { mousePan = [e.offsetX, e.offsetY]; return; }
  if (P.size === 1 && !pinch) begin(e.offsetX, e.offsetY);
  else if (P.size === 2) { cancel(); const [a, b] = [...P.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), s: view.s, w: toW((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) }; }
});
cv.addEventListener('pointermove', e => {
  if (e.pointerType === 'mouse') { hover = toW(e.offsetX, e.offsetY); if ((tool === 'paint' || tool === 'walls') && !P.size) draw(); }
  if (!P.has(e.pointerId)) return;
  P.set(e.pointerId, [e.offsetX, e.offsetY]);
  if (mousePan) { view.x -= (e.offsetX - mousePan[0]) / view.s; view.z -= (e.offsetY - mousePan[1]) / view.s; mousePan = [e.offsetX, e.offsetY]; draw(); return; }
  if (pinch && P.size >= 2) {
    const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    view.s = Math.min(80, Math.max(2, pinch.s * d / Math.max(10, pinch.d)));
    view.x = pinch.w[0] - (c[0] - cw / 2) / view.s; view.z = pinch.w[1] - (c[1] - ch / 2) / view.s; draw();
  } else if (!pinch) move(e.offsetX, e.offsetY);
});
const lift = e => { if (!P.has(e.pointerId)) return; P.delete(e.pointerId); if (mousePan) { mousePan = null; return; } if (pinch) { if (!P.size) pinch = null; return; } end(); };
cv.addEventListener('pointerup', lift); cv.addEventListener('pointercancel', lift);
cv.addEventListener('pointerleave', () => { hover = null; draw(); });
cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('wheel', e => { e.preventDefault(); const w = toW(e.offsetX, e.offsetY); view.s = Math.min(80, Math.max(2, view.s * Math.exp(-e.deltaY * .0015))); view.x = w[0] - (e.offsetX - cw / 2) / view.s; view.z = w[1] - (e.offsetY - ch / 2) / view.s; draw(); }, { passive: false });
addEventListener('keydown', e => { if ($('play').hidden && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? doUndo(redo, undo) : doUndo(undo, redo); } });

/* ---------- dock, tray, menu ---------- */
function setTool(t) { tool = t; document.querySelectorAll('#dock [data-tool]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tool === t)); if (t !== 'move') sel = null; tray(); showSel(); }
const pickCanvas = k => `<canvas width="96" height="96" data-spr="${k}"></canvas>`;
function tray() {
  const el = $('tray'); let h = '';
  if (tool === 'paint') {
    h = '<div class="picks">' + PAINTS.map(k => `<button class="pick" data-paint="${k}" aria-pressed="${k === paint}"><span class="sw" style="background-image:url(${ART.tiles[k]})"></span>${ROOM.GROUND[k].name}</button>`).join('') +
      `<button class="pick size" id="brushBtn" aria-label="Brush size"><b>${brush === 'box' ? '▭' : brush + '×' + brush}</b>${brush === 'box' ? 'Fill box' : 'Brush'}</button></div>`;
  } else if (tool === 'walls') {
    h = '<div class="picks">' + WALLKINDS.map(k => `<button class="pick" data-wall="${k}" aria-pressed="${k === wallK}">${k === '.' ? '<b class="x">✕</b>' : `<span class="sw wall${k === '-' ? ' low' : ''}" style="background-image:url(${k === 'x' ? ART.walls.crackSide : ART.walls.side})"></span>`}${WALLNAME[k]}</button>`).join('') +
      `<button class="pick size" id="wallShape" aria-label="Wall shape"><b>${wallBox ? '▭' : '〰'}</b>${wallBox ? 'Box room' : 'Draw'}</button></div>`;
  } else if (tool === 'place') {
    h = '<div class="cats">' + Object.entries(CATS).map(([k, c]) => `<button data-cat="${k}" aria-pressed="${k === cat}">${c.name}</button>`).join('') + '</div>' +
      '<div class="picks">' + CATS[cat].kinds.map(k => `<button class="pick" data-place="${k}" aria-pressed="${k === placeK}">${pickCanvas(k)}${nameOf(k)}</button>`).join('') + '</div>';
  }
  el.innerHTML = h; el.hidden = tool === 'move';
  el.querySelectorAll('canvas[data-spr]').forEach(c => { const s = SPR[c.dataset.spr]; if (s) c.getContext('2d').drawImage(s.icon, 0, 0); });
  requestAnimationFrame(draw);
}
$('dock').addEventListener('click', e => { const b = e.target.closest('[data-tool]'); if (b) setTool(b.dataset.tool); });
$('tray').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.paint) { paint = b.dataset.paint; tray(); }
  else if (b.dataset.wall) { wallK = b.dataset.wall; tray(); }
  else if (b.dataset.cat) { cat = b.dataset.cat; if (!CATS[cat].kinds.includes(placeK)) placeK = CATS[cat].kinds[0]; tray(); }
  else if (b.dataset.place) { placeK = b.dataset.place; tray(); const t = kindOf(placeK);
    toast(t === 'start' ? 'Tap where Pip should begin' : t === 'foe' ? 'Tap to place a Thornbug' : t === 'prop' ? 'Tap to plant, drag to scatter' : placeK === 'coin' ? 'Tap for a coin, drag for a trail' : t === 'trap' ? 'Tap or drag to lay spikes' : 'Tap to place it. Move tool can hide it'); }
  else if (b.id === 'brushBtn') { brush = brush === 1 ? 3 : brush === 3 ? 5 : brush === 5 ? 'box' : 1; tray(); if (brush === 'box') toast('Drag corner to corner to fill a box'); }
  else if (b.id === 'wallShape') { wallBox = !wallBox; tray(); if (wallBox) toast('Drag corner to corner to wall in a room'); }
});
$('undoBtn').onclick = () => doUndo(undo, redo);
$('turnBtn').onclick = () => { if (!sel) return; remember(JSON.stringify(room)); if (sel.t === 'start') room.start.face = (room.start.face + 45) % 360; else { const p = objOf(sel); p.rot = (p.rot + (sel.t === 'chest' ? 90 : 45)) % 360; } changed(); };
$('holdBtn').onclick = () => { if (!sel || sel.t !== 'chest') return; remember(JSON.stringify(room)); const c = objOf(sel); c.holds = ROOM.HOLDS[(ROOM.HOLDS.indexOf(c.holds) + 1) % ROOM.HOLDS.length]; showSel(); changed(); };
$('hideBtn').onclick = () => { if (!sel) return; remember(JSON.stringify(room)); const o = objOf(sel); if (o.hidden) delete o.hidden; else o.hidden = true; toast(o.hidden ? 'Hidden: it appears when Pip comes close' : 'Out in the open'); showSel(); changed(); };
$('delBtn').onclick = () => { if (!sel || sel.t === 'start') return; remember(JSON.stringify(room)); room[LIST[sel.t]].splice(sel.i, 1); sel = null; showSel(); changed(); };
$('menuBtn').onclick = () => { $('menu').hidden = false; };
$('menu').onclick = e => {
  const b = e.target.closest('[data-act]'); $('menu').hidden = true; if (!b) return;
  const a = b.dataset.act;
  if (a === 'new') ask('Start a new room?', 'This one is cleared. Undo brings it back.', () => { remember(JSON.stringify(room)); room = ROOM.blank(); sel = null; layersAll(); fit(); changed(); toast('New empty meadow'); });
  if (a === 'copy') navigator.clipboard.writeText(ROOM.toText(room)).then(() => toast('Room file copied. Paste it anywhere to keep it.'), () => toast('Copying is blocked here. Use Save room file.'));
  if (a === 'save') { const blob = new Blob([ROOM.toText(room)], { type: 'application/json' }), u = URL.createObjectURL(blob), l = document.createElement('a'); l.href = u; l.download = room.id + '.room.json'; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 2000); toast('Saved ' + room.id + '.room.json'); }
  if (a === 'open') $('fileIn').click();
  if (a === 'demo') ask('Open the dungeon demo?', 'It replaces this room. Undo brings it back.', () => { remember(JSON.stringify(room)); room = ROOM.parse(window.__DEMO); sel = null; layersAll(); fit(); changed(); toast('Dungeon demo: find the cracked wall'); });
  if (a === 'grid') { grid = !grid; b.textContent = 'Grid lines: ' + (grid ? 'on' : 'off'); draw(); }
  if (a === 'fit') fit();
  if (a === 'redo') doUndo(redo, undo);
  if (a === 'help') $('help').hidden = false;
};
function ask(q, p, yes) { $('askQ').textContent = q; $('askP').textContent = p; $('ask').hidden = false; $('askYes').onclick = () => { $('ask').hidden = true; yes(); }; $('askNo').onclick = () => { $('ask').hidden = true; }; }
$('helpOk').onclick = () => { $('help').hidden = true; try { localStorage.setItem('pip.builder.helped', '1'); } catch (e) { } };
$('fileIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try { const r = ROOM.parse(await f.text()); remember(JSON.stringify(room)); room = r; sel = null; layersAll(); fit(); changed(); toast('Opened ' + f.name); }
  catch (err) { toast(err instanceof SyntaxError ? 'That file is not a room file' : err.message); }
};
let toastT = 0;
function toast(msg) { const t = $('toast'); t.style.bottom = ($('play').hidden ? $('bottom').offsetHeight + 12 : 120) + 'px'; t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600); }
function updateTris() {
  const e = ROOM.estimate(room);
  $('rname').textContent = room.name + ' · ' + W() + '×' + D();
  $('rtri').textContent = e.total.toLocaleString() + ' triangles in room';
}

/* ---------- play: save the room file, read it back the way the game does, and drop Pip in ---------- */
$('playBtn').onclick = () => {
  const text = ROOM.toText(room), r = ROOM.parse(text);
  $('edit').hidden = true; $('play').hidden = false;
  game.load(r, ART); game.start();
  toast('Tap or hold to walk');
};
$('backBtn').onclick = () => { game.stop(); $('play').hidden = true; $('edit').hidden = false; resize(); };
$('atkBtn').onclick = () => game.attack(); $('rollBtn').onclick = () => game.roll();

/* ---------- start ---------- */
// Pip's painted texture loads a moment after the page starts: take the pictures again once it's in
THREE.DefaultLoadingManager.onLoad = () => { THREE.DefaultLoadingManager.onLoad = () => { }; sprites(); tray(); draw(); };
sprites(); layersAll(); tray(); updateTris();
new ResizeObserver(resize).observe(cv); resize();
let seenHelp = false; try { seenHelp = !!localStorage.getItem('pip.builder.helped'); } catch (e) { }
if (!seenHelp) toast('Two fingers move and zoom the map');
window.__builder = { get room() { return room; }, set room(r) { room = ROOM.normalize(r); layersAll(); changed(); }, game, view, toS, toW, fit, ROOM, MODELS, PIECES, estimate: () => ROOM.estimate(room), setTool,
  pick: k => { if (PAINTS.includes(k)) paint = k; else if (WALLKINDS.includes(k)) wallK = k; else { placeK = k; cat = Object.keys(CATS).find(c => CATS[c].kinds.includes(k)); } tray(); },
  brush: n => { brush = n; tray(); }, wallBox: v => { wallBox = v; tray(); } };
}
