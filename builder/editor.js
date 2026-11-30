/* ======================= builder/editor.js =======================
   The level builder: a top-down map of the room file. Everything it edits is the room file itself
   (shared/room.js), and Play reads that file back through the same loader the game uses. */
{
const ART = window.__ROOMART, $ = id => document.getElementById(id);
const SAVE_KEY = 'pip.builder.room.v1';
const PAINTS = ['g', 'd', 'c'];                    // this first slice: grass, dirt, cobblestone
const PLACE = ['oak', 'pine', 'thornbug', 'start'];
const SPACING = { oak: 2.6, pine: 2.1 };            // scatter gap, in squares

const game = PLAY.create({ canvas: $('cv'), wrap: $('view'), onTris: (n) => { $('ptriN').textContent = n.toLocaleString(); $('pbar').style.width = Math.max(.6, n / 1e6 * 100) + '%'; } });

/* ---------- state ---------- */
let room = loadSaved() || ROOM.blank();
let tool = 'paint', paint = 'g', brush = 1, placeK = 'oak', grid = true, sel = null;
const undo = [], redo = [];
function loadSaved() { try { const t = localStorage.getItem(SAVE_KEY); return t ? ROOM.parse(t) : null; } catch (e) { return null; } }
let saveT = 0;
function changed() { clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(room)); } catch (e) { } }, 300); updateTris(); $('undoBtn').disabled = !undo.length; draw(); }
function remember(before) { undo.push(before); if (undo.length > 100) undo.shift(); redo.length = 0; }
function doUndo(from, to) { if (!from.length) return; to.push(JSON.stringify(room)); room = JSON.parse(from.pop()); sel = null; groundAll(); showSel(); changed(); }
const W = () => room.size[0], D = () => room.size[1];

/* ---------- pictures: ground tiles and top-down shots of the real models ---------- */
const tileImg = {}; let tilesLeft = 0;
for (const [k, u] of Object.entries(ART.tiles)) { const im = new Image(); tilesLeft++; im.onload = () => { if (--tilesLeft === 0) { groundAll(); draw(); } }; im.src = u; tileImg[k] = im; }
const SPR = {};
function sprites() {
  const shot = (mk, half, o = {}) => ({ top: game.snapshot(mk(), { px: 128, half }), icon: game.snapshot(mk(), { px: 96, half: o.ih || half, tilt: o.tilt || 30, lookY: o.ly || 0 }), half });
  SPR.oak = shot(() => ROOM.PROPS.oak.make(7, MODELS.makeMat({ grain: 9 })), 2.3, { ih: 2.3, ly: 1.9, tilt: 25 });
  SPR.pine = shot(() => ROOM.PROPS.pine.make(9, MODELS.makeMat({ grain: 9 })), 1.75, { ih: 2.2, ly: 2, tilt: 20 });
  SPR.thornbug = shot(() => { const m = MODELS.makeThornbug(); m.scale.setScalar(ROOM.FOES.thornbug.scale); return m; }, 1.5, { ih: 1.3, ly: .4, tilt: 35 });
  SPR.start = shot(() => MODELS.makePip(), 1.0, { ih: 1.25, ly: 1.05, tilt: 12 });
}

/* ---------- the map ---------- */
const cv = $('map'), ctx = cv.getContext('2d');
let dpr = 1, cw = 0, ch = 0;
const view = { x: 24, z: 24, s: 8, fitted: false };
const G = document.createElement('canvas'), gx = G.getContext('2d');   // the ground at 16 pixels a square
const toS = (x, z) => [(x - view.x) * view.s + cw / 2, (z - view.z) * view.s + ch / 2];
const toW = (sx, sy) => [(sx - cw / 2) / view.s + view.x, (sy - ch / 2) / view.s + view.z];
function insets() { const top = $('top').getBoundingClientRect().bottom + 6, bot = ch - $('bottom').getBoundingClientRect().top + 6; return { top, bot }; }
function fit() {
  const { top, bot } = insets(), aw = cw - 16, ah = ch - top - bot;
  view.s = Math.max(2, Math.min(aw / W(), ah / D())); view.x = W() / 2; view.z = D() / 2 - ((top + (ch - bot)) / 2 - ch / 2) / view.s; draw();
}
function groundCell(x, z) { const k = room.ground[z][x], im = tileImg[k] || tileImg.g; if (im.complete) gx.drawImage(im, (x % 4) * 16, (z % 4) * 16, 16, 16, x * 16, z * 16, 16, 16); }
function groundAll() { if (G.width !== W() * 16 || G.height !== D() * 16) { G.width = W() * 16; G.height = D() * 16; } for (let z = 0; z < D(); z++) for (let x = 0; x < W(); x++) groundCell(x, z); }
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
  ctx.strokeStyle = '#f5e7d3'; ctx.lineWidth = 2; ctx.strokeRect(ox - 1, oz - 1, W() * s + 2, D() * s + 2);
  // patrol boxes
  room.foes.forEach((f, i) => {
    const [px, pz, pw, pd] = f.patrol, [a, b] = toS(px, pz), on = sel && sel.t === 'foe' && sel.i === i;
    ctx.setLineDash(on ? [] : [6, 5]); ctx.lineWidth = on ? 3 : 2; ctx.strokeStyle = on ? '#e9741f' : 'rgba(233,116,31,.85)'; ctx.fillStyle = 'rgba(233,116,31,.10)';
    ctx.fillRect(a, b, pw * s, pd * s); ctx.strokeRect(a, b, pw * s, pd * s); ctx.setLineDash([]);
    if (on) { const [hx, hy] = toS(px + pw, pz + pd); ctx.beginPath(); ctx.arc(hx, hy, 13, 0, 7); ctx.fillStyle = '#e9741f'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); }
  });
  // things, back to front
  const things = [];
  room.props.forEach((p, i) => things.push({ z: p.z, t: 'prop', i, spr: SPR[p.k], x: p.x, sc: p.s, rot: -p.rot * Math.PI / 180 }));
  room.foes.forEach((f, i) => things.push({ z: f.z, t: 'foe', i, spr: SPR[f.k], x: f.x, sc: 1, rot: 0 }));
  things.push({ z: room.start.z, t: 'start', spr: SPR.start, x: room.start.x, sc: 1, rot: (room.start.face - 180) * Math.PI / 180 });
  things.sort((a, b) => a.z - b.z);
  ctx.imageSmoothingEnabled = s < 14;
  for (const o of things) {
    const [X, Y] = toS(o.x, o.z), on = sel && sel.t === o.t && sel.i === o.i;
    if (!o.spr) continue;
    const sz = Math.max(o.t === 'prop' ? 6 : 22, o.spr.half * 2 * s * o.sc);
    if (on) { ctx.beginPath(); ctx.arc(X, Y, sz * .45 + 4, 0, 7); ctx.fillStyle = 'rgba(255,244,228,.35)'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); }
    ctx.save(); ctx.translate(X, Y); ctx.rotate(o.rot); ctx.drawImage(o.spr.top, -sz / 2, -sz / 2, sz, sz); ctx.restore();
    if (o.t === 'start') {   // which way Pip faces
      const a = room.start.face * Math.PI / 180, r = sz * .62 + 6, ax = X + Math.sin(a) * r, ay = Y - Math.cos(a) * r;
      ctx.save(); ctx.translate(ax, ay); ctx.rotate(a); ctx.beginPath(); ctx.moveTo(0, -9); ctx.lineTo(8, 5); ctx.lineTo(-8, 5); ctx.closePath(); ctx.fillStyle = '#1f8a77'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.stroke(); ctx.restore();
    }
  }
  if (hover && tool === 'paint') { const h = (brush - 1) / 2, [a, b] = toS(Math.floor(hover[0]) - h, Math.floor(hover[1]) - h); ctx.lineWidth = 2; ctx.strokeStyle = '#fff4e4'; ctx.strokeRect(a, b, brush * s, brush * s); }
}

/* ---------- tools ---------- */
const snap = v => Math.round(v * 2) / 2, inRoom = (x, z) => [Math.min(W() - .5, Math.max(.5, x)), Math.min(D() - .5, Math.max(.5, z))];
function paintAt(x, z) {
  const h = (brush - 1) / 2, cx = Math.floor(x), cz = Math.floor(z); let any = false;
  for (let j = -h; j <= h; j++) for (let i = -h; i <= h; i++) if (ROOM.setCell(room, cx + i, cz + j, paint)) { groundCell(cx + i, cz + j); any = true; }
  return any;
}
function addProp(k, x, z) {
  [x, z] = inRoom(snap(x), snap(z));
  if (room.props.some(p => Math.hypot(p.x - x, p.z - z) < 1.2)) return false;
  room.props.push({ k, x, z, rot: Math.floor(Math.random() * 8) * 45, s: Math.round((.85 + Math.random() * .35) * 20) / 20, seed: 1 + Math.floor(Math.random() * 9999) });
  return true;
}
function addFoe(k, x, z) { [x, z] = inRoom(snap(x), snap(z)); room.foes.push({ k, x, z, patrol: ROOM.fitBox([x - 5, z - 5, 10, 10], W(), D()) }); sel = { t: 'foe', i: room.foes.length - 1 }; showSel(); }
function hitTest(sx, sy) {
  if (sel && sel.t === 'foe') { const f = room.foes[sel.i], [hx, hy] = toS(f.patrol[0] + f.patrol[2], f.patrol[1] + f.patrol[3]); if (Math.hypot(sx - hx, sy - hy) < 26) return { t: 'patrol', i: sel.i }; }
  let best = null, bd = 1e9;
  const test = (t, i, x, z, r) => { const [X, Y] = toS(x, z), d = Math.hypot(sx - X, sy - Y); if (d < Math.max(22, r * view.s) && d <= bd) { bd = d; best = { t, i }; } };
  room.props.forEach((p, i) => test('prop', i, p.x, p.z, .9 * p.s));
  room.foes.forEach((f, i) => test('foe', i, f.x, f.z, 1.2));
  test('start', undefined, room.start.x, room.start.z, .9);
  return best;
}
function objOf(h) { return h.t === 'prop' ? room.props[h.i] : h.t === 'foe' ? room.foes[h.i] : room.start; }
function showSel() {
  $('selbar').hidden = !sel || tool !== 'move';
  if (sel) { $('delBtn').hidden = sel.t === 'start'; $('turnBtn').hidden = sel.t === 'foe'; }
  draw();
}

/* a gesture is one finger (or the mouse) doing the current tool; two fingers always move and zoom the map */
let G1 = null;
function begin(sx, sy) {
  const [x, z] = toW(sx, sy), before = JSON.stringify(room);
  G1 = { before, last: [x, z], ls: [sx, sy], did: false };
  if (tool === 'paint') G1.did = paintAt(x, z);
  else if (tool === 'place') {
    if (placeK === 'start') { [room.start.x, room.start.z] = inRoom(snap(x), snap(z)); G1.did = true; G1.drag = { t: 'start', dx: 0, dz: 0 }; }
    else if (ROOM.FOES[placeK]) { addFoe(placeK, x, z); G1.did = true; G1.drag = { t: 'foe', i: room.foes.length - 1, dx: 0, dz: 0 }; }
    else { G1.did = addProp(placeK, x, z); G1.lastPlaced = [x, z]; }
  } else if (tool === 'move') {
    const h = hitTest(sx, sy);
    if (h) { sel = h.t === 'patrol' ? { t: 'foe', i: h.i } : h; const o = objOf(h); G1.drag = { ...h, dx: (o.x ?? 0) - x, dz: (o.z ?? 0) - z }; }
    else { sel = null; G1.pan = true; }
    showSel();
  }
  if (G1.did) changed(); else draw();
}
function move(sx, sy) {
  if (!G1) return;
  const [x, z] = toW(sx, sy);
  if (G1.pan) { view.x -= (sx - G1.ls[0]) / view.s; view.z -= (sy - G1.ls[1]) / view.s; G1.ls = [sx, sy]; draw(); return; }   // the map follows the finger
  if (tool === 'paint') {
    const [lx, lz] = G1.last, n = Math.ceil(Math.hypot(x - lx, z - lz) * 2); let any = false;
    for (let i = 1; i <= n; i++) any = paintAt(lx + (x - lx) * i / n, lz + (z - lz) * i / n) || any;
    if (any) { G1.did = true; changed(); }
  } else if (G1.drag) {
    const d = G1.drag;
    if (d.t === 'patrol') { const f = room.foes[d.i]; f.patrol = ROOM.fitBox([f.patrol[0], f.patrol[1], snap(x) - f.patrol[0], snap(z) - f.patrol[1]], W(), D()); }
    else { const o = objOf(d), [nx, nz] = inRoom(snap(x + d.dx), snap(z + d.dz));
      if (d.t === 'foe') { o.patrol = ROOM.fitBox([o.patrol[0] + nx - o.x, o.patrol[1] + nz - o.z, o.patrol[2], o.patrol[3]], W(), D()); }
      o.x = nx; o.z = nz; }
    G1.did = true; changed();
  } else if (tool === 'place' && SPACING[placeK]) {
    const [px, pz] = G1.lastPlaced; if (Math.hypot(x - px, z - pz) >= SPACING[placeK]) {
      const a = Math.random() * 6.28, j = SPACING[placeK] * .35;
      if (addProp(placeK, x + Math.cos(a) * j, z + Math.sin(a) * j)) { G1.did = true; changed(); }
      G1.lastPlaced = [x, z];
    }
  }
  G1.last = [x, z];
}
function end() {
  if (!G1) return;
  if (G1.did) { remember(G1.before); changed(); }
  if (tool === 'place' && ROOM.FOES[placeK] && G1.did) toast('Move tool: drag the orange dot to set its patrol');
  G1 = null;
}
function cancel() { if (G1 && G1.did) { room = JSON.parse(G1.before); groundAll(); changed(); } G1 = null; }

/* ---------- pointers ---------- */
const P = new Map(); let pinch = null, mousePan = null;
cv.addEventListener('pointerdown', e => {
  cv.setPointerCapture(e.pointerId); P.set(e.pointerId, [e.offsetX, e.offsetY]);
  if (e.pointerType === 'mouse' && e.button !== 0) { mousePan = [e.offsetX, e.offsetY]; return; }
  if (P.size === 1 && !pinch) begin(e.offsetX, e.offsetY);
  else if (P.size === 2) { cancel(); const [a, b] = [...P.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], s: view.s, w: toW((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) }; }
});
cv.addEventListener('pointermove', e => {
  if (e.pointerType === 'mouse') { hover = toW(e.offsetX, e.offsetY); if (tool === 'paint' && !P.size) draw(); }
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
function tray() {
  const el = $('tray');
  if (tool === 'paint') {
    el.innerHTML = PAINTS.map(k => `<button class="pick" data-paint="${k}" aria-pressed="${k === paint}"><span class="sw" style="background-image:url(${ART.tiles[k]})"></span>${ROOM.GROUND[k].name}</button>`).join('') +
      `<button class="pick size" id="brushBtn" aria-label="Brush size"><b>${brush}×${brush}</b>Brush</button>`;
  } else if (tool === 'place') {
    el.innerHTML = PLACE.map(k => `<button class="pick" data-place="${k}" aria-pressed="${k === placeK}"><canvas width="96" height="96"></canvas>${k === 'start' ? 'Pip start' : (ROOM.PROPS[k] || ROOM.FOES[k]).name}</button>`).join('');
    el.querySelectorAll('[data-place] canvas').forEach(c => { const s = SPR[c.parentNode.dataset.place]; if (s) c.getContext('2d').drawImage(s.icon, 0, 0); });
  }
  el.hidden = tool === 'move';
  requestAnimationFrame(draw);
}
$('dock').addEventListener('click', e => { const b = e.target.closest('[data-tool]'); if (b) setTool(b.dataset.tool); });
$('tray').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.paint) { paint = b.dataset.paint; tray(); }
  else if (b.dataset.place) { placeK = b.dataset.place; tray(); toast(placeK === 'start' ? 'Tap where Pip should begin' : ROOM.FOES[placeK] ? 'Tap to place a Thornbug' : 'Tap to plant, drag to scatter'); }
  else if (b.id === 'brushBtn') { brush = brush === 1 ? 3 : brush === 3 ? 5 : 1; tray(); }
});
$('undoBtn').onclick = () => doUndo(undo, redo);
$('turnBtn').onclick = () => { if (!sel) return; remember(JSON.stringify(room)); if (sel.t === 'start') room.start.face = (room.start.face + 45) % 360; else { const p = objOf(sel); p.rot = (p.rot + 45) % 360; } changed(); };
$('delBtn').onclick = () => { if (!sel || sel.t === 'start') return; remember(JSON.stringify(room)); (sel.t === 'prop' ? room.props : room.foes).splice(sel.i, 1); sel = null; showSel(); changed(); };
$('menuBtn').onclick = () => { $('menu').hidden = false; };
$('menu').onclick = e => {
  const b = e.target.closest('[data-act]'); $('menu').hidden = true; if (!b) return;
  const a = b.dataset.act;
  if (a === 'new') ask('Start a new room?', 'This one is cleared. Undo brings it back.', () => { remember(JSON.stringify(room)); room = ROOM.blank(); sel = null; groundAll(); fit(); changed(); toast('New empty meadow'); });
  if (a === 'copy') navigator.clipboard.writeText(ROOM.toText(room)).then(() => toast('Room file copied. Paste it anywhere to keep it.'), () => toast('Copying is blocked here. Use Save room file.'));
  if (a === 'save') { const blob = new Blob([ROOM.toText(room)], { type: 'application/json' }), u = URL.createObjectURL(blob), l = document.createElement('a'); l.href = u; l.download = room.id + '.room.json'; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 2000); toast('Saved ' + room.id + '.room.json'); }
  if (a === 'open') $('fileIn').click();
  if (a === 'grid') { grid = !grid; b.textContent = 'Grid lines: ' + (grid ? 'on' : 'off'); draw(); }
  if (a === 'fit') fit();
  if (a === 'redo') doUndo(redo, undo);
  if (a === 'help') $('help').hidden = false;
};
function ask(q, p, yes) { $('askQ').textContent = q; $('askP').textContent = p; $('ask').hidden = false; $('askYes').onclick = () => { $('ask').hidden = true; yes(); }; $('askNo').onclick = () => { $('ask').hidden = true; }; }
$('helpOk').onclick = () => { $('help').hidden = true; try { localStorage.setItem('pip.builder.helped', '1'); } catch (e) { } };
$('fileIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try { const r = ROOM.parse(await f.text()); remember(JSON.stringify(room)); room = r; sel = null; groundAll(); fit(); changed(); toast('Opened ' + f.name); }
  catch (err) { toast(err instanceof SyntaxError ? 'That file is not a room file' : err.message); }
};
let toastT = 0;
function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600); }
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
sprites(); groundAll(); tray(); updateTris();
new ResizeObserver(resize).observe(cv); resize();
let seenHelp = false; try { seenHelp = !!localStorage.getItem('pip.builder.helped'); } catch (e) { }
if (!seenHelp) toast('Two fingers move and zoom the map');
window.__builder = { get room() { return room; }, set room(r) { room = ROOM.normalize(r); groundAll(); changed(); }, game, view, toS, toW, fit, ROOM, MODELS, estimate: () => ROOM.estimate(room), setTool, pick: (k) => { if (PAINTS.includes(k)) paint = k; else placeK = k; tray(); }, brush: n => { brush = n; tray(); } };
}
