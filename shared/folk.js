/* ======================= shared/folk.js =======================
   The creatures and characters of a hand-made level, in the shapes shared/play.js plays:

     FOLK.foe(L, 'thornbug2', x, z, { r })        a foe that wanders a patrol box (r metres each way) and fights Pip when
                                                  he comes near. Kinds: thornbug2, snapclaw, bramblehog, puffcap, mosslug,
                                                  glimmerwing, pondskater (it lives on water). How each one fights, its
                                                  health and its size: COMBAT.KIND in shared/combat.js
     FOLK.snapclaw(L, x, z, { face, r })          Snapclaw: a hermit crab that sits as a plain sandstone block until Pip
                                                  comes close, then pops out, scuttles sideways and pinches. Its stone
                                                  front shrugs off hits: get round behind it (a roll or a dash).
     FOLK.npc(L, make, x, z, { id, name, lookAt, lines, when, gives, showIf, hideIf })
                                                  someone to talk to: turns to Pip and says a line at a time; which
                                                  lines, and whether they are here at all, come from the journey's flags
                                                  (shared/journey.js). make: a function or a name ('makeOdo').
     FOLK.ferry(L, { a, b, via, water, landA, landB, lines })
                                                  Shellback: waits at dock a; Pip steps onto his shell and he swims the
                                                  path to dock b. If Pip waits at the other dock, he comes to fetch him.
                                                  His shell is a moving floor (LAND.mover); the two docks are linked for
                                                  the trap check (LAND.link), so land only the ferry reaches is no trap.

   Pass the results to LAND.room(L, { foes, npcs }). Models come from MODELS (src/app.js and the model builder's
   epic groups; see levels/build.py). Units are metres; every model faces +z with its base at y = 0. */
const FOLK = (() => {
  const V3 = THREE.Vector3;
  // the foe kinds levels use, added to ROOM.FOES so play.js can poof and bring them back (scale 1: the baked models are true size)
  Object.assign(ROOM.FOES, {
    thornbug2: { name: 'Thornbug', make: MODELS.makeThornbug2, scale: 1, reach: 1.3 },
    snapclaw: { name: 'Snapclaw', make: MODELS.makeSnapclaw, scale: 1, reach: 1.4 },
    bramblehog: { name: 'Bramblehog', make: MODELS.makeBramblehog, scale: 1, reach: 1.2 },
    puffcap: { name: 'Puffcap', make: MODELS.makePuffcap, scale: 1, reach: 1.2 },
    mosslug: { name: 'Mosslug', make: MODELS.makeMosslug, scale: 1, reach: 1.4 },
    glimmerwing: { name: 'Glimmerwing', make: MODELS.makeGlimmerwing, scale: 1, reach: 1.2 },
    pondskater: { name: 'Pondskater', make: MODELS.makePondskater, scale: 1, reach: 1.4 }
  });
  const at = (L, x, z) => LAND.surf(L, x, z);
  const yawTo = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);

  function foe(L, k, x, z, o = {}) {
    const m = ROOM.FOES[k].make(), r = o.r ?? 5;
    m.position.set(x, at(L, x, z), z); m.rotation.y = o.face ?? Math.random() * 6.28;
    return { k, m, mat: null, home: new V3(x, 0, z), patrol: o.patrol || [x - r, z - r, 2 * r, 2 * r], goal: new V3(x, 0, z), wait: Math.random() * 2, vel: null, hits: 0 };
  }

  /* ---------- Snapclaw: starts as a plain sandstone block, facing its own way (how it wakes and fights: COMBAT.KIND.snapclaw) ---------- */
  function snapclaw(L, x, z, o = {}) {
    const f = foe(L, 'snapclaw', x, z, { r: o.r ?? 4, face: o.face ?? 0 }); f.face = o.face ?? 0;
    f.reset = f => { f.st = 'tucked'; f.T = 0; f.m.rotation.y = f.face; f.m.userData.setTucked?.(true); };
    f.reset(f); return f;
  }

  /* ---------- people ---------- */
  // o: { id, name, lines, when, gives, showIf, hideIf (shared/journey.js), lookAt or face, hello, r, talk, look, gap }.
  // Returns null if the journey says they're not here (checked as the level loads, so nobody vanishes mid-talk).
  function npc(L, make, x, z, o = {}) {
    if (typeof J !== 'undefined' && !J.here(o)) return null;
    if (typeof make === 'string') make = MODELS[make];
    const m = make(); m.position.set(x, o.y ?? at(L, x, z), z);
    const face = o.lookAt ? yawTo(x, z, o.lookAt[0], o.lookAt[1]) : (o.face || 0); m.rotation.y = face;
    return { m, face, id: o.id, name: o.name, lines: o.lines || [], when: o.when, gives: o.gives, r: o.r ?? .7, talk: o.talk, look: o.look, hello: o.hello, gap: o.gap, still: o.still, shop: o.shop ?? o.id === 'bramble' };   // shop: his wares open once he has said his lines (shared/shop.js)
  }

  /* ---------- Shellback the ferry ---------- */
  // Shellback is drawn 1.35x the model's size (bigger than Pip, as in the art) and floats a little high, so his shell shows
  const SWIM = 3.4, BIG = 1.35, DECK = 1.29 * BIG, WATERLINE = .91 * BIG - .25;
  function ferry(L, o) {
    const m = MODELS.makeShellback(), water = o.water ?? 0, mv = LAND.mover(L, { r: o.r ?? 1.45 });
    m.scale.setScalar(BIG);
    const pts = [o.a, ...(o.via || []), o.b].map(([x, z]) => new V3(x, 0, z));
    const F = { mv, at: 'a', state: 'dock', wait: 0, fetchT: 0, path: null, seg: 0, d: 0, pathAB: pts, pathBA: pts.slice().reverse(), landA: o.landA, landB: o.landB, water };
    m.position.set(o.a[0], water - WATERLINE, o.a[1]); m.rotation.y = o.faceA ?? yawTo(o.a[0], o.a[1], pts[1].x, pts[1].z);
    const box = ([x, z], s = 3) => [Math.floor(x - s), Math.floor(z - s), Math.ceil(x + s), Math.ceil(z + s)];
    LAND.link(L, box(o.landA), box(o.landB));
    const n = { m, ferry: F, still: true, talkAct: null, r: 0, talk: 3.2, look: 0, gap: 12, id: o.id, name: o.name, lines: o.lines || [], when: o.when, tick: ferryTick };
    place(n, 0); return n;
  }
  function place(n, t) { const F = n.ferry, m = n.m; m.position.y = F.water - WATERLINE + Math.sin(t * 1.3) * .05; F.mv.x = m.position.x; F.mv.z = m.position.z; F.mv.y = m.position.y + DECK; }
  function ferryTick(n, dt, t, dn, W) {
    const F = n.ferry, m = n.m, mv = F.mv, p = W.pip.position;
    if (F.state === 'dock') {
      mv.moving = false; n.moving = false;
      if (mv.rider) { F.wait += dt; if (F.wait > .8) go(F, false); }
      else { F.wait = 0;
        const other = F.at === 'a' ? F.landB : F.landA;   // Pip waiting at the other dock: swim over to fetch him
        F.fetchT = Math.hypot(p.x - other[0], p.z - other[1]) < 4 && !W.air ? F.fetchT + dt : 0;
        if (F.fetchT > 1.2) go(F, true); }
    } else {
      const path = F.path, a = path[F.seg], b = path[F.seg + 1], seg = b.clone().sub(a), len = seg.length();
      const sp = SWIM * Math.min(1, .3 + Math.min(F.done, F.len - F.done) / 2.5);   // slow at the start and the end of the trip
      F.d += sp * dt; F.done += sp * dt;
      if (F.d >= len) { F.seg++; F.d -= len; if (F.seg >= path.length - 1) { F.at = F.at === 'a' ? 'b' : 'a'; F.state = 'dock'; F.wait = 0; F.fetchT = 0; const e = path[path.length - 1]; m.position.x = e.x; m.position.z = e.z; place(n, t); return; } }
      const A = path[F.seg], B = path[F.seg + 1], dir = B.clone().sub(A), L2 = dir.length(); dir.normalize();
      m.position.x = A.x + dir.x * Math.min(F.d, L2); m.position.z = A.z + dir.z * Math.min(F.d, L2);
      const want = Math.atan2(dir.x, dir.z); m.rotation.y += Math.atan2(Math.sin(want - m.rotation.y), Math.cos(want - m.rotation.y)) * Math.min(1, dt * 2.5);
      mv.moving = true; n.moving = true;
    }
    place(n, t);
  }
  function go(F, empty) { F.state = 'go'; F.path = F.at === 'a' ? F.pathAB : F.pathBA; F.seg = 0; F.d = 0; F.done = 0; F.empty = empty;
    F.len = 0; for (let i = 1; i < F.path.length; i++) F.len += F.path[i].distanceTo(F.path[i - 1]); }

  return { foe, snapclaw, npc, ferry };
})();
