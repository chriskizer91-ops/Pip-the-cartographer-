/* ======================= shared/folk.js =======================
   The creatures and characters of a hand-made level, in the shapes shared/play.js plays:

     FOLK.foe(L, 'thornbug2', x, z, { r })        a foe that wanders a patrol box (r metres each way) and chases Pip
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
    snapclaw: { name: 'Snapclaw', make: MODELS.makeSnapclaw, scale: 1, reach: 1.4 }
  });
  const at = (L, x, z) => LAND.surf(L, x, z);
  const yawTo = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);

  function foe(L, k, x, z, o = {}) {
    const m = ROOM.FOES[k].make(), r = o.r ?? 5;
    m.position.set(x, at(L, x, z), z); m.rotation.y = o.face ?? Math.random() * 6.28;
    return { k, m, mat: null, home: new V3(x, 0, z), patrol: o.patrol || [x - r, z - r, 2 * r, 2 * r], goal: new V3(x, 0, z), wait: Math.random() * 2, vel: null, hits: 0 };
  }

  /* ---------- Snapclaw ---------- */
  const WAKE = 3.6, SCUTTLE = 1.7, CLOSE = 1.2, PINCH_AT = 2.1, BITE = 2.4;
  function snapclaw(L, x, z, o = {}) {
    const f = foe(L, 'snapclaw', x, z, { r: o.r ?? 4, face: o.face ?? 0 });
    f.face = o.face ?? 0; f.guardSay = 'Clink! Its stone shell is too hard from the front. Get round behind it!';
    f.reset = f => { f.st = 'tucked'; f.T = 0; f.pinchT = undefined; f.m.rotation.y = f.face; f.m.userData.setTucked?.(true); };
    f.reset(f);
    f.brain = snapBrain;
    // the stone block is its front: a hit from in front (or on a tucked block) clinks, and wakes it
    f.guard = (f, d) => { if (f.st === 'tucked' || f.st === 'home') { wake(f); return true; }
      const ry = f.m.rotation.y, fwX = Math.sin(ry), fwZ = Math.cos(ry), l = Math.hypot(d.x, d.z) || 1;
      return (fwX * -d.x + fwZ * -d.z) / l > .45; };
    return f;
  }
  function wake(f) { f.st = 'pop'; f.T = 0; f.m.userData.setTucked?.(false); f.m.userData.play?.('popout'); }
  function snapBrain(f, dt, c) {
    const m = f.m, u = m.userData, level = Math.abs(c.W.py - m.position.y) < 2.2;
    f.T += dt; f.cd = Math.max(0, (f.cd || 0) - dt);
    if (f.st === 'tucked') { if (c.dp < WAKE && level) wake(f); return false; }
    if (f.st === 'pop') { c.turnTo(m, c.toPip, Math.min(1, dt * 2)); if (f.T > .7) { f.st = 'out'; f.T = 0; f.sw = Math.random() < .5 ? 1 : -1; } return false; }
    if (f.st === 'home') {
      const v = new V3(f.home.x - m.position.x, 0, f.home.z - m.position.z), d = v.length();
      if (c.dp < WAKE && level) { f.st = 'out'; f.T = 0; return false; }
      if (d < .25) { m.rotation.y += Math.atan2(Math.sin(f.face - m.rotation.y), Math.cos(f.face - m.rotation.y)) * Math.min(1, dt * 4);
        if (Math.abs(Math.sin(f.face - m.rotation.y)) < .05) { f.st = 'tucked'; u.setTucked?.(true); } return false; }
      c.turnTo(m, new V3(v.z, 0, -v.x), Math.min(1, dt * 3)); m.position.addScaledVector(v.normalize(), 1.3 * dt); return true;   // sideways, the crab way
    }
    // out: the stone front turns toward Pip, but slowly, so a roll or a dash gets round it
    if (c.dp > 9 || !c.near || !level) { f.away = (f.away || 0) + dt; if (f.away > 2.5) { f.st = 'home'; f.away = 0; } } else f.away = 0;
    c.turnTo(m, c.toPip, Math.min(1, dt * 1.6));
    const ry = m.rotation.y, fw = new V3(Math.sin(ry), 0, Math.cos(ry)), side = new V3(fw.z, 0, -fw.x);
    if (f.pinchT !== undefined) {
      f.pinchT += dt;
      if (f.pinchT > .38 && !f.bit) { f.bit = true; const toP = c.toPip.clone().normalize();
        if (c.dp < BITE && fw.dot(toP) > .4 && Math.abs(c.W.py - m.position.y) < 1.2 && !(c.W.dashT > 0) && c.pip.userData.act !== 'roll') c.hurt(m.position); }
      if (f.pinchT > 1.1) f.pinchT = undefined;   // the claws come back slowly: a moment to get behind it
      return false;
    }
    if (c.dp < PINCH_AT && f.cd <= 0 && level) { f.pinchT = 0; f.bit = false; f.cd = 1.8; u.play?.('pinch'); return false; }
    if (f.T > 1.3) { f.T = 0; f.sw = -(f.sw || 1); }   // scuttle one way, then the other
    const v = side.multiplyScalar(f.sw * SCUTTLE); if (c.dp > PINCH_AT + .2) v.addScaledVector(c.toPip.clone().normalize(), CLOSE);
    m.position.addScaledVector(v, dt); return true;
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
