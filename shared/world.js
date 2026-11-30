/* ======================= shared/world.js =======================
   The world file: Pip's whole map. Rooms sit on a grid of map squares, like a page of an atlas.
   Two rooms side by side are joined when both have a path out on the edges that face each other:
   walk out of one and you walk into the other. See room-format.md for the file itself. */
const WORLD = (() => {
  const VERSION = 1, MAX = 20;
  const STEP = { n: [0, -1], s: [0, 1], e: [1, 0], w: [-1, 0] }, OPP = { n: 's', s: 'n', e: 'w', w: 'e' };
  const slug = s => String(s || 'room').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 28) || 'room';
  function fromRoom(room) { return { format: 'pip-world', version: VERSION, name: "Pip's World", start: room.id, rooms: [{ id: room.id, at: [0, 0], room }] }; }
  function normalize(raw) {
    if (!raw || typeof raw !== 'object') throw new Error('This is not a world file.');
    if (raw.format === 'pip-room') return fromRoom(ROOM.normalize(raw));
    if (raw.format && raw.format !== 'pip-world') throw new Error('This file is a "' + raw.format + '", not a world.');
    if ((raw.version || 1) > VERSION) throw new Error('This world was made by a newer version of the game. Update the game to open it.');
    const w = { format: 'pip-world', version: VERSION, name: String(raw.name || "Pip's World").slice(0, 40), start: null, rooms: [] }, used = new Set(), cells = new Set();
    for (const e of (raw.rooms || [])) {
      if (!e || !e.room || w.rooms.length >= MAX) continue;
      const room = ROOM.normalize(e.room), at = [Math.round(+e.at?.[0] || 0), Math.round(+e.at?.[1] || 0)];
      if (cells.has(at + '')) continue;
      let id = room.id, n = 2; while (used.has(id)) id = room.id + '-' + n++;
      room.id = id; used.add(id); cells.add(at + ''); w.rooms.push({ id, at, room });
    }
    if (!w.rooms.length) { const r = ROOM.blank(); r.id = 'meadow-1'; w.rooms.push({ id: r.id, at: [0, 0], room: r }); }
    w.start = w.rooms.some(e => e.id === raw.start) ? raw.start : w.rooms[0].id;
    return w;
  }
  function toText(w) {
    const n = normalize(w), L = ['{', `  "format": "pip-world",`, `  "version": ${VERSION},`, `  "name": ${JSON.stringify(n.name)},`, `  "start": ${JSON.stringify(n.start)},`, '  "rooms": ['];
    n.rooms.forEach((e, i) => { const body = ROOM.toText(e.room).trimEnd().split('\n').map(l => '      ' + l).join('\n').trimStart();
      L.push(`    { "id": ${JSON.stringify(e.id)}, "at": [${e.at}],`, `      "room": ${body} }${i < n.rooms.length - 1 ? ',' : ''}`); });
    L.push('  ]', '}'); return L.join('\n') + '\n';
  }
  const parse = text => normalize(JSON.parse(text));
  const byId = (w, id) => w.rooms.find(e => e.id === id);
  const atCell = (w, c, r) => w.rooms.find(e => e.at[0] === c && e.at[1] === r);
  const neighbour = (w, e, side) => atCell(w, e.at[0] + STEP[side][0], e.at[1] + STEP[side][1]);
  const exitOn = (room, side) => room.exits.find(x => x.side === side);
  /* where a path leads: the room next door and the exit Pip comes in by, or nothing if the map ends there */
  function travel(w, id, side) {
    const e = byId(w, id), n = e && neighbour(w, e, side); if (!n) return null;
    const back = exitOn(n.room, OPP[side]); return { to: n.id, arrive: OPP[side], two: !!back };
  }
  /* every pair of rooms side by side, and whether a path joins them both ways, one way, or not at all */
  function joins(w) {
    const out = [];
    for (const e of w.rooms) for (const side of ['e', 's']) {
      const n = neighbour(w, e, side); if (!n) continue;
      const a = !!exitOn(e.room, side), b = !!exitOn(n.room, OPP[side]);
      out.push({ a: e.id, b: n.id, side, state: a && b ? 'both' : a || b ? 'one' : 'none' });
    }
    return out;
  }
  function addExit(room, side) { if (exitOn(room, side)) return; const len = side === 'n' || side === 's' ? room.size[0] : room.size[1]; room.exits.push({ side, at: Math.round((len - 4) / 2), w: 4 }); }
  function setPath(w, aId, side, on) {
    const a = byId(w, aId), b = a && neighbour(w, a, side); if (!b) return;
    for (const [r, sd] of [[a.room, side], [b.room, OPP[side]]]) { if (on) addExit(r, sd); else r.exits = r.exits.filter(x => x.side !== sd); }
  }
  function uniqueId(w, name) { const base = slug(name); let id = base, n = 2; while (byId(w, id)) id = base + '-' + n++; return id; }
  /* a new room on an empty map square, joined straight away to every room beside it */
  function addRoom(w, c, r, type) {
    if (w.rooms.length >= MAX || atCell(w, c, r)) return null;
    const room = ROOM.blank(type); room.id = uniqueId(w, room.name); room.start = { x: room.size[0] / 2, z: room.size[1] / 2, face: 180 };
    const e = { id: room.id, at: [c, r], room }; w.rooms.push(e);
    for (const side of ['n', 's', 'e', 'w']) if (neighbour(w, e, side)) setPath(w, e.id, side, true);
    return e;
  }
  function removeRoom(w, id) {
    const e = byId(w, id); if (!e || w.rooms.length < 2) return false;
    for (const side of ['n', 's', 'e', 'w']) { const n = neighbour(w, e, side); if (n) n.room.exits = n.room.exits.filter(x => x.side !== OPP[side]); }
    w.rooms = w.rooms.filter(x => x !== e); if (w.start === id) w.start = w.rooms[0].id; return true;
  }
  function bounds(w) { const cs = w.rooms.map(e => e.at[0]), rs = w.rooms.map(e => e.at[1]); return [Math.min(...cs), Math.min(...rs), Math.max(...cs), Math.max(...rs)]; }
  return { VERSION, MAX, STEP, OPP, fromRoom, normalize, toText, parse, byId, atCell, neighbour, exitOn, travel, joins, setPath, addRoom, removeRoom, uniqueId, bounds, slug };
})();
