/* ======================= shared/inkmap.js =======================
   Pip's map: the room drawn as a cartographer would draw it. Watercolour washes for the ground,
   ink lines where one ground meets another, little hand-drawn marks for grass, stones and waves,
   walls inked solid, trees as tiny side-on drawings, a compass rose, a title banner and a scale bar,
   all on a torn parchment sheet lying on Pip's wooden map table. Everything is drawn fresh each
   frame as vector lines, so it stays crisp at any zoom. */
const INK = (() => {
  const INKC = 'rgba(64,38,22,.85)', INKL = 'rgba(64,38,22,.45)';
  const WASH = { g: 'rgba(120,168,74,.55)', d: 'rgba(206,154,92,.6)', c: 'rgba(150,142,128,.62)', b: 'rgba(104,150,96,.58)', p: 'rgba(176,112,58,.62)', l: 'rgba(214,122,48,.58)', m: 'rgba(112,72,64,.6)', w: 'rgba(72,146,200,.68)' };
  const MARK = { g: 'rgba(52,92,34,.7)', d: 'rgba(120,80,40,.7)', c: 'rgba(80,74,66,.75)', b: 'rgba(40,90,60,.7)', p: 'rgba(96,56,26,.75)', l: 'rgba(150,60,20,.75)', m: 'rgba(200,120,150,.8)', w: 'rgba(240,250,255,.85)' };
  const M = { l: 3, r: 3, t: 6, b: 4 };          // parchment margin around the room, in squares
  const FONT = '"IM Fell English SC", "IM Fell English", Georgia, serif';
  const h2 = (x, z, k = 0) => { let n = (x * 73856093) ^ (z * 19349663) ^ (k * 83492791); n = (n ^ (n >>> 13)) * 1274126177; return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };

  /* ---------- paper and wood, made once ---------- */
  function noiseCanvas(w, h, paint) { const c = document.createElement('canvas'); c.width = w; c.height = h; paint(c.getContext('2d'), w, h); return c; }
  const parch = noiseCanvas(768, 768, (x, w, h) => {
    x.fillStyle = '#efdfb8'; x.fillRect(0, 0, w, h);
    let r = 7; const R = () => (r = (r * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 90; i++) { const px = R() * w, py = R() * h, rad = 20 + R() * 120, g = x.createRadialGradient(px, py, 0, px, py, rad);
      g.addColorStop(0, `rgba(${170 + R() * 40 | 0},${130 + R() * 30 | 0},${70 + R() * 30 | 0},${.05 + R() * .08})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(px - rad, py - rad, rad * 2, rad * 2); }
    x.strokeStyle = 'rgba(150,110,60,.07)'; for (let i = 0; i < 500; i++) { const px = R() * w, py = R() * h; x.beginPath(); x.moveTo(px, py); x.lineTo(px + (R() - .5) * 30, py + (R() - .5) * 6); x.stroke(); }
    const v = x.createRadialGradient(w / 2, h / 2, w * .3, w / 2, h / 2, w * .75); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(120,70,20,.28)'); x.fillStyle = v; x.fillRect(0, 0, w, h);
  });
  const wood = noiseCanvas(256, 512, (x, w, h) => {
    x.fillStyle = '#3b2617'; x.fillRect(0, 0, w, h);
    let r = 11; const R = () => (r = (r * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 70; i++) { const px = R() * w, a = .04 + R() * .1; x.strokeStyle = R() < .5 ? `rgba(0,0,0,${a})` : `rgba(120,80,45,${a})`; x.lineWidth = 1 + R() * 3; x.beginPath();
      for (let y = 0; y <= h; y += 16) x.lineTo(px + Math.sin(y / 60 + i) * 6, y); x.stroke(); }
    for (let i = 0; i < 4; i++) { const px = R() * w, py = R() * h; x.strokeStyle = 'rgba(0,0,0,.15)'; x.lineWidth = 2; x.beginPath(); x.ellipse(px, py, 6 + R() * 8, 14 + R() * 20, 0, 0, 7); x.stroke(); }
  });
  let woodPat = null;
  function desk(ctx, cw, ch) { woodPat ||= ctx.createPattern(wood, 'repeat'); ctx.fillStyle = woodPat; ctx.fillRect(0, 0, cw, ch); }

  /* ---------- the torn sheet ---------- */
  let edgeKey = '', edge = [];
  function deckle(W, D) {
    const key = W + 'x' + D; if (key === edgeKey) return edge;
    const x0 = -M.l, z0 = -M.t, x1 = W + M.r, z1 = D + M.b, pts = [], step = 1.3; let k = 0;
    const j = () => (h2(k++, 7, 3) - .5) * .5;
    for (let x = x0; x < x1; x += step) pts.push([x, z0 + Math.abs(j())]);
    for (let z = z0; z < z1; z += step) pts.push([x1 - Math.abs(j()), z]);
    for (let x = x1; x > x0; x -= step) pts.push([x, z1 - Math.abs(j())]);
    for (let z = z1; z > z0; z -= step) pts.push([x0 + Math.abs(j()), z]);
    edgeKey = key; edge = pts; return pts;
  }
  const sheetRect = (W, D) => [-M.l, -M.t, W + M.l + M.r, D + M.t + M.b];
  function sheet(ctx, W, D, toS) {
    const pts = deckle(W, D), p = new Path2D(); pts.forEach(([x, z], i) => { const [X, Y] = toS(x, z); i ? p.lineTo(X, Y) : p.moveTo(X, Y); }); p.closePath();
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowBlur = 18; ctx.shadowOffsetY = 6; ctx.fillStyle = '#e8d6aa'; ctx.fill(p); ctx.restore();
    ctx.save(); ctx.clip(p); const [a, b] = toS(-M.l, -M.t), [c, d] = toS(W + M.r, D + M.b); ctx.imageSmoothingEnabled = true; ctx.drawImage(parch, a, b, c - a, d - b); ctx.restore();
    ctx.strokeStyle = 'rgba(140,100,50,.35)'; ctx.lineWidth = 1; ctx.stroke(p);
  }

  /* ---------- ground: washes, ink borders between grounds, and marks ---------- */
  function ground(ctx, room, toS, s, [x0, z0, x1, z1]) {
    const G = room.ground, paths = {};
    for (let z = z0; z < z1; z++) { const row = G[z]; for (let x = x0; x < x1; x++) { const k = row[x]; (paths[k] ||= new Path2D()).rect(...toS(x, z), s + .6, s + .6); } }
    for (const [k, p] of Object.entries(paths)) { ctx.fillStyle = WASH[k] || WASH.g; ctx.fill(p); }
    // marks: only once squares are big enough to see them
    if (s >= 8) {
      const mk = {}, lw = Math.max(1, s * .07);
      for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) {
        const k = G[z][x], r = h2(x, z), r2 = h2(x, z, 1), [X, Y] = toS(x + .2 + r2 * .6, z + .25 + r * .5), p = (mk[k] ||= new Path2D()), u = s * .14;
        if (k === 'g' && r < .32) { p.moveTo(X - u, Y + u); p.lineTo(X - u * .3, Y - u); p.moveTo(X + u * .1, Y + u); p.lineTo(X + u * .5, Y - u * 1.2); p.moveTo(X + u * .6, Y + u); p.lineTo(X + u * 1.3, Y - u * .4); }
        else if (k === 'd' && r < .45) { p.moveTo(X + u * .5, Y); p.arc(X, Y, u * .45, 0, 7); }
        else if (k === 'c') { p.moveTo(X + u * 1.4, Y); p.ellipse(X, Y, u * 1.4, u, r * 3, 0, 7); }
        else if (k === 'w' && r < .5) { p.moveTo(X - u * 1.6, Y); p.quadraticCurveTo(X - u * .8, Y - u * .9, X, Y); p.quadraticCurveTo(X + u * .8, Y + u * .9, X + u * 1.6, Y); }
        else if (k === 'p') { const [A, B] = toS(x, z); for (let i = 1; i < 3; i++) { p.moveTo(A, B + s * i / 3); p.lineTo(A + s, B + s * i / 3); } }
        else if (k === 'l' && r < .5) { p.moveTo(X - u, Y - u * .5); p.lineTo(X, Y + u); p.lineTo(X + u, Y - u * .5); }
        else if (k === 'm' && r < .3) { p.moveTo(X + u * .6, Y); p.arc(X, Y, u * .6, Math.PI, 0); }
        else if (k === 'b' && r < .5) { p.moveTo(X + u * .4, Y); p.arc(X, Y, u * .4, 0, 7); }
      }
      ctx.lineWidth = lw; ctx.lineCap = 'round';
      for (const [k, p] of Object.entries(mk)) { ctx.strokeStyle = MARK[k]; ctx.stroke(p); }
    }
    // borders between grounds: a wobbly ink line, with a second one along water for a shoreline
    const e = new Path2D(), sh = new Path2D();
    for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) {
      const k = G[z][x];
      const R = x + 1 < room.size[0] ? G[z][x + 1] : k, Dn = z + 1 < room.size[1] ? G[z + 1][x] : k;
      if (R !== k) { const [a, b] = toS(x + 1, z), w = (h2(x, z, 4) - .5) * s * .12; e.moveTo(a, b); e.quadraticCurveTo(a + w, b + s / 2, a, b + s); if (R === 'w' || k === 'w') { const o = (R === 'w' ? 1 : -1) * s * .18; sh.moveTo(a + o, b + s * .15); sh.lineTo(a + o, b + s * .85); } }
      if (Dn !== k) { const [a, b] = toS(x, z + 1), w = (h2(x, z, 5) - .5) * s * .12; e.moveTo(a, b); e.quadraticCurveTo(a + s / 2, b + w, a + s, b); if (Dn === 'w' || k === 'w') { const o = (Dn === 'w' ? 1 : -1) * s * .18; sh.moveTo(a + s * .15, b + o); sh.lineTo(a + s * .85, b + o); } }
    }
    ctx.lineWidth = Math.max(1, s * .08); ctx.strokeStyle = INKC; ctx.stroke(e);
    ctx.lineWidth = Math.max(.8, s * .05); ctx.strokeStyle = 'rgba(40,90,140,.6)'; ctx.stroke(sh);
  }
  function pencilGrid(ctx, W, D, toS, s) {
    const [ox, oz] = toS(0, 0), p = new Path2D();
    for (let x = 1; x < W; x++) { const X = Math.round(ox + x * s) + .5; p.moveTo(X, oz); p.lineTo(X, oz + D * s); }
    for (let z = 1; z < D; z++) { const Y = Math.round(oz + z * s) + .5; p.moveTo(ox, Y); p.lineTo(ox + W * s, Y); }
    ctx.strokeStyle = 'rgba(70,45,25,.13)'; ctx.lineWidth = 1; ctx.stroke(p);
  }

  /* ---------- walls: solid ink, low walls lighter, cracked walls with a crack drawn through ---------- */
  function walls(ctx, room, toS, s, [x0, z0, x1, z1]) {
    const Wl = room.walls, full = new Path2D(), low = new Path2D(), crk = new Path2D(), out = new Path2D(), lowLine = new Path2D();
    const at = (x, z) => (Wl[z] && Wl[z][x]) || '.';
    for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) {
      const c = Wl[z][x]; if (c === '.') continue;
      const [X, Y] = toS(x, z);
      (c === '-' ? low : full).rect(X - .3, Y - .3, s + .6, s + .6);
      if (c === 'x') { crk.moveTo(X + s * .5, Y); crk.lineTo(X + s * .35, Y + s * .3); crk.lineTo(X + s * .6, Y + s * .55); crk.lineTo(X + s * .4, Y + s); }
      if (c === '-') { lowLine.moveTo(X, Y + s / 2); lowLine.lineTo(X + s, Y + s / 2); }
      for (const [i, j, a, b, c2, d] of [[0, -1, 0, 0, 1, 0], [0, 1, 0, 1, 1, 1], [-1, 0, 0, 0, 0, 1], [1, 0, 1, 0, 1, 1]]) if (at(x + i, z + j) === '.') { out.moveTo(X + a * s, Y + b * s); out.lineTo(X + c2 * s, Y + d * s); }
    }
    ctx.fillStyle = '#4a2f1f'; ctx.fill(full); ctx.fillStyle = 'rgba(122,86,56,.9)'; ctx.fill(low);
    ctx.lineWidth = Math.max(1.5, s * .14); ctx.strokeStyle = '#2a1a10'; ctx.stroke(out);
    ctx.lineWidth = Math.max(1, s * .08); ctx.setLineDash([s * .25, s * .2]); ctx.strokeStyle = 'rgba(240,225,190,.7)'; ctx.stroke(lowLine); ctx.setLineDash([]);
    ctx.lineWidth = Math.max(1.2, s * .12); ctx.strokeStyle = '#e8c890'; ctx.stroke(crk);
  }
  function border(ctx, W, D, toS, s) {
    const [a, b] = toS(0, 0); ctx.strokeStyle = INKC; ctx.lineWidth = Math.max(1.5, s * .12); ctx.strokeRect(a, b, W * s, D * s);
    const o = Math.max(3, s * .35); ctx.lineWidth = 1; ctx.strokeStyle = INKL; ctx.strokeRect(a - o, b - o, W * s + o * 2, D * s + o * 2);
  }

  /* ---------- height: lighter washes for higher ground, contour lines between levels, hachures down cliffs ---------- */
  function heights(ctx, room, toS, s, [x0, z0, x1, z1], inky) {
    const L = (x, z) => ROOM.levelAt(room, x, z), lift = new Path2D(), lines = new Path2D(), hach = new Path2D(); let any = false;
    const tint = [];
    for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) {
      const v = L(x, z); if (v) { any = true; (tint[v] ||= new Path2D()).rect(...toS(x, z), s + .6, s + .6); }
      for (const [i, j] of [[1, 0], [0, 1]]) {
        if (x + i >= room.size[0] || z + j >= room.size[1]) continue; const n = L(x + i, z + j); if (n === v) continue; any = true;
        const [a, b] = toS(x + i, z + j), [c, d] = i ? [a, b + s] : [a + s, b];
        lines.moveTo(a, b); lines.lineTo(c, d);
        if (Math.abs(n - v) >= 2) { // a cliff: little strokes running downhill from the edge
          const down = n < v ? 1 : -1, ticks = Math.max(2, Math.round(s / 5)), len = Math.min(s * .45, 3 + Math.abs(n - v) * s * .06);
          for (let k = 0; k < ticks; k++) { const t = (k + .5) / ticks, px = a + (c - a) * t, py = b + (d - b) * t; hach.moveTo(px, py); hach.lineTo(px + (i ? down * len : 0), py + (j ? down * len : 0)); }
        }
      }
    }
    if (!any) return;
    tint.forEach((p, v) => { if (!p) return; ctx.fillStyle = inky ? `rgba(255,250,232,${Math.min(.55, v * .06)})` : `rgba(255,255,255,${Math.min(.5, v * .06)})`; ctx.fill(p); });
    ctx.lineWidth = Math.max(1, s * .06); ctx.strokeStyle = inky ? 'rgba(110,70,40,.75)' : 'rgba(30,20,10,.55)'; ctx.stroke(lines);
    ctx.lineWidth = Math.max(1, s * .07); ctx.strokeStyle = inky ? 'rgba(80,50,28,.8)' : 'rgba(30,20,10,.6)'; ctx.stroke(hach);
  }
  function fence(ctx, X, Y, s, rot) {
    const a = -rot * Math.PI / 180, dx = Math.cos(a) * s, dy = Math.sin(a) * s;
    ctx.lineCap = 'round'; ctx.strokeStyle = INKC; ctx.lineWidth = Math.max(1.5, s * .12); ctx.beginPath(); ctx.moveTo(X - dx, Y - dy); ctx.lineTo(X + dx, Y + dy); ctx.stroke();
    ctx.fillStyle = '#6b4426'; for (const t of [-1, 0, 1]) { ctx.beginPath(); ctx.arc(X + dx * t, Y + dy * t, Math.max(1.5, s * .16), 0, 7); ctx.fill(); }
  }
  /* ---------- trees, drawn small and side-on the way old maps do ---------- */
  function tree(ctx, k, X, Y, size, seed) {
    const r = size, ink = INKC; ctx.lineWidth = Math.max(1, r * .12); ctx.strokeStyle = ink;
    if (k === 'pine') {
      ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X, Y - r * .5); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(X, Y - r * 2.1); ctx.lineTo(X + r * .7, Y - r * .45); ctx.lineTo(X - r * .7, Y - r * .45); ctx.closePath();
      ctx.fillStyle = 'rgba(56,118,62,.92)'; ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(X - r * .35, Y - r * 1.05); ctx.lineTo(X + r * .25, Y - r * 1.25); ctx.moveTo(X - r * .5, Y - r * .7); ctx.lineTo(X + r * .4, Y - r * .9); ctx.lineWidth = Math.max(.8, r * .07); ctx.stroke();
    } else if (k === 'oak') {
      ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X, Y - r * .7); ctx.stroke();
      ctx.beginPath(); const cy = Y - r * 1.25, n = 9;
      for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, rr = r * (.78 + h2(seed, i) * .22), px = X + Math.cos(a) * rr, py = cy + Math.sin(a) * rr * .85; i ? ctx.quadraticCurveTo(X + Math.cos(a - .35) * rr * 1.2, cy + Math.sin(a - .35) * rr * 1.02, px, py) : ctx.moveTo(px, py); }
      ctx.fillStyle = 'rgba(102,150,62,.92)'; ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.arc(X - r * .25, cy - r * .2, r * .3, Math.PI * 1.1, Math.PI * 1.7); ctx.lineWidth = Math.max(.8, r * .07); ctx.stroke();
    }
  }

  /* ---------- the compass rose, the title banner and the scale bar ---------- */
  function rose(ctx, X, Y, R) {
    ctx.save(); ctx.translate(X, Y);
    ctx.lineWidth = Math.max(1, R * .04); ctx.strokeStyle = INKC;
    ctx.beginPath(); ctx.arc(0, 0, R * .78, 0, 7); ctx.stroke(); ctx.beginPath(); ctx.arc(0, 0, R * .7, 0, 7); ctx.stroke();
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4, big = i % 2 === 0, L = big ? R : R * .62, w = big ? R * .17 : R * .11;
      for (const side of [-1, 1]) { ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.sin(a) * L, -Math.cos(a) * L); ctx.lineTo(Math.sin(a + side * Math.PI / 2) * w, -Math.cos(a + side * Math.PI / 2) * w); ctx.closePath();
        ctx.fillStyle = (side < 0) === (i === 0) ? (i === 0 ? '#b8452a' : '#4a2f1f') : (i === 0 ? '#e8a080' : '#f3e6c4'); ctx.fill(); ctx.stroke(); }
    }
    ctx.fillStyle = '#4a2f1f'; ctx.font = `${Math.round(R * .42)}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.fillText('N', 0, -R * 1.08);
    ctx.restore();
  }
  function banner(ctx, text, X, Y, maxW, s) {
    let fs = Math.max(10, s * 1.7); ctx.font = `${fs}px ${FONT}`; let tw = ctx.measureText(text).width;
    if (tw > maxW * .8) { fs *= maxW * .8 / tw; ctx.font = `${fs}px ${FONT}`; tw = ctx.measureText(text).width; }
    const w = tw + fs * 1.6, h = fs * 1.45, x = X - w / 2, y = Y - h / 2, f = fs * .55;
    ctx.save(); ctx.lineWidth = Math.max(1, fs * .06); ctx.strokeStyle = INKC;
    // ribbon tails, then the scroll
    for (const sd of [-1, 1]) { const ex = sd < 0 ? x : x + w; ctx.beginPath(); ctx.moveTo(ex, y + h * .25); ctx.lineTo(ex + sd * f * 1.8, y + h * .25); ctx.lineTo(ex + sd * f * 1.1, y + h * .75); ctx.lineTo(ex + sd * f * 1.8, y + h * 1.2); ctx.lineTo(ex, y + h * 1.2); ctx.closePath(); ctx.fillStyle = '#e2cb98'; ctx.fill(); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(X, y - f * .6, x + w, y); ctx.lineTo(x + w, y + h); ctx.quadraticCurveTo(X, y + h - f * .6, x, y + h); ctx.closePath(); ctx.fillStyle = '#f4e6c2'; ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#3e2414'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, X, Y + fs * .02 - f * .15);
    ctx.restore();
  }
  function scaleBar(ctx, X, Y, s) {
    const n = 10, seg = s * 2; ctx.save(); ctx.lineWidth = 1; ctx.strokeStyle = INKC;
    for (let i = 0; i < n / 2; i++) { ctx.fillStyle = i % 2 ? '#f3e6c4' : '#4a2f1f'; ctx.fillRect(X + i * seg, Y, seg, Math.max(3, s * .35)); ctx.strokeRect(X + i * seg, Y, seg, Math.max(3, s * .35)); }
    ctx.fillStyle = '#4a2f1f'; ctx.font = `${Math.max(9, s * .9)}px ${FONT}`; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText('10 paces', X, Y + Math.max(5, s * .55));
    ctx.restore();
  }
  function decor(ctx, room, toS, s) {
    const W = room.size[0], D = room.size[1];
    const [rx, ry] = toS(W - 1.2, -M.t / 2 - .2); rose(ctx, rx, ry, s * 2.3);
    const [tx, ty] = toS(W * .42, -M.t / 2); banner(ctx, room.name, tx, ty, W * .72 * s, s);
    const [bx, by] = toS(0, D + 1.3); scaleBar(ctx, bx, by, s);
  }
  /* ---------- the world map: every room as a little inked card on one big sheet ---------- */
  function thumb(room, px) {
    const c = document.createElement('canvas'), W = room.size[0], D = room.size[1], s = px / Math.max(W, D); c.width = Math.ceil(W * s); c.height = Math.ceil(D * s);
    const x = c.getContext('2d'), toS = (a, b) => [a * s, b * s]; x.fillStyle = '#efdfb8'; x.fillRect(0, 0, c.width, c.height);
    ground(x, room, toS, s, [0, 0, W, D]); heights(x, room, toS, s, [0, 0, W, D], true); walls(x, room, toS, s, [0, 0, W, D]);
    for (const p of room.props) { x.beginPath(); x.arc(p.x * s, p.z * s, Math.max(1.2, s * .9 * p.s), 0, 7); x.fillStyle = p.k === 'pine' ? 'rgba(46,100,52,.9)' : 'rgba(86,136,52,.9)'; x.fill(); }
    x.fillStyle = '#d89a1a'; for (const it of room.items) if (!it.hidden) { x.beginPath(); x.arc(it.x * s, it.z * s, Math.max(1, s * .6), 0, 7); x.fill(); }
    x.fillStyle = '#8a4d26'; for (const ch of room.chests) if (!ch.hidden) x.fillRect(ch.x * s - s, ch.z * s - s * .7, s * 2, s * 1.4);
    return c;
  }
  function paper(ctx, a, b, c, d, seed = 1) {
    const p = new Path2D(), n = 26; let k = 0; const j = () => (h2(k++, seed, 9) - .5) * Math.min(c - a, d - b) * .012;
    for (let i = 0; i <= n; i++) { const t = i / n; i ? p.lineTo(a + (c - a) * t, b + Math.abs(j())) : p.moveTo(a, b); }
    for (let i = 1; i <= n; i++) p.lineTo(c - Math.abs(j()), b + (d - b) * i / n);
    for (let i = 1; i <= n; i++) p.lineTo(c - (c - a) * i / n, d - Math.abs(j()));
    for (let i = 1; i < n; i++) p.lineTo(a + Math.abs(j()), d - (d - b) * i / n); p.closePath();
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowBlur = 18; ctx.shadowOffsetY = 6; ctx.fillStyle = '#e8d6aa'; ctx.fill(p); ctx.restore();
    ctx.save(); ctx.clip(p); ctx.imageSmoothingEnabled = true; ctx.drawImage(parch, a, b, c - a, d - b); ctx.restore();
  }
  function cloud(ctx, X, Y, R, seed) {
    ctx.beginPath(); for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2, r = R * (.32 + h2(seed, i) * .12); ctx.moveTo(X + Math.cos(a) * R * .45 + r, Y + Math.sin(a) * R * .3); ctx.arc(X + Math.cos(a) * R * .45, Y + Math.sin(a) * R * .3, r, 0, 7); }
    ctx.fillStyle = 'rgba(244,236,214,.95)'; ctx.fill(); ctx.lineWidth = Math.max(1, R * .04); ctx.strokeStyle = INKL; ctx.stroke();
  }
  /* o: { toS(c, r) -> screen corner of a map square, C: its size in pixels, thumbs(entry), sel, cur, fog: Set of visited room ids or null, plus: show + squares, pip: icon for Pip } */
  function world(ctx, w, o) {
    const C = o.C, [c0, r0, c1, r1] = WORLD.bounds(w), m = o.plus ? 1 : 0;
    const [a, b] = o.toS(c0 - m - .35, r0 - m - .9), [c, d] = o.toS(c1 + 1 + m + .35, r1 + 1 + m + .45);
    paper(ctx, a, b, c, d, 3);
    const [tx, ty] = o.toS((c0 + c1 + 1) / 2, r0 - m - .45); banner(ctx, w.name, tx, ty, (c - a) * .7, C * .1);
    const [rx, ry] = o.toS(c1 + 1 + m, r0 - m - .45); rose(ctx, rx - C * .1, ry, C * .2);
    const seen = e => !o.fog || o.fog.has(e.id), known = e => seen(e) || ['n', 's', 'e', 'w'].some(sd => { const n = WORLD.neighbour(w, e, sd); return n && o.fog.has(n.id) && WORLD.exitOn(n.room, sd === 'n' ? 's' : sd === 's' ? 'n' : sd === 'e' ? 'w' : 'e'); });
    // + squares for new rooms
    if (o.plus && w.rooms.length < WORLD.MAX) {
      const empty = new Set(); for (const e of w.rooms) for (const sd of ['n', 's', 'e', 'w']) { const k = [e.at[0] + WORLD.STEP[sd][0], e.at[1] + WORLD.STEP[sd][1]]; if (!WORLD.atCell(w, ...k)) empty.add(k + ''); }
      for (const k of empty) { const [cc, rr] = k.split(',').map(Number), [X, Y] = o.toS(cc + .14, rr + .14); ctx.setLineDash([C * .05, C * .04]); ctx.lineWidth = Math.max(1, C * .012); ctx.strokeStyle = INKL; ctx.strokeRect(X, Y, C * .72, C * .72); ctx.setLineDash([]);
        ctx.fillStyle = INKL; ctx.font = `${C * .3}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('+', X + C * .36, Y + C * .36); }
    }
    // paths between rooms: footprints when both sides open, a dashed stub when only one is
    for (const j of WORLD.joins(w)) {
      const A = WORLD.byId(w, j.a), B = WORLD.byId(w, j.b); if (o.fog && !(seen(A) || seen(B))) continue; if (j.state === 'none' && !o.plus) continue;
      const ex = j.side === 'e', [X, Y] = o.toS(A.at[0] + (ex ? .86 : .5), A.at[1] + (ex ? .5 : .86)), dx = ex ? C * .28 : 0, dy = ex ? 0 : C * .28;
      ctx.lineCap = 'round';
      if (j.state === 'both') { for (let i = 0; i < 4; i++) { const t = (i + .5) / 4, px = X + dx * t, py = Y + dy * t; ctx.beginPath(); ctx.ellipse(px + (ex ? 0 : (i % 2 ? 3 : -3)), py + (ex ? (i % 2 ? 3 : -3) : 0), C * .025, C * .015, ex ? 0 : Math.PI / 2, 0, 7); ctx.fillStyle = '#4a2f1f'; ctx.fill(); } }
      else if (j.state === 'one') { ctx.setLineDash([C * .03, C * .03]); ctx.lineWidth = Math.max(1.5, C * .015); ctx.strokeStyle = '#a8402a'; ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X + dx, Y + dy); ctx.stroke(); ctx.setLineDash([]); ctx.fillStyle = '#a8402a'; ctx.font = `${C * .12}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('?', X + dx / 2 + (ex ? 0 : C * .08), Y + dy / 2 + (ex ? -C * .08 : 0)); }
      else { ctx.fillStyle = 'rgba(64,38,22,.22)'; ctx.beginPath(); ctx.arc(X + dx / 2, Y + dy / 2, C * .05, 0, 7); ctx.fill(); }
    }
    // the rooms
    for (const e of w.rooms) {
      const [X, Y] = o.toS(e.at[0] + .14, e.at[1] + .14), S = C * .72;
      if (!seen(e)) { if (known(e)) { cloud(ctx, X + S / 2, Y + S / 2, S * .55, e.at[0] * 7 + e.at[1]); ctx.fillStyle = INKC; ctx.font = `${C * .2}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('?', X + S / 2, Y + S / 2); } continue; }
      const t = o.thumbs(e), k = S / Math.max(t.width, t.height), tw = t.width * k, th = t.height * k, ox = X + (S - tw) / 2, oy = Y + (S - th) / 2;
      ctx.save(); ctx.shadowColor = 'rgba(60,30,10,.35)'; ctx.shadowBlur = C * .04; ctx.shadowOffsetY = C * .015; ctx.fillStyle = '#efdfb8'; ctx.fillRect(ox, oy, tw, th); ctx.restore();
      ctx.imageSmoothingEnabled = true; ctx.drawImage(t, ox, oy, tw, th);
      ctx.lineWidth = Math.max(1, C * .012); ctx.strokeStyle = INKC; ctx.strokeRect(ox, oy, tw, th);
      // little gaps where the paths leave
      for (const x of e.room.exits) { const along = x.side === 'n' || x.side === 's', len = along ? e.room.size[0] : e.room.size[1], f0 = x.at / len, f1 = (x.at + x.w) / len;
        ctx.lineWidth = Math.max(2, C * .025); ctx.strokeStyle = '#e9741f'; ctx.beginPath();
        if (along) { const yy = x.side === 'n' ? oy : oy + th; ctx.moveTo(ox + tw * f0, yy); ctx.lineTo(ox + tw * f1, yy); } else { const xx = x.side === 'w' ? ox : ox + tw; ctx.moveTo(xx, oy + th * f0); ctx.lineTo(xx, oy + th * f1); } ctx.stroke(); }
      if (e.id === o.cur) { ctx.lineWidth = Math.max(2, C * .02); ctx.strokeStyle = '#e9741f'; ctx.strokeRect(ox - C * .025, oy - C * .025, tw + C * .05, th + C * .05); }
      if (e.id === o.sel) { ctx.lineWidth = Math.max(3, C * .03); ctx.strokeStyle = '#1f8a77'; ctx.strokeRect(ox - C * .045, oy - C * .045, tw + C * .09, th + C * .09); }
      banner(ctx, e.room.name, X + S / 2, Y + S + C * .02, S * 1.05, C * .085);
      if (e.id === w.start) { ctx.save(); ctx.translate(ox + C * .02, oy + C * .02); ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? C * .035 : C * .085; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath(); ctx.fillStyle = '#e0aa22'; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = INKC; ctx.stroke(); ctx.restore(); }
      if (o.pip && e.id === o.cur) { const z = C * .34; ctx.drawImage(o.pip, X + S / 2 - z / 2, Y + S / 2 - z / 2, z, z); }
    }
  }
  return { heights, fence, desk, sheet, sheetRect, ground, pencilGrid, walls, border, tree, decor, banner, rose, thumb, world, M, FONT, h2 };
})();
