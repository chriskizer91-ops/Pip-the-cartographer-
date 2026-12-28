/* A flat practice field for the fighting tests (tools/tests/combat/run.sh builds it; it is not part of the game).
   64 x 64 m of grass at 2 m, a pond in the north-east, a 10 m tower rock in the north-west, a 12 m pit with no way out in
   the south-west, a low rock wall, a cracked boulder with a chest behind it, a hidden chest and a survey pin.
   LEVEL.spawn(kind, x, z, { r }) puts a foe down while playing; LEVEL.clear() takes them all away. */
const LEVEL = (() => {
  const W = 64, D = 64, L = LAND.create(W, D), { G, KD, WET, FLOOR } = L, KIND = LAND.KIND, START = { x: 32, z: 40, face: 0 };
  LAND.each(L, (x, z, cx, cz, i) => {
    FLOOR[i] = 1; G[i] = 2; KD[i] = KIND.grass; if (cx < 2 || cz < 2 || cx > W - 2 || cz > D - 2) { G[i] = 11; KD[i] = KIND.rock; return; }
    if (cx > 42 && cz < 24 && cx < 61 && cz > 3) { G[i] = 1.4; WET[i] = 1; KD[i] = KIND.sand; }
    else if (cx < 14 && cz < 14) { G[i] = 12; KD[i] = KIND.rock; }
    else if (cx > 4 && cx < 14 && cz > 50 && cz < 60) { G[i] = -10; KD[i] = KIND.rock; }
    else if (cz > 28 && cz < 30 && cx > 14 && cx < 24) { G[i] = 5; KD[i] = KIND.rock; }
    else if (Math.hypot(cx - 32, cz - 40) < 6) KD[i] = KIND.sand; });
  LAND.walk(L); LAND.deck(L, 50, 24, 53, 14, 2); LAND.deck(L, 50, 14, 53, 24, 2); LAND.traps(L, { start: START });
  const TYPE = { name: 'Practice field', fog: 0xbfe2ee, sky: 0x9fd8f5, tint: 0xffffff, base: 'g' }; let FD = null, R = null;
  function build(room) {
    FD = FINDS.start(L); FD.boulder(50, 44); FD.chest(50, 47); FD.chest(20, 42, { hidden: true }); FD.pin('test', 1, 56, 56); FD.coins([[36, 40], [37, 40]]);
    const F = FD.room(); R = LAND.room(L, { id: 'arena', name: 'Practice field', type: TYPE, start: START, exits: [], foes: [], journey: 'test', items: F.items, chests: F.chests, cracks: F.cracks, zones: F.zones, hits: F.hits, cull: F.cull, add: F.add });
    return R;
  }
  LAND.register('arena', build);
  const add = f => { R.group.add(f.m); R.foes.push(f); return f; };
  return { id: 'arena', name: 'Practice field', subtitle: 'tests', textures: ['thornbug', 'puffcapatlas', 'puffcapmesh', 'puffcaprig', 'glimmerwing', 'bramblehog', 'mosslug', 'mere', 'covefolk', 'finds', 'survey', 'builds', 'flora'], L, W, D, KIND, START,
    room: () => ({ level: 'arena', format: 'pip-room', version: 1, id: 'arena', name: 'Practice field', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); FINDS.update(LAND.TIME.value, dt); },
    spawn: (k, x, z, o = {}) => add(k === 'snapclaw' ? FOLK.snapclaw(L, x, z, o) : FOLK.foe(L, k, x, z, o)),
    clear() { for (const f of R.foes) f.m.removeFromParent(); R.foes.length = 0; } };
})();
