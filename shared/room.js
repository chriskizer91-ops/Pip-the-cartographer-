/* ======================= shared/room.js =======================
   The room file format (see room-format.md) and the loader that turns a room file into a 3D room.
   The level builder and the game both use this file, so a room plays exactly the way it was built.
   Needs THREE and MODELS (the game's own model code, pulled from src/app.js at build time) in scope. */
const ROOM = (() => {
  const VERSION = 1, TILE_M = 4;   // one 64px ground picture covers 4 x 4 squares
  const GROUND = {
    g: { name: 'Grass' }, d: { name: 'Dirt' }, c: { name: 'Cobblestone' }, b: { name: 'Creek bank' },
    p: { name: 'Planks' }, l: { name: 'Autumn leaves' }, m: { name: 'Mushroom soil' }, w: { name: 'Water' }
  };
  const TYPES = {
    clover_meadow: { name: 'Clover Meadow', fog: 0x6f8f3c, sky: 0x7fc4ef, tint: 0xc6cf9c, base: 'g' },
    mirror_creek: { name: 'Mirror Creek', fog: 0x5f8f7c, sky: 0x8fcbe8, tint: 0xc6d4b0, base: 'g' },
    amber_woods: { name: 'Amber Woods', fog: 0x9a6a34, sky: 0xf0b66a, tint: 0xd8c49a, base: 'l' },
    glowcap_hollow: { name: 'Glowcap Hollow', fog: 0x3c3a5a, sky: 0x6a5a9a, tint: 0xa8a0c0, base: 'm' },
    windmill_ridge: { name: 'Windmill Ridge', fog: 0x7f9a5a, sky: 0x8cc8f0, tint: 0xc6cf9c, base: 'g' }
  };
  const PROPS = {   // tris are measured from the models when the page starts
    oak: { name: 'Oak', make: (seed, mat) => { const m = MODELS.makeOak(seed); m.material = mat; return m; }, occ: true, trunk: .45, reach: 2.1 },
    pine: { name: 'Pine', make: (seed, mat) => MODELS.makePine(seed, mat), occ: true, trunk: .45, reach: 1.7 }
  };
  const FOES = { thornbug: { name: 'Thornbug', make: MODELS.makeThornbug, scale: 1.15, reach: 1.3 } };
  const PIP_TRIS = () => (TRIS.pip ??= MODELS.makePip().userData.tris);
  const TRIS = {};
  function trisOf(kind) {
    if (TRIS[kind] === undefined) {
      if (PROPS[kind]) TRIS[kind] = countTris(PROPS[kind].make(1, MODELS.makeMat({ grain: 9 })));
      else if (FOES[kind]) TRIS[kind] = countTris(FOES[kind].make());
    }
    return TRIS[kind] || 0;
  }

  /* ---------- the file ---------- */
  function blank(type = 'clover_meadow', w = 48, d = 48) {
    const base = TYPES[type].base;
    return { format: 'pip-room', version: VERSION, id: 'room-' + Date.now().toString(36), name: TYPES[type].name, type, size: [w, d],
      ground: Array.from({ length: d }, () => base.repeat(w)), height: [], shapes: [], props: [], foes: [], items: [], chests: [], secrets: [],
      start: { x: w / 2, z: d - 6, face: 0 }, exits: [] };
  }
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const num = (v, d) => (typeof v === 'number' && isFinite(v)) ? v : d;
  function normalize(raw) {
    if (!raw || typeof raw !== 'object') throw new Error('This is not a room file.');
    if (raw.format && raw.format !== 'pip-room') throw new Error('This file is a "' + raw.format + '", not a room.');
    if ((raw.version || 1) > VERSION) throw new Error('This room was made by a newer version of the game (room format ' + raw.version + '). Update the game to open it.');
    const type = TYPES[raw.type] ? raw.type : 'clover_meadow';
    const w = clamp(Math.round(num(raw.size?.[0], 48)), 16, 128), d = clamp(Math.round(num(raw.size?.[1], 48)), 16, 128);
    const r = blank(type, w, d);
    r.id = String(raw.id || r.id).replace(/[^a-z0-9_-]/gi, '-').slice(0, 40) || r.id; r.name = String(raw.name || r.name).slice(0, 40);
    const rows = Array.isArray(raw.ground) ? raw.ground : [];
    r.ground = r.ground.map((row, z) => { const src = typeof rows[z] === 'string' ? rows[z] : ''; let s = ''; for (let x = 0; x < w; x++) { const ch = src[x]; s += GROUND[ch] ? ch : row[x]; } return s; });
    const X = v => clamp(num(v, w / 2), .5, w - .5), Z = v => clamp(num(v, d / 2), .5, d - .5);
    r.props = (raw.props || []).filter(p => PROPS[p?.k]).map(p => ({ k: p.k, x: X(p.x), z: Z(p.z), rot: num(p.rot, 0) % 360, s: clamp(num(p.s, 1), .5, 2), seed: Math.round(num(p.seed, 1)) }));
    r.foes = (raw.foes || []).filter(f => FOES[f?.k]).map(f => { const x = X(f.x), z = Z(f.z); const p = Array.isArray(f.patrol) ? f.patrol.map(v => num(v, 0)) : [x - 5, z - 5, 10, 10];
      return { k: f.k, x, z, patrol: fitBox(p, w, d) }; });
    if (raw.start) r.start = { x: X(raw.start.x), z: Z(raw.start.z), face: num(raw.start.face, 0) % 360 };
    for (const k of ['height', 'shapes', 'items', 'chests', 'secrets', 'exits']) if (Array.isArray(raw[k])) r[k] = raw[k];   // later steps fill these in
    return r;
  }
  function fitBox([x, z, bw, bd], w, d) {
    bw = clamp(bw, 2, w); bd = clamp(bd, 2, d);
    return [clamp(x, 0, w - bw), clamp(z, 0, d - bd), bw, bd].map(v => Math.round(v * 2) / 2);
  }
  /* written so the ground rows line up like a picture, and each object sits on one line */
  function toText(room) {
    const o = normalize(room), L = ['{'];
    const keys = Object.keys(o);
    keys.forEach((k, i) => {
      const v = o[k], end = i < keys.length - 1 ? ',' : '';
      if (Array.isArray(v) && v.length && (typeof v[0] === 'object' || k === 'ground')) {
        L.push(`  "${k}": [`); v.forEach((e, j) => L.push('    ' + JSON.stringify(e) + (j < v.length - 1 ? ',' : ''))); L.push('  ]' + end);
      } else L.push(`  "${k}": ${JSON.stringify(v)}${end}`);
    });
    L.push('}'); return L.join('\n') + '\n';
  }
  const parse = text => normalize(JSON.parse(text));
  const cell = (r, x, z) => r.ground[z]?.[x];
  function setCell(r, x, z, ch) { if (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1] || r.ground[z][x] === ch) return false; const row = r.ground[z]; r.ground[z] = row.slice(0, x) + ch + row.slice(x + 1); return true; }

  /* ---------- triangles ---------- */
  function countTris(obj) { let n = 0; obj.traverse(o => { if (o.isMesh && o.visible) { const g = o.geometry; n += (g.index ? g.index.count : g.attributes.position.count) / 3; } }); return n; }
  function estimate(room) {
    const [w, d] = room.size, parts = { ground: w * d * 2 + SKIRT_TRIS, trees: 0, foes: 0, pip: PIP_TRIS() };
    for (const p of room.props) parts.trees += trisOf(p.k);
    for (const f of room.foes) parts.foes += trisOf(f.k);
    parts.total = parts.ground + parts.trees + parts.foes + parts.pip; return parts;
  }

  /* ---------- 3D ---------- */
  const TEXC = new Map();
  function artTex(url) {
    if (TEXC.has(url)) return TEXC.get(url);
    const t = new THREE.TextureLoader().load(url); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; TEXC.set(url, t); return t;
  }
  const SKIRT_SEG = 36, SKIRT_TRIS = SKIRT_SEG * SKIRT_SEG * 2;
  function build(room, ART) {
    const [w, d] = room.size, T = TYPES[room.type], g = new THREE.Group(), grounds = [];
    // ground: one flat mesh per ground type, cells merged, texture laid in world space so neighbours join up
    const by = {};
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) { const ch = room.ground[z][x]; (by[ch] ||= []).push(x, z); }
    for (const [ch, cells] of Object.entries(by)) {
      const pos = new Float32Array(cells.length * 9), uv = new Float32Array(cells.length * 6);
      for (let i = 0, p = 0, u = 0; i < cells.length; i += 2) {
        const x = cells[i], z = cells[i + 1];
        for (const [a, b] of [[0, 0], [0, 1], [1, 1], [0, 0], [1, 1], [1, 0]]) { pos[p++] = x + a; pos[p++] = 0; pos[p++] = z + b; uv[u++] = (x + a) / TILE_M; uv[u++] = -(z + b) / TILE_M; }
      }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.computeVertexNormals();
      const mat = MODELS.makeMat({ map: artTex(ART.tiles[ch] || ART.tiles.g) }); mat.color.set(T.tint);
      const m = new THREE.Mesh(geo, mat); m.userData.ground = ch; g.add(m); grounds.push(m);
    }
    // the land around the room: level at the edge, then rolling up into the fog
    const S = Math.max(w, d) + 110, sk = new THREE.PlaneGeometry(S, S, SKIRT_SEG, SKIRT_SEG); sk.rotateX(-Math.PI / 2); sk.translate(w / 2, 0, d / 2);
    const pa = sk.attributes.position, suv = sk.attributes.uv;
    for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i), out = Math.hypot(Math.max(0, Math.abs(x - w / 2) - w / 2), Math.max(0, Math.abs(z - d / 2) - d / 2));
      pa.setY(i, out < 1 ? -.04 : MODELS.hashv(x, 0, z, 3)[1] * .8 + Math.max(0, out - 4) * .32); suv.setXY(i, x / TILE_M, -z / TILE_M); }
    sk.computeVertexNormals();
    const skMat = MODELS.makeMat({ map: artTex(ART.tiles[T.base]) }); skMat.color.set(T.tint).multiplyScalar(.85);
    g.add(new THREE.Mesh(sk, skMat));
    // props
    const occluders = [], solids = [];
    for (const p of room.props) {
      const P = PROPS[p.k], mat = MODELS.makeMat({ grain: 9 }), m = P.make(p.seed, mat);
      m.position.set(p.x, 0, p.z); m.rotation.y = p.rot * Math.PI / 180; m.scale.setScalar(p.s); g.add(m);
      if (P.occ) { const c = m.userData.canopy; occluders.push({ m, mat, x: p.x, z: p.z, cy: c.y * p.s, cr: c.r * p.s, fade: 1 }); solids.push([p.x, p.z, P.trunk * p.s]); }
    }
    // foes, each with its own material so a hit flashes only that one
    const foes = room.foes.map(f => {
      const F = FOES[f.k], m = F.make(), mat = MODELS.makeMat({ grain: 14, amt: .2 });
      m.traverse(o => { if (o.isMesh) o.material = mat; });
      m.position.set(f.x, 0, f.z); m.scale.setScalar(F.scale); g.add(m);
      return { k: f.k, m, mat, home: new THREE.Vector3(f.x, 0, f.z), patrol: f.patrol, goal: new THREE.Vector3(f.x, 0, f.z), wait: 0, vel: null, hits: 0 };
    });
    const pip = MODELS.makePip(); pip.position.set(room.start.x, 0, room.start.z); pip.rotation.y = (180 - room.start.face) * Math.PI / 180; g.add(pip);
    return { group: g, grounds, occluders, solids, foes, pip, size: [w, d], type: T, tris: countTris(g) };
  }
  return { VERSION, TILE_M, GROUND, TYPES, PROPS, FOES, blank, normalize, fitBox, toText, parse, cell, setCell, build, estimate, countTris, trisOf, artTex };
})();
