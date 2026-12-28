/* ======================= shared/finds.js =======================
   The things a level is filled with (claude/pip-populate-brief.md, claude/pip-level-guide.md section 2), as the
   shapes shared/play.js plays. Make them in build() and pass them to LAND.room(L, { items, chests, cracks, signs,
   hits, zones, cull, add }). Every model is the real one from src/app.js.

   const F = FINDS.start(L)                  one per level build: collects everything below
   F.coins(points)                           star coins at [x, z] or [x, z, y] (y = the ground if left out);
                                             all of a level's coins are one draw
   FINDS.trail(points, every)                points every `every` metres along a line through `points`
   FINDS.ring(x, z, r, n)                    n points in a ring
   F.chest(x, z, { holds, hidden, rot })     a Treasure Chest: holds 'coins' (5), 'coins10', or an item key;
                                             hidden ones appear when Pip comes close; opened by a swing
   F.boulder(x, z, { s })                    a Cracked Boulder (s = size, 1 = 1.4 m): solid until three swings
                                             break it; put a chest or coins behind it
   F.sign(x, z, rot, text | { lines, when }) a Signpost; Pip reads it standing close (with `when`, by flag)
   F.prop(name, x, z, { y, rot, s })         a still model, merged with the rest (one draw per material for all)
   F.model(name, x, z, { y, rot, s, always }) a model that moves (animated each frame); drawn only when it's in
                                             the picture and under the draw budget, unless `always`
   F.pin(level, n, x, z, { y })              a Survey Pin. Pip with the spyglass plants it (pins.<level> + 1);
                                             without it, a toast says the spyglass would fit
   F.dig(level, x, z)                        the X: shows once all three pins are planted; a swing digs up the
                                             Map Fragment (fragment.<level>)
   F.clue(level, name, x, z, { y, rot, toast })  the teacher's clue: stepping by it says the toast (clue.<level>)
   F.hit(x, y, z, r, fn, label)              something a swing works (fn(api) with api = { say, give, W });
                                             label: the word on its button when Pip is close ('Use' if left out)
   F.zone(x, y, z, r, enter, leave)          a place that does something when Pip steps in
   F.room()                                  everything, for LAND.room: { items, chests, cracks, signs, hits, zones, cull, add }
   FINDS.update(t, dt)                       every frame (after LAND.update): moves, coins, the X */
const FINDS = (() => {
  const V3 = THREE.Vector3;
  const live = [];   // { m, anim } for every moving model of the level being played
  let coinSet = null, digs = [];
  const pins = [], clues = [];   // where this level's survey pins and its teacher's clue stand, for the Atlas sheet and the goal pointer (shared/goals.js)
  const say0 = () => {};

  function trail(pts, every = 2.2) {
    const out = [];
    for (let i = 0; i < pts.length - 1; i++) { const [ax, az] = pts[i], [bx, bz] = pts[i + 1], d = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(d / every));
      for (let k = i === 0 ? 0 : 1; k <= n; k++) out.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]); }
    return out;
  }
  const ring = (x, z, r, n) => Array.from({ length: n }, (_, k) => [x + Math.cos(k / n * 6.283) * r, z + Math.sin(k / n * 6.283) * r]);

  function start(L) {
    live.length = 0; digs = []; pins.length = 0; clues.length = 0;
    const at = (x, z, y) => y ?? LAND.surf(L, x, z);
    const items = [], chests = [], cracks = [], signs = [], hits = [], zones = [], cull = [], add = [], props = [];
    const place = (name, x, z, o = {}) => { const m = MODELS[name](); m.position.set(x, at(x, z, o.y), z); m.rotation.y = (o.rot || 0) * Math.PI / 180; if (o.s) m.scale.setScalar(o.s); return m; };
    const F = {
      coins(points) {
        const proto = PIECES.MAKE.coin(), src = proto.children[0];
        const inst = new THREE.InstancedMesh(src.geometry, src.material, points.length); inst.frustumCulled = false;
        const list = points.map(([x, z, y]) => { const o = new THREE.Object3D(); o.position.set(x, at(x, z, y), z); o.userData.y0 = o.position.y;
          o.rotation.y = (x * .9 + z * .55) % (Math.PI * 2);   // each coin starts at its own turn, so a trail ripples and some faces always show
          return { k: 'coin', m: o, hidden: false, got: false, noAdd: true }; });
        items.push(...list); add.push(inst); coinSet = { inst, list }; return list.length;
      },
      chest(x, z, o = {}) { const m = place('makeTreasureChest', x, z, o); m.visible = !o.hidden; chests.push({ m, holds: o.holds || 'coins10', hidden: !!o.hidden }); return m; },
      boulder(x, z, o = {}) {
        const s = o.s || 1, m = place('makeCrackedBoulder', x, z, { ...o, s }), R = .75 * s, cells = [];
        for (let cz = Math.floor(z - R); cz <= Math.floor(z + R); cz++) for (let cx = Math.floor(x - R); cx <= Math.floor(x + R); cx++)
          if (Math.hypot(Math.max(cx, Math.min(x, cx + 1)) - x, Math.max(cz, Math.min(z, cz + 1)) - z) < R) cells.push([cx, cz]);
        cracks.push({ cells, cx: x, cz: z, m, r: R + 1.4 }); return m;   // r: how close a swing must be
      },
      sign(x, z, rot, t) { props.push(['makeSignpost', x, z, { rot }]); signs.push(typeof t === 'string' ? { x, z, text: t } : { x, z, ...t, text: (t.lines || [])[0] }); },
      prop(name, x, z, o = {}) { props.push([name, x, z, o]); },
      model(name, x, z, o = {}) { const m = place(name, x, z, o); live.push(m); (o.always ? add : cull).push(m); return m; },
      pin(level, n, x, z, o = {}) {
        const m = F.model('makeSurveyPin', x, z, o), flag = 'pin.' + level + '.' + n;
        pins.push({ level, n, x, y: m.position.y, z, flag });
        zones.push({ x, y: m.position.y, z, r: 1.6, enter: ({ say }) => {
          if (J.has(flag)) return;
          if (!J.has('item.spyglass')) { say("A brass survey pin. Your teacher's spyglass would fit it."); return; }
          J.set(flag); const k = J.pin(level); m.userData.play?.('plant');
          if (typeof HUD !== 'undefined') { HUD.pin({ level, n, x, y: m.position.y, z, k }); return; }   // the big moment: the view lifts and the map inks itself in
          say(k >= 3 ? 'The third pin! The blot wipes away, and an X marks a spot on the map.' : 'The spyglass clicks onto the brass pin. The map inks in all round! (' + k + ' of 3)');
        } });
        return m;
      },
      dig(level, x, z) {
        const b = new MODELS.B(41); for (const a of [.785, -.785]) b.add(new THREE.BoxGeometry(1.5, .04, .28), 0x9a2a1a, { pos: [0, 0, 0], rot: [0, a, 0], vary: 0 });
        const m = b.mesh(MODELS.makeMat({ grain: 10 })); m.position.set(x, at(x, z) + .04, z); add.push(m);
        const d = { m, level, x, z, y: m.position.y }; digs.push(d);
        hits.push({ x, y: d.y, z, r: 1.6, get off() { return !m.visible; }, label: 'Dig', icon: 'dig', hit: ({ give }) => { J.fragment(level); m.visible = false; give('map_fragment'); } });
        return m;
      },
      clue(level, name, x, z, o = {}) {
        const m = F.model(name, x, z, o);
        clues.push({ level, x, y: m.position.y, z });
        zones.push({ x, y: m.position.y, z, r: 1.4, enter: ({ say }) => { if (J.has('clue.' + level)) return; J.clue(level); say(o.toast || "Your teacher's mark!"); } });
        return m;
      },
      hit(x, y, z, r, fn, label, icon) { const h = { x, y, z, r, hit: fn, label, icon }; hits.push(h); return h; },
      zone(x, y, z, r, enter, leave) { const zn = { x, y, z, r, enter, leave }; zones.push(zn); return zn; },
      room() {
        const merged = props.length ? PLANTS.mergeModels(props.map(([name, x, z, o]) => ({ shape: 'model:' + name, x, y: at(x, z, o.y), z, rot: (o.rot || 0) * Math.PI / 180, s: o.s || 1 }))).meshes : [];
        return { items, chests, cracks, signs, hits, zones, cull, add: [...add, ...merged] };
      }
    };
    return F;
  }

  const m4 = new THREE.Matrix4(), zero = new THREE.Matrix4().makeScale(0, 0, 0);
  function update(t, dt) {
    for (const m of live) if (m.userData.seen !== false) m.userData.anim?.(m, t, false, dt);
    if (coinSet) { const { inst, list } = coinSet;
      list.forEach((it, i) => { const o = it.m; if (!o.visible || it.got) inst.setMatrixAt(i, zero); else { o.updateMatrix(); inst.setMatrixAt(i, o.matrix); } });
      inst.instanceMatrix.needsUpdate = true; }
    for (const d of digs) d.m.visible = J.get('pins.' + d.level) >= 3 && !J.has('fragment.' + d.level);
  }
  return { start, update, trail, ring, pins, clues, get digs() { return digs; } };
})();
