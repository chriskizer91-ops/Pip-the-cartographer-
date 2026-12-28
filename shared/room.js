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
    oak: { name: 'Oak', make: (seed, mat) => { const m = MODELS.makeOak(seed); m.material = mat; return m; }, occ: true, solid: .45, reach: 2.1 },
    pine: { name: 'Pine', make: (seed, mat) => MODELS.makePine(seed, mat), occ: true, solid: .45, reach: 1.7 },
    bush: { name: 'Bush', make: (seed, mat) => MODELS.makeBush(seed, mat), solid: .55, reach: 1 },
    rock: { name: 'Rock', make: (seed, mat) => MODELS.makeRock(seed, mat), solid: .7, reach: .9 },
    mushroom: { name: 'Bounce mushroom', make: (seed, mat) => PIECES.MAKE.mushroom(mat), bounce: true, reach: .7 },
    fence: { name: 'Fence', make: (seed, mat) => PIECES.MAKE.fence(mat), fence: true, reach: 1.1 },
    sign: { name: 'Signpost', make: (seed, mat) => PIECES.MAKE.sign(mat), solid: .25, sign: true, reach: .8 },
    torch: { name: 'Torch', make: (seed, mat) => PIECES.MAKE.torch(mat), solid: .2, reach: .6 },
    windmill: { name: 'Windmill', make: (seed, mat) => PIECES.MAKE.windmill(mat), occ: true, solid: 1.9, reach: 2.6 }
  };
  const FOES = { thornbug: { name: 'Thornbug', make: MODELS.makeThornbug, scale: 1.15, reach: 1.3 } };
  const WALLS = { '#': { name: 'Wall', h: 3 }, '-': { name: 'Low wall', h: 1 }, 'x': { name: 'Cracked wall', h: 3, breaks: true } };
  const WALL_M = 3;                                   // one stone picture covers 3 squares of wall face
  const EDGE = { n: 'north', s: 'south', e: 'east', w: 'west' };
  /* the middle of an exit, and the spot just inside it where Pip arrives */
  function exitSpot(r, e, inset = 1.4) {
    const [w, d] = r.size, m = e.at + e.w / 2;
    return e.side === 'n' ? { x: m, z: inset, face: 180 } : e.side === 's' ? { x: m, z: d - inset, face: 0 } : e.side === 'w' ? { x: inset, z: m, face: 90 } : { x: w - inset, z: m, face: 270 };
  }
  const HOLDS = ['coins', 'ember_acorn', 'gale_feather', 'glowcap_lantern', 'thistle_shield', 'star_compass'];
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
      ground: Array.from({ length: d }, () => base.repeat(w)), walls: Array.from({ length: d }, () => '.'.repeat(w)), height: Array.from({ length: d }, () => '0'.repeat(w)), shapes: [],
      props: [], foes: [], items: [], chests: [], traps: [], secrets: [], start: { x: w / 2, z: d - 6, face: 0 }, exits: [] };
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
    r.props = (raw.props || []).filter(p => PROPS[p?.k]).map(p => ({ k: p.k, x: X(p.x), z: Z(p.z), rot: num(p.rot, 0) % 360, s: clamp(num(p.s, 1), .5, 2), seed: Math.round(num(p.seed, 1)), ...(PROPS[p.k].sign ? { text: String(p.text ?? '').slice(0, 140) } : {}) }));
    const hrows = Array.isArray(raw.height) ? raw.height : [];
    r.height = r.walls.map((_, z) => { const src = typeof hrows[z] === 'string' ? hrows[z] : ''; let s = ''; for (let x = 0; x < w; x++) { const c = src[x]; s += c >= '0' && c <= '9' ? c : '0'; } return s; });
    r.foes = (raw.foes || []).filter(f => FOES[f?.k]).map(f => { const x = X(f.x), z = Z(f.z); const p = Array.isArray(f.patrol) ? f.patrol.map(v => num(v, 0)) : [x - 5, z - 5, 10, 10];
      return { k: f.k, x, z, patrol: fitBox(p, w, d) }; });
    const wrows = Array.isArray(raw.walls) ? raw.walls : [];
    r.walls = r.walls.map((row, z) => { const src = typeof wrows[z] === 'string' ? wrows[z] : ''; let s = ''; for (let x = 0; x < w; x++) s += WALLS[src[x]] ? src[x] : '.'; return s; });
    const C = v => Math.floor(clamp(num(v, 0), 0, 999)) + .5;   // traps sit in the middle of a square
    r.items = (raw.items || []).filter(i => PIECES.ITEMS[i?.k]).map(i => ({ k: i.k, x: X(i.x), z: Z(i.z), ...(i.hidden ? { hidden: true } : {}) }));
    r.chests = (raw.chests || []).filter(c => c && typeof c === 'object').map(c => ({ x: X(c.x), z: Z(c.z), rot: num(c.rot, 0) % 360, holds: HOLDS.includes(c.holds) ? c.holds : 'coins', ...(c.hidden ? { hidden: true } : {}) }));
    r.traps = (raw.traps || []).filter(t => t?.k === 'spikes').map(t => ({ k: 'spikes', x: Math.min(w - .5, C(t.x)), z: Math.min(d - .5, C(t.z)) }));
    if (raw.start) r.start = { x: X(raw.start.x), z: Z(raw.start.z), face: num(raw.start.face, 0) % 360 };
    // paths out of the room: a gap on one edge, `at` squares from the left (north and south edges) or the top (east and west)
    r.exits = (raw.exits || []).filter(e => e && EDGE[e.side]).map(e => { const len = e.side === 'n' || e.side === 's' ? w : d, ew = clamp(Math.round(num(e.w, 4)), 2, Math.min(10, len)); return { side: e.side, at: clamp(Math.round(num(e.at, (len - ew) / 2)), 0, len - ew), w: ew }; })
      .filter((e, i, a) => a.findIndex(o => o.side === e.side) === i);   // one path per edge
    for (const k of ['shapes', 'secrets']) if (Array.isArray(raw[k])) r[k] = raw[k];   // later steps fill these in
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
      if (Array.isArray(v) && v.length && (typeof v[0] === 'object' || k === 'ground' || k === 'walls' || k === 'height')) {
        L.push(`  "${k}": [`); v.forEach((e, j) => L.push('    ' + JSON.stringify(e) + (j < v.length - 1 ? ',' : ''))); L.push('  ]' + end);
      } else L.push(`  "${k}": ${JSON.stringify(v)}${end}`);
    });
    L.push('}'); return L.join('\n') + '\n';
  }
  const parse = text => normalize(JSON.parse(text));
  const cell = (r, x, z) => r.ground[z]?.[x];
  function setCell(r, x, z, ch) { if (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1] || r.ground[z][x] === ch) return false; const row = r.ground[z]; r.ground[z] = row.slice(0, x) + ch + row.slice(x + 1); return true; }

  const wallAt = (r, x, z) => (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1]) ? '.' : r.walls[z][x];
  function setWall(r, x, z, ch) { if (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1] || r.walls[z][x] === ch) return false; const row = r.walls[z]; r.walls[z] = row.slice(0, x) + ch + row.slice(x + 1); return true; }
  /* every face of the plain walls, as quads. A side is only made where the neighbour is lower, so a long
     wall is one solid block. Cracked walls count as empty here: they are their own pieces, so they can break. */
  const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  /* raised ground: each digit is half a square of height; water sits a little below its bank */
  const HSTEP = .5, WATER_DROP = .32;
  const levelAt = (r, x, z) => { const c = r.height[z]?.charCodeAt(x) - 48; return c >= 0 && c <= 9 ? c : 0; };
  function setLevel(r, x, z, v) { if (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1]) return false; v = clamp(v, 0, 9); if (levelAt(r, x, z) === v) return false; const row = r.height[z]; r.height[z] = row.slice(0, x) + v + row.slice(x + 1); return true; }
  const surf = (r, x, z) => (x < 0 || z < 0 || x >= r.size[0] || z >= r.size[1]) ? null : levelAt(r, x, z) * HSTEP - (r.ground[z][x] === 'w' ? WATER_DROP : 0);
  const surfAt = (r, x, z) => surf(r, clamp(Math.floor(x), 0, r.size[0] - 1), clamp(Math.floor(z), 0, r.size[1] - 1));
  /* the top of whatever stands on a square: a wall's top, or the ground */
  const topOf = (r, x, z) => { const s0 = surf(r, x, z); if (s0 === null) return null; const c = r.walls[z][x]; return c !== '.' && c !== 'x' ? s0 + WALLS[c].h : s0; };
  function wallQuads(r, cb) {
    const [w, d] = r.size;
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) {
      const c = r.walls[z][x]; if (c === '.' || c === 'x') continue;
      const t = topOf(r, x, z); cb('top', x, z, 0, t);
      for (let i = 0; i < 4; i++) { const n = topOf(r, x + DIRS[i][0], z + DIRS[i][1]) ?? 0; if (n < t) cb('side', x, z, i, t, Math.min(n, t)); }
    }
  }
  /* cliff faces: wherever a square of ground is higher than the one beside it */
  function cliffQuads(r, cb) {
    const [w, d] = r.size;
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) {
      const c = r.walls[z][x]; if (c !== '.' && c !== 'x') continue;
      const s0 = surf(r, x, z);
      for (let i = 0; i < 4; i++) { const n = surf(r, x + DIRS[i][0], z + DIRS[i][1]) ?? Math.min(0, s0); if (n < s0 - 1e-3) cb(x, z, i, s0, n); }
    }
  }
  /* one quad, corners counter-clockwise seen from outside, written into position and uv arrays */
  function quad(P, U, kind, x, z, dir, h, lo = 0) {
    let c, uv;
    if (kind === 'top') { c = [[x, h, z], [x, h, z + 1], [x + 1, h, z + 1], [x + 1, h, z]]; uv = c.map(p => [p[0] / 2, -p[2] / 2]); }
    else {
      const y0 = lo, y1 = h;
      c = dir === 0 ? [[x + 1, y0, z + 1], [x + 1, y0, z], [x + 1, y1, z], [x + 1, y1, z + 1]]
        : dir === 1 ? [[x, y0, z], [x, y0, z + 1], [x, y1, z + 1], [x, y1, z]]
        : dir === 2 ? [[x, y0, z + 1], [x + 1, y0, z + 1], [x + 1, y1, z + 1], [x, y1, z + 1]]
        : [[x + 1, y0, z], [x, y0, z], [x, y1, z], [x + 1, y1, z]];
      uv = c.map(p => [(dir < 2 ? p[2] : p[0]) / WALL_M, p[1] / WALL_M]);
    }
    for (const i of [0, 1, 2, 0, 2, 3]) { P.push(...c[i]); U.push(...uv[i]); }
  }
  function geoOf(P, U) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }
  /* walls go see-through in a tube around the line from the camera to Pip (and to the foe he's fighting),
     with the same dither as the trees, so a wall never hides Pip */
  const CUT = { uCamP: { value: new THREE.Vector3() }, uPipP: { value: new THREE.Vector3() }, uFoeP: { value: new THREE.Vector3() }, uFoeOn: { value: 0 }, uCutR: { value: 1.6 } };
  /* the same for a painted model that stands in a level (a tree, a mill, a cottage): its material is given the see-through on
     top of whatever else it does. Clear in the middle, melting away in dots at the rim; and whatever is right on the lens goes. */
  function seeThrough(m) {
    if (!m.isMeshLambertMaterial || m.userData.see) return m; m.userData.see = true; const was = m.onBeforeCompile, key = m.customProgramCacheKey;
    m.onBeforeCompile = (sh, r) => { was.call(m, sh, r); if (/uCamP/.test(sh.fragmentShader)) return; Object.assign(sh.uniforms, CUT);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSeeP;').replace('#include <project_vertex>', `#include <project_vertex>
{ vec4 sp = vec4(transformed, 1.);
#ifdef USE_INSTANCING
 sp = instanceMatrix * sp;
#endif
 vSeeP = (modelMatrix * sp).xyz; }`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vSeeP; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR;
float seeBay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float seeTube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.), r = mix(.75, uCutR, t); return max(p.y < b.y - .95 ? 0. : (1. - smoothstep(r * .68, r, length(p - a - ab * t))) * (1. - smoothstep(.93, .975, t)), 1. - smoothstep(1.4, 2.8, length(p - a))); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{ float f = seeTube(vSeeP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, seeTube(vSeeP, uCamP, uFoeP)); if (f > 0. && seeBay(gl_FragCoord.xy) > 1. - f) discard; }`); };
    m.customProgramCacheKey = () => 'see|' + (key === THREE.Material.prototype.customProgramCacheKey ? was.toString() : key.call(m)); m.needsUpdate = true; return m;
  }
  function wallMat(url) {
    const m = new THREE.MeshLambertMaterial({ map: artTex(url), flatShading: true, color: 0xeae4d8 });
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, CUT);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float tube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.), r = mix(.75, uCutR, t); return max(p.y < b.y - .95 ? 0. : (1. - smoothstep(r * .68, r, length(p - a - ab * t))) * (1. - smoothstep(.93, .975, t)), 1. - smoothstep(1.4, 2.8, length(p - a))); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{ float f = tube(vWP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, tube(vWP, uCamP, uFoeP)); if (f > 0. && bay(gl_FragCoord.xy) > 1. - f) discard; }`);
    };
    m.customProgramCacheKey = () => 'wallcut'; return m;
  }

  /* ---------- triangles ---------- */
  function countTris(obj) { let n = 0; obj.traverse(o => { if (o.isMesh && o.visible) { const g = o.geometry; n += (g.index ? g.index.count : g.attributes.position.count) / 3; } }); return n; }
  function estimate(room) {
    const [w, d] = room.size, parts = { ground: w * d * 2 + SKIRT_TRIS, walls: 0, trees: 0, foes: 0, treasure: 0, pip: PIP_TRIS() };
    wallQuads(room, () => parts.walls += 2); cliffQuads(room, () => parts.walls += 2);
    for (const row of room.walls) for (const c of row) if (c === 'x') parts.walls += 12;
    for (const p of room.props) parts.trees += trisOf(p.k);
    for (const f of room.foes) parts.foes += trisOf(f.k);
    for (const i of room.items) parts.treasure += PIECES.tris(i.k);
    parts.treasure += room.chests.length * PIECES.tris('chest') + room.traps.length * PIECES.tris('spikes') + room.exits.length * 60;
    parts.total = parts.ground + parts.walls + parts.trees + parts.foes + parts.treasure + parts.pip; return parts;
  }

  /* ---------- 3D ---------- */
  const TEXC = new Map();
  function artTex(url) {
    if (TEXC.has(url)) return TEXC.get(url);
    const t = new THREE.TextureLoader().load(url); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; TEXC.set(url, t); return t;
  }
  const tri = (a, b, c) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([...a, ...b, ...c], 3)); return g; };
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
        const y = surf(room, x, z);
        for (const [a, b] of [[0, 0], [0, 1], [1, 1], [0, 0], [1, 1], [1, 0]]) { pos[p++] = x + a; pos[p++] = y; pos[p++] = z + b; uv[u++] = (x + a) / TILE_M; uv[u++] = -(z + b) / TILE_M; }
      }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.computeVertexNormals();
      const mat = MODELS.makeMat({ map: artTex(ART.tiles[ch] || ART.tiles.g) }); mat.color.set(T.tint);
      const m = new THREE.Mesh(geo, mat); m.userData.ground = ch; g.add(m); grounds.push(m);
      if (ch === 'w') { mat.transparent = true; mat.opacity = .88; m.userData.water = true; }
    }
    const cP = [], cU = []; cliffQuads(room, (x, z, i, hi, lo) => quad(cP, cU, 'side', x, z, i, hi, lo));
    if (cP.length) { const cm = new THREE.Mesh(geoOf(cP, cU), wallMat(ART.walls.cliff || ART.walls.side)); cm.material.color.set(T.tint).lerp(new THREE.Color(0xffffff), .5); g.add(cm); grounds.push(cm); }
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
    const bounces = [], signs = [], spinners = [], flames = [];
    for (const p of room.props) {
      const P = PROPS[p.k], mat = MODELS.makeMat({ grain: 9 }), m = P.make(p.seed, mat), y = surfAt(room, p.x, p.z), a = p.rot * Math.PI / 180;
      m.position.set(p.x, y, p.z); m.rotation.y = a; m.scale.setScalar(p.s); g.add(m);
      if (P.occ) { const c = m.userData.canopy; occluders.push({ m, mat, x: p.x, z: p.z, cy: y + c.y * p.s, cr: c.r * p.s, fade: 1 }); }
      if (P.solid) solids.push([p.x, p.z, P.solid * p.s]);
      if (P.fence) for (const t of [-.8, 0, .8]) solids.push([p.x + Math.cos(a) * t * p.s, p.z - Math.sin(a) * t * p.s, .22]);
      if (P.bounce) bounces.push({ m, x: p.x, z: p.z, y, t: 0 });
      if (P.sign && p.text) signs.push({ x: p.x, z: p.z, text: p.text, said: -99 });
      if (m.userData.blades) spinners.push(m.userData.blades);
      if (m.userData.flame) flames.push(m.userData.flame);
    }
    // foes, each with its own material so a hit flashes only that one
    const foes = room.foes.map(f => {
      const F = FOES[f.k], m = F.make(), mat = MODELS.makeMat({ grain: 14, amt: .2 });
      m.traverse(o => { if (o.isMesh) o.material = mat; });
      m.position.set(f.x, surfAt(room, f.x, f.z), f.z); m.scale.setScalar(F.scale); g.add(m);
      return { k: f.k, m, mat, home: new THREE.Vector3(f.x, 0, f.z), patrol: f.patrol, goal: new THREE.Vector3(f.x, 0, f.z), wait: 0, vel: null, hits: 0 };
    });
    // walls: one mesh for all the tops, one for all the sides; every cracked wall is its own little block
    const tP = [], tU = [], sP = [], sU = [];
    wallQuads(room, (kind, x, z, dir, h, lo) => kind === 'top' ? quad(tP, tU, 'top', x, z, 0, h) : quad(sP, sU, 'side', x, z, dir, h, lo));
    if (tP.length) { g.add(new THREE.Mesh(geoOf(tP, tU), wallMat(ART.walls.top))); g.add(new THREE.Mesh(geoOf(sP, sU), wallMat(ART.walls.side))); }
    const cracks = [], cTop = wallMat(ART.walls.crackTop), cSide = wallMat(ART.walls.crackSide);
    for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) if (room.walls[z][x] === 'x') {
      const y0 = surf(room, x, z), a = [], au = [], b = [], bu = []; quad(a, au, 'top', x, z, 0, y0 + 3); for (let i = 0; i < 4; i++) quad(b, bu, 'side', x, z, i, y0 + 3, y0);
      const cg = new THREE.Group(); cg.add(new THREE.Mesh(geoOf(a, au), cTop), new THREE.Mesh(geoOf(b, bu), cSide)); g.add(cg);
      cracks.push({ x, z, m: cg, hits: 0 });
    }
    // treasure and traps
    const items = room.items.map(it => { const m = PIECES.MAKE[it.k](); m.position.set(it.x, surfAt(room, it.x, it.z), it.z); m.userData.y0 = m.position.y; m.visible = !it.hidden; g.add(m); return { k: it.k, m, hidden: !!it.hidden, got: false }; });
    const chests = room.chests.map(c => { const m = PIECES.MAKE.chest(); m.position.set(c.x, surfAt(room, c.x, c.z), c.z); m.rotation.y = c.rot * Math.PI / 180; m.visible = !c.hidden; g.add(m); return { m, holds: c.holds, hidden: !!c.hidden, open: 0, opened: false }; });
    const traps = room.traps.map(t => { const m = PIECES.MAKE.spikes(); m.position.set(t.x, surfAt(room, t.x, t.z), t.z); g.add(m); return { m, x: t.x, z: t.z, up: 0, phase: ((Math.floor(t.x) + Math.floor(t.z)) % 2) * 1.5 }; });
    // exits: a pair of posts with pennants either side of the gap
    const exits = room.exits.map(e => {
      const pb = new MODELS.B(21), along = e.side === 'n' || e.side === 's';
      for (const t of [e.at, e.at + e.w]) {
        const x = along ? t : (e.side === 'w' ? .3 : w - .3), z = along ? (e.side === 'n' ? .3 : d - .3) : t;
        pb.beam([x, 0, z], [x, 1.9, z], .09, .07, 5, 0x8a4d26); pb.add(new THREE.ConeGeometry(.12, .2, 5), 0xe0aa22, { pos: [x, 2, z] });
        pb.add(tri([x, 1.85, z], [x, 1.45, z], along ? [x + (t === e.at ? -.55 : .55), 1.65, z] : [x, 1.65, z + (t === e.at ? -.55 : .55)]), 0xe9741f, { vary: 0 });
      }
      const m = pb.mesh(MODELS.makeMat({ grain: 12 })); m.material.side = THREE.DoubleSide; const ep = exitSpot(room, e, .5); m.position.y = surfAt(room, ep.x, ep.z); g.add(m); return { ...e };
    });
    const pip = MODELS.makePip(); pip.position.set(room.start.x, Math.max(0, surfAt(room, room.start.x, room.start.z)), room.start.z); pip.rotation.y = (180 - room.start.face) * Math.PI / 180; g.add(pip);
    return { group: g, grounds, occluders, solids, foes, pip, items, chests, traps, cracks, exits, bounces, signs, spinners, flames, water: artTex(ART.tiles.w), surfAt: (x, z) => surfAt(room, x, z), isWater: (x, z) => room.ground[z]?.[x] === 'w',
      // for footsteps (shared/sound.js): what the square under a point is, and the level's background sound
      groundAt: (x, z) => ({ c: 'stone', b: 'stone', d: 'sand', p: 'wood', w: 'wade' })[room.ground[Math.floor(z)]?.[Math.floor(x)]] || 'grass',
      bed: { clover_meadow: 'amb_meadow', mirror_creek: 'amb_creek', amber_woods: 'amb_meadow' }[room.type], levelAt: (x, z) => levelAt(room, x, z), id: room.id, name: room.name, walls: room.walls.map(r => r.split('')), size: [w, d], type: T, start: room.start, tris: countTris(g) };
  }
  return { VERSION, TILE_M, GROUND, TYPES, PROPS, FOES, WALLS, HOLDS, CUT, seeThrough, EDGE, HSTEP, exitSpot, levelAt, setLevel, surfAt, wallAt, setWall, blank, normalize, fitBox, toText, parse, cell, setCell, build, estimate, countTris, trisOf, artTex };
})();
