/* ======================= builder/editor.js =======================
   The level builder: a top-down map of the room file. Everything it edits is the room file itself
   (shared/room.js), and Play reads that file back through the same loader the game uses. */
{
const ART = window.__ROOMART, $ = id => document.getElementById(id);
const SAVE_KEY = 'pip.builder.world.v1', OLD_KEY = 'pip.builder.room.v1';
const PAINTS = ['g', 'd', 'c', 'b', 'p', 'l', 'm', 'w'];
const HILLS = { up: 'Raise', down: 'Lower', flat: 'Flatten' };
const WALLKINDS = ['#', '-', 'x', '.'];
const WALLNAME = { '#': 'Wall', '-': 'Low wall', 'x': 'Cracked wall', '.': 'Remove' };
const CATS = {
  nature: { name: 'Nature', kinds: ['oak', 'pine', 'bush', 'rock', 'mushroom'] },
  things: { name: 'Things', kinds: ['fence', 'sign', 'torch', 'windmill'] },
  creatures: { name: 'Creatures', kinds: ['start', 'thornbug'] },
  treasure: { name: 'Treasure', kinds: ['chest', 'coin', 'ember_acorn', 'gale_feather', 'glowcap_lantern', 'thistle_shield', 'star_compass'] },
  traps: { name: 'Traps', kinds: ['spikes'] },
  paths: { name: 'Paths', kinds: ['exit'] }
};
const SPACING = { oak: 2.6, pine: 2.1, bush: 1.6, rock: 2.2, fence: 2, torch: 3, coin: 1.2 };   // drag-to-scatter gap, in squares
const LIST = { prop: 'props', foe: 'foes', item: 'items', chest: 'chests', trap: 'traps', exit: 'exits' };
const kindOf = k => ROOM.PROPS[k] ? 'prop' : ROOM.FOES[k] ? 'foe' : PIECES.ITEMS[k] ? 'item' : k === 'chest' ? 'chest' : k === 'spikes' ? 'trap' : k === 'exit' ? 'exit' : 'start';
const nameOf = k => k === 'start' ? 'Pip start' : k === 'exit' ? 'Path out' : k === 'chest' ? 'Chest' : k === 'spikes' ? 'Spikes' : (ROOM.PROPS[k] || ROOM.FOES[k])?.name || PIECES.ITEMS[k];
const HOLDNAME = { coins: '5 coins', ...PIECES.ITEMS };

const game = PLAY.create({ canvas: $('cv'), wrap: $('view'),
  onTris: n => { $('ptriN').textContent = n.toLocaleString(); $('pbar').style.width = Math.max(.6, n / 1e6 * 100) + '%'; },
  onHud: h => { $('hearts').innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < h.hearts ? 'on' : ''}"><path d="M12 21s-7.5-4.6-9.5-9.3C1 8 3.2 4.5 6.8 4.5c2.1 0 3.6 1.1 5.2 3 1.6-1.9 3.1-3 5.2-3 3.6 0 5.8 3.5 4.3 7.2C19.5 16.4 12 21 12 21z"/></svg>`).join('');
    $('coins').textContent = h.coins; $('finds').textContent = h.found.length ? '★ ' + h.found.length : ''; },
  onMsg: m => toast(m),
  onTravel: name => { const t = $('travel'); $('travelName').textContent = name; t.classList.remove('go'); void t.offsetWidth; t.classList.add('go'); },
  onEnter: () => { if (!$('pmap').hidden) drawPipMap(); } });

/* ---------- state ---------- */
/* the whole world is kept; `room` is the one open on the map table right now */
let world = loadSaved(), curId = world.start, room = WORLD.byId(world, curId).room;
const ver = {};                     // bumps whenever a room changes, so its card on the world map is redrawn
function setRoom(r) { room = r; WORLD.byId(world, curId).room = r; ver[curId] = (ver[curId] || 0) + 1; }
let ink = true, landMode = 'hills', hillK = 'up', hillBrush = 3, tool = 'paint', paint = 'g', brush = 1, wallK = '#', wallBox = false, cat = 'nature', placeK = 'oak', grid = true, sel = null;
const undo = [], redo = [];
function loadSaved() {
  try { const t = localStorage.getItem(SAVE_KEY); if (t) return WORLD.parse(t); const o = localStorage.getItem(OLD_KEY); if (o) return WORLD.fromRoom(ROOM.parse(o)); } catch (e) { }
  const r = ROOM.blank(); r.id = 'meadow-1'; return WORLD.fromRoom(r);
}
let saveT = 0;
function changed() { ver[curId] = (ver[curId] || 0) + 1; clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(world)); } catch (e) { } }, 300); updateTris(); $('undoBtn').disabled = !undo.length; draw(); }
function remember(before) { undo.push(before); if (undo.length > 100) undo.shift(); redo.length = 0; }
function doUndo(from, to) { if (!from.length) return; to.push(JSON.stringify(room)); setRoom(ROOM.normalize(JSON.parse(from.pop()))); sel = null; layersAll(); showSel(); changed(); }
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
  SPR.bush = shot(() => ROOM.PROPS.bush.make(4, MODELS.makeMat({ grain: 9 })), 1.05, { ih: 1.05, ly: .45, tilt: 30 });
  SPR.rock = shot(() => ROOM.PROPS.rock.make(5, MODELS.makeMat({ grain: 9 })), .95, { ih: .95, ly: .3, tilt: 30 });
  SPR.mushroom = shot(() => ROOM.PROPS.mushroom.make(1, MODELS.makeMat({ grain: 9 })), .7, { ih: .7, ly: .4, tilt: 25, mapIcon: true });
  SPR.fence = shot(() => ROOM.PROPS.fence.make(1, MODELS.makeMat({ grain: 9 })), 1.15, { ih: 1.2, ly: .5, tilt: 20 });
  SPR.sign = shot(() => ROOM.PROPS.sign.make(1, MODELS.makeMat({ grain: 9 })), .75, { ih: .8, ly: .8, tilt: 10, mapIcon: true });
  SPR.torch = shot(() => ROOM.PROPS.torch.make(1, MODELS.makeMat({ grain: 9 })), .55, { ih: .95, ly: .95, tilt: 10, mapIcon: true });
  SPR.windmill = shot(() => ROOM.PROPS.windmill.make(1, MODELS.makeMat({ grain: 9 })), 2.6, { ih: 3.3, ly: 3, tilt: 15, mapIcon: true });
  SPR.thornbug = shot(() => { const m = MODELS.makeThornbug(); m.scale.setScalar(ROOM.FOES.thornbug.scale); return m; }, 1.5, { ih: 1.3, ly: .4, tilt: 35 });
  SPR.start = shot(() => MODELS.makePip(), 1.0, { ih: 1.25, ly: 1.05, tilt: 12 });
  SPR.chest = shot(() => PIECES.MAKE.chest(), .65, { ih: .75, ly: .35, tilt: 30 });
  SPR.spikes = shot(() => { const m = PIECES.MAKE.spikes(); m.userData.spikes.position.y = -.2; return m; }, .55, { ih: .6, ly: .1, tilt: 45 });
  { const c = document.createElement('canvas'); c.width = c.height = 96; const x = c.getContext('2d');   // a signpost, for the menu
    x.fillStyle = '#8a4d26'; x.fillRect(44, 34, 9, 58); x.beginPath(); x.moveTo(18, 22); x.lineTo(70, 22); x.lineTo(86, 36); x.lineTo(70, 50); x.lineTo(18, 50); x.closePath(); x.fillStyle = '#c98a4a'; x.fill(); x.lineWidth = 3; x.strokeStyle = '#4a2f1f'; x.stroke();
    x.fillStyle = '#4a2f1f'; x.beginPath(); x.moveTo(30, 36); x.lineTo(66, 36); x.lineWidth = 4; x.stroke(); x.beginPath(); x.moveTo(60, 28); x.lineTo(70, 36); x.lineTo(60, 44); x.stroke();
    SPR.exit = { top: c, icon: c, half: .8 }; }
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
  const [rx, rz, rw, rd] = ink ? INK.sheetRect(W(), D()) : [0, 0, W(), D()];
  view.s = Math.max(2, Math.min(aw / rw, ah / rd)); view.x = rx + rw / 2; view.z = rz + rd / 2 - ((top + (ch - bot)) / 2 - ch / 2) / view.s; draw();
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
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const s = view.s, [ox, oz] = toS(0, 0);
  if (ink) {
    INK.desk(ctx, cw, ch); INK.sheet(ctx, W(), D(), toS);
    const [ax, az] = toW(0, 0), [bx, bz] = toW(cw, ch), vis = [Math.max(0, Math.floor(ax)), Math.max(0, Math.floor(az)), Math.min(W(), Math.ceil(bx)), Math.min(D(), Math.ceil(bz))];
    if (vis[2] > vis[0] && vis[3] > vis[1]) { INK.ground(ctx, room, toS, s, vis); INK.heights(ctx, room, toS, s, vis, true); if (grid && s >= 7) INK.pencilGrid(ctx, W(), D(), toS, s); INK.walls(ctx, room, toS, s, vis); }
    INK.border(ctx, W(), D(), toS, s); INK.decor(ctx, room, toS, s);
  } else {
    ctx.fillStyle = '#24301f'; ctx.fillRect(0, 0, cw, ch); ctx.imageSmoothingEnabled = false;
    ctx.drawImage(G, ox, oz, W() * s, D() * s);
    if (grid && s >= 7) {
      ctx.beginPath(); for (let x = 1; x < W(); x++) { const X = Math.round(ox + x * s) + .5; ctx.moveTo(X, oz); ctx.lineTo(X, oz + D() * s); }
      for (let z = 1; z < D(); z++) { const Y = Math.round(oz + z * s) + .5; ctx.moveTo(ox, Y); ctx.lineTo(ox + W() * s, Y); }
      ctx.strokeStyle = 'rgba(30,20,10,.16)'; ctx.lineWidth = 1; ctx.stroke();
    }
    INK.heights(ctx, room, toS, s, [0, 0, W(), D()], false);
    ctx.drawImage(WL, ox, oz, W() * s, D() * s);
    ctx.strokeStyle = '#f5e7d3'; ctx.lineWidth = 2; ctx.strokeRect(ox - 1, oz - 1, W() * s + 2, D() * s + 2);
  }
  drawExits(s);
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
    if (ink && o.t === 'prop' && (o.k === 'oak' || o.k === 'pine')) INK.tree(ctx, o.k, X, Y + s * .3 * o.sc, Math.max(3, s * (o.k === 'pine' ? .85 : 1.05) * o.sc), o.i * 7 + 3);
    else if (ink && o.k === 'fence') INK.fence(ctx, X, Y, s, room.props[o.i].rot);
    else if (ink && o.t !== 'trap') { const isz = sz * (o.t === 'start' ? 1.25 : o.t === 'prop' ? .95 : 1.1); ctx.drawImage(spr.icon, X - isz / 2, Y - isz * .62, isz, isz); }
    else { ctx.save(); ctx.translate(X, Y); ctx.rotate(o.rot); ctx.drawImage(spr.mapIcon ? spr.icon : spr.top, -sz / 2, -sz / 2, sz, sz); ctx.restore(); }
    ctx.globalAlpha = 1;
    if (o.hidden) { ctx.setLineDash([4, 4]); ctx.beginPath(); ctx.arc(X, Y, sz * .5 + 3, 0, 7); ctx.lineWidth = 2; ctx.strokeStyle = '#46c2a8'; ctx.stroke(); ctx.setLineDash([]); }
    if (o.t === 'start') {   // which way Pip faces
      const a = room.start.face * Math.PI / 180, r = sz * .62 + 6, ax = X + Math.sin(a) * r, ay = Y - Math.cos(a) * r;
      ctx.save(); ctx.translate(ax, ay); ctx.rotate(a); ctx.beginPath(); ctx.moveTo(0, -9); ctx.lineTo(8, 5); ctx.lineTo(-8, 5); ctx.closePath(); ctx.fillStyle = '#1f8a77'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); ctx.restore();
    }
  }
  // the box being dragged out, or the brush under the mouse
  if (G1 && G1.box) { const [x0, z0, x1, z1] = boxOf(G1.box), [a, b] = toS(x0, z0); ctx.setLineDash([6, 4]); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.strokeRect(a, b, (x1 - x0 + 1) * s, (z1 - z0 + 1) * s); ctx.setLineDash([]); }
  else if (hover && (tool === 'paint' || tool === 'walls') && !(tool === 'paint' ? brush === 'box' : landMode === 'hills' ? hillBrush === 'box' : wallBox)) { const n = tool === 'paint' ? brush : landMode === 'hills' ? hillBrush : 1, h = (n - 1) / 2, [a, b] = toS(Math.floor(hover[0]) - h, Math.floor(hover[1]) - h); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.strokeRect(a, b, n * s, n * s); }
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
    else if (landMode === 'hills') any = hillCell(x, z) || any;   // hills: the whole box goes up, down or flat
    else if (x === x0 || x === x1 || z === z0 || z === z1) any = wallAt(x + .5, z + .5) || any;   // walls: just the outline, a room
  }
  return any;
}
function addProp(k, x, z, rot) {
  [x, z] = inRoom(snap(x), snap(z));
  const gap = k === 'fence' ? .9 : k === 'windmill' ? 3.5 : 1.2;
  if (room.props.some(p => Math.hypot(p.x - x, p.z - z) < (p.k === 'windmill' ? 3.5 : gap))) return false;
  const natural = ROOM.PROPS[k].occ || k === 'bush' || k === 'rock';
  room.props.push({ k, x, z, rot: rot ?? (natural ? Math.floor(Math.random() * 8) * 45 : 0), s: natural && k !== 'windmill' ? Math.round((.85 + Math.random() * .35) * 20) / 20 : 1, seed: 1 + Math.floor(Math.random() * 9999), ...(k === 'sign' ? { text: '' } : {}) });
  return true;
}
/* hills: each stroke raises or lowers a square once; flatten levels everything to where the stroke began */
function hillAt(x, z) {
  const n = hillBrush === 'box' ? 1 : hillBrush, h = (n - 1) / 2, cx = Math.floor(x), cz = Math.floor(z); let any = false;
  for (let j = -h; j <= h; j++) for (let i = -h; i <= h; i++) any = hillCell(cx + i, cz + j) || any;
  return any;
}
function hillCell(x, z) {
  if (x < 0 || z < 0 || x >= W() || z >= D()) return false; const k = x + ',' + z; if (G1.touched.has(k)) return false; G1.touched.add(k);
  const v = ROOM.levelAt(room, x, z), nv = hillK === 'up' ? v + 1 : hillK === 'down' ? v - 1 : G1.flat;
  return ROOM.setLevel(room, x, z, nv);
}
function addThing(k, x, z) {
  const t = kindOf(k);
  if (t === 'prop') { if (k === 'fence' && G1) { G1.lastPlaced = [x, z]; return null; } return addProp(k, x, z) ? { t, i: room.props.length - 1 } : null; }
  if (t === 'trap') { const cx = mid(x), cz = mid(z); if (cx > W() || cz > D() || room.traps.some(p => p.x === cx && p.z === cz)) return null; room.traps.push({ k, x: cx, z: cz }); return { t, i: room.traps.length - 1 }; }
  if (t === 'exit') return { t, i: placeExit(exitFrom(x, z)) };
  [x, z] = inRoom(snap(x), snap(z));
  if (t === 'item') { if (room.items.some(p => Math.hypot(p.x - x, p.z - z) < .9)) return null; room.items.push({ k, x, z }); return { t, i: room.items.length - 1 }; }
  if (t === 'chest') { room.chests.push({ x, z, rot: 0, holds: 'coins' }); return { t, i: room.chests.length - 1 }; }
  if (t === 'foe') { room.foes.push({ k, x, z, patrol: ROOM.fitBox([x - 5, z - 5, 10, 10], W(), D()) }); return { t, i: room.foes.length - 1 }; }
  room.start.x = x; room.start.z = z; return { t: 'start' };
}
/* a path out sits on whichever edge the finger is closest to */
function exitFrom(x, z, ew = 4) {
  const d = { n: z, s: D() - z, w: x, e: W() - x }, side = Object.keys(d).reduce((a, b) => d[a] <= d[b] ? a : b);
  const len = side === 'n' || side === 's' ? W() : D(), along = side === 'n' || side === 's' ? x : z;
  return { side, at: Math.max(0, Math.min(len - ew, Math.round(along - ew / 2))), w: ew };
}
const exitMid = e => { const m = e.at + e.w / 2; return e.side === 'n' ? [m, 0] : e.side === 's' ? [m, D()] : e.side === 'w' ? [0, m] : [W(), m]; };
function placeExit(e, keep) {
  const other = room.exits.findIndex(o => o.side === e.side);
  if (keep !== undefined) { if (other >= 0 && other !== keep) return keep; Object.assign(room.exits[keep], e); return keep; }
  if (other >= 0) { room.exits[other] = e; return other; } room.exits.push(e); return room.exits.length - 1;
}
function drawExits(s) {
  room.exits.forEach((e, i) => {
    const along = e.side === 'n' || e.side === 's', [ax, az] = along ? [e.at, e.side === 'n' ? 0 : D()] : [e.side === 'w' ? 0 : W(), e.at], [bx, bz] = along ? [e.at + e.w, az] : [ax, e.at + e.w];
    const [A, B] = toS(ax, az), [C2, D2] = toS(bx, bz), [ox, oz] = WORLD.STEP[e.side], on = sel && sel.t === 'exit' && sel.i === i;
    const t = WORLD.travel(world, curId, e.side), label = t ? 'to ' + WORLD.byId(world, t.to).room.name : 'uncharted';
    ctx.save(); ctx.lineCap = 'butt';
    ctx.lineWidth = Math.max(4, s * .45); ctx.strokeStyle = ink ? '#efdfb8' : '#e9741f'; ctx.beginPath(); ctx.moveTo(A, B); ctx.lineTo(C2, D2); ctx.stroke();
    // a dotted trail leading out, an arrowhead, and where it goes
    const mx = (A + C2) / 2, my = (B + D2) / 2, L = s * 1.5, ex = mx + ox * L, ey = my + oz * L;
    ctx.setLineDash([s * .25, s * .22]); ctx.lineWidth = Math.max(1.5, s * .14); ctx.strokeStyle = on ? '#1f8a77' : '#b8452a'; ctx.beginPath(); ctx.moveTo(mx - ox * s * .6, my - oz * s * .6); ctx.lineTo(ex, ey); ctx.stroke(); ctx.setLineDash([]);
    const ah = Math.max(6, s * .55); ctx.beginPath(); ctx.moveTo(ex + ox * ah, ey + oz * ah); ctx.lineTo(ex - oz * ah * .7, ey + ox * ah * .7); ctx.lineTo(ex + oz * ah * .7, ey - ox * ah * .7); ctx.closePath(); ctx.fillStyle = on ? '#1f8a77' : '#b8452a'; ctx.fill();
    // where it leads, written just inside the room beside the gap
    const fs = Math.max(10, s * .95); ctx.font = `${fs}px ${INK.FONT}`; ctx.textBaseline = 'middle';
    ctx.textAlign = e.side === 'w' ? 'left' : e.side === 'e' ? 'right' : 'center';
    const lx = mx - ox * s * 1.1, ly = my - oz * s * 1.1, tw = ctx.measureText(label).width;
    const lbx = ctx.textAlign === 'left' ? lx - 4 : ctx.textAlign === 'right' ? lx - tw - 4 : lx - tw / 2 - 4;
    ctx.fillStyle = 'rgba(243,230,196,.85)'; ctx.fillRect(lbx, ly - fs * .62, tw + 8, fs * 1.24);
    ctx.fillStyle = t ? '#3e2414' : '#a8402a'; ctx.fillText(label, lx, ly);
    if (on) { ctx.lineWidth = 3; ctx.strokeStyle = '#1f8a77'; ctx.strokeRect(Math.min(A, C2) - 6, Math.min(B, D2) - 6, Math.abs(C2 - A) + 12, Math.abs(D2 - B) + 12); }
    ctx.restore();
  });
}
function hitTest(sx, sy) {
  if (sel && sel.t === 'foe') { const f = room.foes[sel.i], [hx, hy] = toS(f.patrol[0] + f.patrol[2], f.patrol[1] + f.patrol[3]); if (Math.hypot(sx - hx, sy - hy) < 26) return { t: 'patrol', i: sel.i }; }
  let best = null, bd = 1e9;
  const test = (t, i, x, z, r) => { const [X, Y] = toS(x, z), d = Math.hypot(sx - X, sy - Y); if (d < Math.max(22, r * view.s) && d <= bd) { bd = d; best = { t, i }; } };
  room.traps.forEach((p, i) => test('trap', i, p.x, p.z, .55));
  room.props.forEach((p, i) => test('prop', i, p.x, p.z, (ROOM.PROPS[p.k].reach * .55 + .3) * p.s));
  room.foes.forEach((f, i) => test('foe', i, f.x, f.z, 1.2));
  room.items.forEach((p, i) => test('item', i, p.x, p.z, .6));
  room.chests.forEach((p, i) => test('chest', i, p.x, p.z, .7));
  room.exits.forEach((e, i) => { const [x, z] = exitMid(e); test('exit', i, x, z, e.w / 2); });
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
    $('widerBtn').hidden = $('narrowBtn').hidden = sel.t !== 'exit';
    $('writeBtn').hidden = !(sel.t === 'prop' && o.k === 'sign');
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
  else if (tool === 'walls' && landMode === 'hills') { G1.touched = new Set(); G1.flat = ROOM.levelAt(room, Math.max(0, Math.min(W() - 1, Math.floor(x))), Math.max(0, Math.min(D() - 1, Math.floor(z))));
    if (hillBrush === 'box') G1.box = [Math.floor(x), Math.floor(z), Math.floor(x), Math.floor(z)]; else G1.did = hillAt(x, z); }
  else if (tool === 'walls') { if (wallBox) G1.box = [Math.floor(x), Math.floor(z), Math.floor(x), Math.floor(z)]; else G1.did = wallAt(x, z); }
  else if (tool === 'place') {
    const h = addThing(placeK, x, z);
    if (h) { G1.did = true; if (h.t === 'foe' || h.t === 'chest' || h.t === 'start' || h.t === 'exit') G1.drag = { ...h, dx: 0, dz: 0 }; if (h.t === 'foe') sel = h; }
    G1.lastPlaced = [x, z];
  } else if (tool === 'move') {
    const h = hitTest(sx, sy);
    if (h) { sel = h.t === 'patrol' ? { t: 'foe', i: h.i } : h; const o = objOf(h); G1.drag = { ...h, dx: (o.x ?? x) - x, dz: (o.z ?? z) - z }; }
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
    for (let i = 1; i <= n; i++) { const px = lx + (x - lx) * i / n, pz = lz + (z - lz) * i / n; any = (tool === 'paint' ? paintAt(px, pz) : landMode === 'hills' ? hillAt(px, pz) : wallAt(px, pz)) || any; }
    if (any) { G1.did = true; changed(); }
  } else if (G1.drag) {
    const d = G1.drag;
    if (d.t === 'exit') { const o = room.exits[d.i]; d.i = placeExit(exitFrom(x, z, o.w), d.i); }
    else if (d.t === 'patrol') { const f = room.foes[d.i]; f.patrol = ROOM.fitBox([f.patrol[0], f.patrol[1], snap(x) - f.patrol[0], snap(z) - f.patrol[1]], W(), D()); }
    else { const o = objOf(d); let [nx, nz] = inRoom(snap(x + d.dx), snap(z + d.dz));
      if (d.t === 'trap') { nx = Math.min(W() - .5, mid(x + d.dx)); nz = Math.min(D() - .5, mid(z + d.dz)); }
      if (d.t === 'foe') o.patrol = ROOM.fitBox([o.patrol[0] + nx - o.x, o.patrol[1] + nz - o.z, o.patrol[2], o.patrol[3]], W(), D());
      o.x = nx; o.z = nz; }
    G1.did = true; changed();
  } else if (tool === 'place') {
    const [px, pz] = G1.lastPlaced, k = placeK, t = kindOf(k), gap = SPACING[k] || (t === 'trap' ? 1 : 0);
    if (gap && Math.hypot(x - px, z - pz) >= gap) {
      const a = Math.random() * 6.28, j = t === 'prop' && ROOM.PROPS[k].occ ? gap * .35 : 0;
      if (k === 'fence') { const deg = Math.round(Math.atan2(-(z - pz), x - px) * 180 / Math.PI / 15) * 15, ang = deg * Math.PI / 180;
        if (addProp(k, px + Math.cos(ang) * gap / 2, pz - Math.sin(ang) * gap / 2, (deg + 360) % 360)) { G1.did = true; changed(); }
        G1.lastPlaced = [px + Math.cos(ang) * gap, pz - Math.sin(ang) * gap]; G1.last = [x, z]; return; }
      if (addThing(k, x + Math.cos(a) * j, z + Math.sin(a) * j)) { G1.did = true; changed(); }
      G1.lastPlaced = [x, z];
    }
  }
  G1.last = [x, z];
}
function end() {
  if (!G1) return;
  if (G1.box) { G1.did = applyBox(); G1.box = null; }
  if (tool === 'place' && placeK === 'fence' && !G1.did && G1.lastPlaced) G1.did = addProp('fence', G1.lastPlaced[0], G1.lastPlaced[1], 0);
  if (G1.did) { remember(G1.before); changed(); }
  if (tool === 'place' && kindOf(placeK) === 'foe' && G1.did) toast('Move tool: drag the orange dot to set its patrol');
  if (tool === 'place' && kindOf(placeK) === 'chest' && G1.did) toast('Move tool: tap the chest to choose what it holds');
  G1 = null; draw();
}
function cancel() { if (G1 && G1.did) { setRoom(JSON.parse(G1.before)); layersAll(); changed(); } G1 = null; draw(); }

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
  } else if (tool === 'walls' && landMode === 'hills') {
    h = '<div class="cats"><button data-land="hills" aria-pressed="true">Hills and cliffs</button><button data-land="walls" aria-pressed="false">Walls</button></div><div class="picks">' +
      Object.entries(HILLS).map(([k, n]) => `<button class="pick" data-hill="${k}" aria-pressed="${k === hillK}"><b class="x">${k === 'up' ? '▲' : k === 'down' ? '▼' : '▬'}</b>${n}</button>`).join('') +
      `<button class="pick size" id="hillBrush" aria-label="Brush size"><b>${hillBrush === 'box' ? '▭' : hillBrush + '×' + hillBrush}</b>${hillBrush === 'box' ? 'Whole box' : 'Brush'}</button></div>`;
  } else if (tool === 'walls') {
    h = '<div class="cats"><button data-land="hills" aria-pressed="false">Hills and cliffs</button><button data-land="walls" aria-pressed="true">Walls</button></div><div class="picks">' + WALLKINDS.map(k => `<button class="pick" data-wall="${k}" aria-pressed="${k === wallK}">${k === '.' ? '<b class="x">✕</b>' : `<span class="sw wall${k === '-' ? ' low' : ''}" style="background-image:url(${k === 'x' ? ART.walls.crackSide : ART.walls.side})"></span>`}${WALLNAME[k]}</button>`).join('') +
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
  else if (b.dataset.land) { landMode = b.dataset.land; tray(); if (landMode === 'hills') toast('Raise ground one step per stroke. Pip climbs 1 step, jumps 2'); }
  else if (b.dataset.hill) { hillK = b.dataset.hill; tray(); if (hillK === 'flat') toast('Flatten: everything goes to the height where you start'); }
  else if (b.id === 'hillBrush') { hillBrush = hillBrush === 1 ? 3 : hillBrush === 3 ? 5 : hillBrush === 5 ? 'box' : 1; tray(); }
  else if (b.dataset.cat) { cat = b.dataset.cat; if (!CATS[cat].kinds.includes(placeK)) placeK = CATS[cat].kinds[0]; tray(); }
  else if (b.dataset.place) { placeK = b.dataset.place; tray(); const t = kindOf(placeK);
    toast(t === 'start' ? 'Tap where Pip should begin' : t === 'foe' ? 'Tap to place a Thornbug' : t === 'prop' ? (placeK === 'fence' ? 'Drag to build a fence' : placeK === 'sign' ? 'Tap to place. Move tool: Write on it' : placeK === 'mushroom' ? 'Pip bounces high off these' : ['windmill'].includes(placeK) ? 'Tap to place it' : 'Tap to plant, drag to scatter') : placeK === 'coin' ? 'Tap for a coin, drag for a trail' : t === 'trap' ? 'Tap or drag to lay spikes' : t === 'exit' ? 'Tap near an edge to open a path out' : 'Tap to place it. Move tool can hide it'); }
  else if (b.id === 'brushBtn') { brush = brush === 1 ? 3 : brush === 3 ? 5 : brush === 5 ? 'box' : 1; tray(); if (brush === 'box') toast('Drag corner to corner to fill a box'); }
  else if (b.id === 'wallShape') { wallBox = !wallBox; tray(); if (wallBox) toast('Drag corner to corner to wall in a room'); }
});
$('undoBtn').onclick = () => doUndo(undo, redo);
$('turnBtn').onclick = () => { if (!sel) return; remember(JSON.stringify(room)); if (sel.t === 'start') room.start.face = (room.start.face + 45) % 360; else { const p = objOf(sel); p.rot = (p.rot + (sel.t === 'chest' ? 90 : 45)) % 360; } changed(); };
$('holdBtn').onclick = () => { if (!sel || sel.t !== 'chest') return; remember(JSON.stringify(room)); const c = objOf(sel); c.holds = ROOM.HOLDS[(ROOM.HOLDS.indexOf(c.holds) + 1) % ROOM.HOLDS.length]; showSel(); changed(); };
$('hideBtn').onclick = () => { if (!sel) return; remember(JSON.stringify(room)); const o = objOf(sel); if (o.hidden) delete o.hidden; else o.hidden = true; toast(o.hidden ? 'Hidden: it appears when Pip comes close' : 'Out in the open'); showSel(); changed(); };
$('writeBtn').onclick = () => { if (!sel) return; const o = objOf(sel); $('signText').value = o.text || ''; $('signSheet').hidden = false; setTimeout(() => $('signText').focus(), 50); };
$('signDone').onclick = () => { const o = sel && objOf(sel); if (o && o.k === 'sign') { const t = $('signText').value.replace(/\s+/g, ' ').trim().slice(0, 140); if (t !== o.text) { remember(JSON.stringify(room)); o.text = t; changed(); } } $('signSheet').hidden = true; };
$('widerBtn').onclick = () => resizeExit(2); $('narrowBtn').onclick = () => resizeExit(-2);
function resizeExit(dw) { if (!sel || sel.t !== 'exit') return; remember(JSON.stringify(room)); const e = room.exits[sel.i], len = e.side === 'n' || e.side === 's' ? W() : D(), m = e.at + e.w / 2; e.w = Math.max(2, Math.min(10, e.w + dw)); e.at = Math.max(0, Math.min(len - e.w, Math.round(m - e.w / 2))); changed(); }
$('delBtn').onclick = () => { if (!sel || sel.t === 'start') return; remember(JSON.stringify(room)); room[LIST[sel.t]].splice(sel.i, 1); sel = null; showSel(); changed(); };
$('menuBtn').onclick = () => { $('menu').dataset.scope = 'room'; $('menu').hidden = false; };
$('menu').onclick = e => {
  const b = e.target.closest('[data-act]'); $('menu').hidden = true; if (!b) return;
  const a = b.dataset.act;
  if (a === 'new') ask('Start a new room?', 'This one is cleared. Undo brings it back.', () => { remember(JSON.stringify(room)); const nb = ROOM.blank(room.type); nb.id = room.id; nb.name = room.name; nb.exits = room.exits; setRoom(nb); sel = null; layersAll(); fit(); changed(); toast('New empty meadow'); });
  if (a === 'copy') navigator.clipboard.writeText(ROOM.toText(room)).then(() => toast('Room file copied. Paste it anywhere to keep it.'), () => toast('Copying is blocked here. Use Save room file.'));
  if (a === 'saveworld') { const blob = new Blob([WORLD.toText(world)], { type: 'application/json' }), u = URL.createObjectURL(blob), l = document.createElement('a'); l.href = u; l.download = WORLD.slug(world.name) + '.world.json'; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 2000); toast('Saved the whole world'); }
  if (a === 'copyworld') navigator.clipboard.writeText(WORLD.toText(world)).then(() => toast('World file copied: every room in one file'), () => toast('Copying is blocked here. Use Save world file.'));
  if (a === 'settings') roomSettings();
  if (a === 'save') { const blob = new Blob([ROOM.toText(room)], { type: 'application/json' }), u = URL.createObjectURL(blob), l = document.createElement('a'); l.href = u; l.download = room.id + '.room.json'; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 2000); toast('Saved ' + room.id + '.room.json'); }
  if (a === 'open') $('fileIn').click();
  if (a === 'demo') ask('Open the dungeon demo?', 'It replaces this room. Undo brings it back.', () => { remember(JSON.stringify(room)); const dm = ROOM.parse(window.__DEMO); dm.id = room.id; dm.exits = room.exits; setRoom(dm); sel = null; layersAll(); fit(); changed(); toast('Dungeon demo: find the cracked wall'); });
  if (a === 'grid') { grid = !grid; b.textContent = 'Grid lines: ' + (grid ? 'on' : 'off'); draw(); }
  if (a === 'fit') fit();
  if (a === 'style') { ink = !ink; b.textContent = 'Map style: ' + (ink ? 'ink' : 'survey'); fit(); }
  if (a === 'redo') doUndo(redo, undo);
  if (a === 'help') $('help').hidden = false;
};
function ask(q, p, yes) { $('askQ').textContent = q; $('askP').textContent = p; $('ask').hidden = false; $('askYes').onclick = () => { $('ask').hidden = true; yes(); }; $('askNo').onclick = () => { $('ask').hidden = true; }; }
$('helpOk').onclick = () => { $('help').hidden = true; try { localStorage.setItem('pip.builder.helped', '1'); } catch (e) { } };
$('fileIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try { const raw = JSON.parse(await f.text());
    if (raw.format === 'pip-world') { const w = WORLD.normalize(raw); ask('Open this world?', w.rooms.length + ' rooms. It replaces your whole world map.', () => { world = w; openRoom(w.start); showWorld(); toast('Opened ' + f.name); }); }
    else { const r = ROOM.normalize(raw); remember(JSON.stringify(room)); r.id = room.id; r.exits = room.exits.length ? room.exits : r.exits; setRoom(r); sel = null; layersAll(); fit(); changed(); toast('Opened ' + f.name + ' into this room'); } }
  catch (err) { toast(err instanceof SyntaxError ? 'That file is not a room file' : err.message); }
};
let toastT = 0;
function toast(msg) { const t = $('toast'); t.style.bottom = (!$('play').hidden ? 120 : !$('worldv').hidden ? $('wbottom').offsetHeight + 12 : $('bottom').offsetHeight + 12) + 'px'; t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600); }
function updateTris() {
  const e = ROOM.estimate(room);
  $('rname').textContent = room.name + ' · ' + W() + '×' + D();
  $('rtri').textContent = e.total.toLocaleString() + ' triangles in room';
}


/* ---------- the world map: every room as a card on one big sheet ---------- */
const wcv = $('wmap'), wctx = wcv.getContext('2d');
let wdpr = 1, wcw = 0, wch = 0, wsel = null, wfitted = false;
const wv = { x: 0, z: 0, C: 120 };
const wToS = (c, r) => [(c - wv.x) * wv.C + wcw / 2, (r - wv.z) * wv.C + wch / 2];
const wToW = (sx, sy) => [(sx - wcw / 2) / wv.C + wv.x, (sy - wch / 2) / wv.C + wv.z];
const thumbs = {};
function thumbOf(e) { const k = (ver[e.id] || 0) + ':' + e.room.size + ':' + e.room.type; if (!thumbs[e.id] || thumbs[e.id].k !== k) thumbs[e.id] = { k, c: INK.thumb(e.room, 160) }; return thumbs[e.id].c; }
function wfit() {
  const [c0, r0, c1, r1] = WORLD.bounds(world), top = $('wtop').getBoundingClientRect().bottom + 6, bot = wch - $('wbottom').getBoundingClientRect().top + 6;
  const cols = c1 - c0 + 1 + 2.7, rows = r1 - r0 + 1 + 3.35;
  wv.C = Math.max(40, Math.min((wcw - 12) / cols, (wch - top - bot) / rows, 240)); wv.x = (c0 + c1 + 1) / 2; wv.z = (r0 + r1 + 1) / 2 - .22 - ((top + wch - bot) / 2 - wch / 2) / wv.C; wdraw();
}
function wresize() { wdpr = Math.min(3, devicePixelRatio || 1); wcw = wcv.clientWidth; wch = wcv.clientHeight; wcv.width = Math.round(wcw * wdpr); wcv.height = Math.round(wch * wdpr); if (!wfitted && wcw) { wfitted = true; wfit(); } wdraw(); }
let wq = false; function wdraw() { if (wq) return; wq = true; requestAnimationFrame(wrender); }
let wdrag = null;
function wrender() {
  wq = false; if (!wcw) return;
  wctx.setTransform(wdpr, 0, 0, wdpr, 0, 0); INK.desk(wctx, wcw, wch);
  INK.world(wctx, world, { toS: wToS, C: wv.C, thumbs: thumbOf, sel: wsel, cur: curId, plus: true });
  if (wdrag && wdrag.id && wdrag.moved) { const [c, r] = wToW(wdrag.x, wdrag.y), [X, Y] = wToS(Math.floor(c) + .14, Math.floor(r) + .14), free = !WORLD.atCell(world, Math.floor(c), Math.floor(r));
    wctx.setLineDash([8, 6]); wctx.lineWidth = 3; wctx.strokeStyle = free ? '#1f8a77' : '#a8402a'; wctx.strokeRect(X, Y, wv.C * .72, wv.C * .72); wctx.setLineDash([]); }
  const n = world.rooms.length; $('wcount').textContent = n + ' of ' + WORLD.MAX + ' rooms';
  $('wname').textContent = world.name;
  const e = wsel && WORLD.byId(world, wsel); $('wbuild').disabled = !e; $('wstart').disabled = !e || world.start === wsel; $('wdel').disabled = !e || n < 2;
}
function saveWorld() { clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(world)); } catch (e) { } }, 200); }
function openRoom(id) { curId = id; room = WORLD.byId(world, id).room; undo.length = redo.length = 0; sel = null; $('undoBtn').disabled = true; layersAll(); view.fitted = false; resize(); updateTris(); }
function showWorld() { $('edit').hidden = true; $('play').hidden = true; $('worldv').hidden = false; wsel = curId; wfitted = false; wresize(); setTimeout(() => toast(world.rooms.length < 2 ? 'Tap a + square to add a room next door' : 'Tap a room to pick it. Tap the gap between rooms to open or close a path'), 300); }
function showRoom() { $('worldv').hidden = true; $('play').hidden = true; $('edit').hidden = false; resize(); }
/* taps on the world map: a room picks it (a second tap opens it), a + square adds a room, the gap between two rooms opens or closes the path */
function wtap(sx, sy) {
  const [cx, cz] = wToW(sx, sy), c = Math.floor(cx), r = Math.floor(cz), fx = cx - c, fz = cz - r, e = WORLD.atCell(world, c, r);
  const inner = fx > .12 && fx < .88 && fz > .12 && fz < .88;
  if (e && inner) { if (wsel === e.id) { openRoom(e.id); showRoom(); } else wsel = e.id; return wdraw(); }
  let pair = null;
  if (fx >= .86) pair = [c, r, 'e']; else if (fx <= .14) pair = [c - 1, r, 'e']; else if (fz >= .86) pair = [c, r, 's']; else if (fz <= .14) pair = [c, r - 1, 's'];
  if (pair) { const A = WORLD.atCell(world, pair[0], pair[1]), B = A && WORLD.neighbour(world, A, pair[2]);
    if (A && B) { const j = WORLD.joins(world).find(j => j.a === A.id && j.b === B.id), on = j.state !== 'both'; WORLD.setPath(world, A.id, pair[2], on); ver[A.id] = (ver[A.id] || 0) + 1; ver[B.id] = (ver[B.id] || 0) + 1;
      toast(on ? 'Path opened: ' + A.room.name + ' to ' + B.room.name : 'Path closed'); saveWorld(); return wdraw(); } }
  if (!e && inner) {
    const nextTo = ['n', 's', 'e', 'w'].some(sd => WORLD.atCell(world, c + WORLD.STEP[sd][0], r + WORLD.STEP[sd][1]));
    if (nextTo && world.rooms.length < WORLD.MAX) return pickType('A new room', 'What kind of land is it?', t => { const ne = WORLD.addRoom(world, c, r, t); if (ne) { wsel = ne.id; for (const sd of ['n', 's', 'e', 'w']) { const nb = WORLD.neighbour(world, ne, sd); if (nb) ver[nb.id] = (ver[nb.id] || 0) + 1; } saveWorld(); wdraw(); toast(ne.room.name + ' added, joined to its neighbours. Tap it again to build it'); } });
    if (world.rooms.length >= WORLD.MAX) toast('That is ' + WORLD.MAX + ' rooms, the most a world holds');
  }
  wsel = null; wdraw();
}
const WP = new Map(); let wpinch = null;
wcv.addEventListener('pointerdown', e => {
  wcv.setPointerCapture(e.pointerId); WP.set(e.pointerId, [e.offsetX, e.offsetY]);
  if (WP.size === 1) { const [cx, cz] = wToW(e.offsetX, e.offsetY), c = Math.floor(cx), r = Math.floor(cz), fx = cx - c, fz = cz - r, room0 = WORLD.atCell(world, c, r);
    wdrag = { x0: e.offsetX, y0: e.offsetY, x: e.offsetX, y: e.offsetY, lx: e.offsetX, ly: e.offsetY, id: room0 && fx > .12 && fx < .88 && fz > .12 && fz < .88 ? room0.id : null, moved: false }; }
  else if (WP.size === 2) { wdrag = null; const [a, b] = [...WP.values()]; wpinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), C: wv.C, w: wToW((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) }; }
});
wcv.addEventListener('pointermove', e => {
  if (!WP.has(e.pointerId)) return; WP.set(e.pointerId, [e.offsetX, e.offsetY]);
  if (wpinch && WP.size >= 2) { const [a, b] = [...WP.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    wv.C = Math.min(600, Math.max(30, wpinch.C * d / Math.max(10, wpinch.d))); wv.x = wpinch.w[0] - (c[0] - wcw / 2) / wv.C; wv.z = wpinch.w[1] - (c[1] - wch / 2) / wv.C; return wdraw(); }
  if (!wdrag) return; wdrag.x = e.offsetX; wdrag.y = e.offsetY;
  if (Math.hypot(wdrag.x - wdrag.x0, wdrag.y - wdrag.y0) > 10) wdrag.moved = true;
  if (wdrag.moved && !wdrag.id) { wv.x -= (e.offsetX - wdrag.lx) / wv.C; wv.z -= (e.offsetY - wdrag.ly) / wv.C; }
  wdrag.lx = e.offsetX; wdrag.ly = e.offsetY; wdraw();
});
const wlift = e => {
  if (!WP.has(e.pointerId)) return; WP.delete(e.pointerId);
  if (wpinch) { if (!WP.size) wpinch = null; return; }
  const d = wdrag; wdrag = null; if (!d) return;
  if (!d.moved) wtap(e.offsetX, e.offsetY);
  else if (d.id) { const [cx, cz] = wToW(d.x, d.y), c = Math.floor(cx), r = Math.floor(cz), en = WORLD.byId(world, d.id);
    if (!WORLD.atCell(world, c, r)) { en.at = [c, r]; wsel = en.id; saveWorld(); toast('Moved ' + en.room.name + '. Paths join rooms that sit side by side'); } }
  wdraw();
};
wcv.addEventListener('pointerup', wlift); wcv.addEventListener('pointercancel', wlift);
wcv.addEventListener('wheel', e => { e.preventDefault(); const w = wToW(e.offsetX, e.offsetY); wv.C = Math.min(600, Math.max(30, wv.C * Math.exp(-e.deltaY * .0015))); wv.x = w[0] - (e.offsetX - wcw / 2) / wv.C; wv.z = w[1] - (e.offsetY - wch / 2) / wv.C; wdraw(); }, { passive: false });
new ResizeObserver(wresize).observe(wcv);
$('worldBtn').onclick = showWorld;
$('wbuild').onclick = () => { if (wsel) { openRoom(wsel); showRoom(); } };
$('wstart').onclick = () => { if (!wsel) return; world.start = wsel; saveWorld(); wdraw(); toast('Pip starts his journey in ' + WORLD.byId(world, wsel).room.name); };
$('wdel').onclick = () => { const e = wsel && WORLD.byId(world, wsel); if (!e) return; ask('Tear out ' + e.room.name + '?', 'The room and everything in it is removed from the world.', () => { WORLD.removeRoom(world, e.id); if (curId === e.id) openRoom(world.start); wsel = null; saveWorld(); wdraw(); }); };
$('wplay').onclick = () => playFrom(world.start, 'world');
$('wmenuBtn').onclick = () => { $('menu').dataset.scope = 'world'; $('menu').hidden = false; };

/* ---------- picking a room type, and the room's settings ---------- */
function typeCard(k) {
  const A = ART.types[k], c = document.createElement('canvas'); c.width = 160; c.height = 84; const x = c.getContext('2d');
  const draw = (u, y, h) => new Promise(res => { const im = new Image(); im.onload = () => { x.drawImage(im, 0, y, 160, h); res(); }; im.src = u; });
  draw(A.sky, 0, 84).then(() => draw(A.mtn, 30, 160 / A.mtnAspect)).then(() => draw(A.hills, 84 - 160 / A.hillsAspect, 160 / A.hillsAspect));
  return c;
}
function pickType(title, sub, cb, current) {
  $('typesQ').textContent = title; $('typesP').textContent = sub;
  const list = $('typesList'); list.innerHTML = '';
  for (const k of Object.keys(ROOM.TYPES)) { if (!ART.types[k]) continue; const b = document.createElement('button'); b.className = 'tcard'; b.setAttribute('aria-pressed', k === current); b.append(typeCard(k)); b.append(ROOM.TYPES[k].name); b.onclick = () => { $('types').hidden = true; cb(k); }; list.append(b); }
  $('types').hidden = false;
}
$('typesNo').onclick = () => { $('types').hidden = true; };
function roomSettings() {
  $('rsName').value = room.name; $('rset').hidden = false;
  $('rsType').textContent = ROOM.TYPES[room.type].name; $('rsType').onclick = () => pickType('Room type', 'It sets the sky, the hills and the fog.', t => { remember(JSON.stringify(room)); room.type = t; changed(); $('rsType').textContent = ROOM.TYPES[t].name; }, room.type);
  document.querySelectorAll('#rsSize button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.n === room.size[0]));
}
$('rsSize').onclick = e => { const b = e.target.closest('button'); if (!b) return; const n = +b.dataset.n; if (n === room.size[0] && n === room.size[1]) return; remember(JSON.stringify(room)); const r = JSON.parse(JSON.stringify(room)); r.size = [n, n]; setRoom(ROOM.normalize(r)); layersAll(); fit(); changed(); roomSettings(); toast('Room is now ' + n + ' by ' + n + ' squares'); };
$('rsDone').onclick = () => { const nm = $('rsName').value.trim().slice(0, 40); if (nm && nm !== room.name) { remember(JSON.stringify(room)); room.name = nm; changed(); } $('rset').hidden = true; };

/* ---------- play: save the world file, read it back the way the game does, and drop Pip in ---------- */
let playOrigin = 'room';
function playFrom(id, origin) {
  const w = WORLD.parse(WORLD.toText(world));
  playOrigin = origin;
  // the drawing fades away as the camera swoops down from above into the real place
  const src = origin === 'world' ? wcv : cv, fm = $('fadeMap'); fm.width = src.width; fm.height = src.height; fm.getContext('2d').drawImage(src, 0, 0); fm.classList.remove('go'); fm.style.opacity = 1;
  $('edit').hidden = true; $('worldv').hidden = true; $('play').hidden = false; $('pmap').hidden = true;
  game.playWorld(w, id, ART); game.start();
  requestAnimationFrame(() => requestAnimationFrame(() => { fm.style.opacity = ''; fm.classList.add('go'); }));
  setTimeout(() => toast('Tap or hold to walk'), 1700);
}
$('playBtn').onclick = () => playFrom(curId, 'room');
$('backBtn').onclick = () => { game.stop(); $('play').hidden = true; if (playOrigin === 'world') showWorld(); else showRoom(); };
/* Pip's own map while playing: only the rooms he has been to are drawn in */
const pcv = $('pmapCv'), pctx = pcv.getContext('2d');
function drawPipMap() {
  const r = pcv.getBoundingClientRect(), d = Math.min(3, devicePixelRatio || 1); pcv.width = r.width * d; pcv.height = r.height * d; pctx.setTransform(d, 0, 0, d, 0, 0);
  const [c0, r0, c1, r1] = WORLD.bounds(world), C = Math.min(r.width / (c1 - c0 + 1 + 1.2), (r.height - 40) / (r1 - r0 + 1 + 2.2), 200), cx = (c0 + c1 + 1) / 2, cz = (r0 + r1 + 1) / 2 - .2;
  pctx.clearRect(0, 0, r.width, r.height);
  INK.world(pctx, world, { toS: (c, z) => [(c - cx) * C + r.width / 2, (z - cz) * C + r.height / 2], C, thumbs: thumbOf, cur: game.world?.id, fog: game.session.visited, plus: false, pip: SPR.start?.icon });
  const seen = game.session.visited.size; $('pmapNote').textContent = 'Mapped ' + seen + ' of ' + world.rooms.length + ' rooms · tap to close';
}
$('pmapBtn').onclick = () => { $('pmap').hidden = false; drawPipMap(); };
$('pmap').onclick = () => { $('pmap').hidden = true; };
$('atkBtn').onclick = () => game.attack(); $('jumpBtn').onclick = () => game.jump(); $('rollBtn').onclick = () => game.roll();

/* ---------- start ---------- */
// Pip's painted texture loads a moment after the page starts: take the pictures again once it's in
THREE.DefaultLoadingManager.onLoad = () => { THREE.DefaultLoadingManager.onLoad = () => { }; sprites(); tray(); draw(); };
sprites(); layersAll(); tray(); updateTris();
document.fonts?.ready.then(() => draw());
document.fonts?.load('20px "IM Fell English SC"').then(() => draw(), () => { });
new ResizeObserver(resize).observe(cv); resize();
let seenHelp = false; try { seenHelp = !!localStorage.getItem('pip.builder.helped'); } catch (e) { }
if (!seenHelp) toast('Two fingers move and zoom the map');
window.__builder = { get room() { return room; }, set room(r) { const n = ROOM.normalize(r); n.id = room.id; setRoom(n); layersAll(); changed(); }, get world() { return world; }, set world(w) { world = WORLD.normalize(w); openRoom(world.start); }, openRoom, showWorld, showRoom, WORLD, wv: () => wv, wToS: (c, r) => wToS(c, r), game, view, toS, toW, fit, ROOM, MODELS, PIECES, estimate: () => ROOM.estimate(room), setTool,
  pick: k => { if (PAINTS.includes(k)) paint = k; else if (WALLKINDS.includes(k)) wallK = k; else { placeK = k; cat = Object.keys(CATS).find(c => CATS[c].kinds.includes(k)); } tray(); },
  brush: n => { brush = n; tray(); }, wallBox: v => { wallBox = v; tray(); } };
}
