/* ======================= shared/play.js =======================
   Plays a room: the game's fixed-angle follow camera, the dither fade on trees in the way, tap-to-walk,
   Attack and Roll, and Thornbugs that wander their patrol box. The camera, fade and combat numbers
   are the same ones as the Clover Hill test room in src/app.js. */
const PLAY = (() => {
  const V3 = THREE.Vector3, sm = x => x * x * (3 - 2 * x);
  const CAM_OFF = new V3(0, 7.5, 11), RES_H = 360, RES_W = 240;
  function create({ canvas, wrap, onTris, onHud, onMsg, onTravel, onEnter }) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    renderer.setPixelRatio(1); renderer.outputColorSpace = THREE.SRGBColorSpace;
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, .1, 200);
    scene.add(new THREE.HemisphereLight(0xfff3dc, 0xc89c70, 2.0));
    const sun = new THREE.DirectionalLight(0xfff0d2, 2.4); sun.position.set(3, 6, 4); scene.add(sun);
    const backdrop = new THREE.Group(); scene.add(backdrop);
    const ray = new THREE.Raycaster(), tmpV = new V3(), segA = new V3(), segB = new V3();
    let W = null, running = false, marker = null, last = 0, triAcc = 0, keys = new Set();

    function band(url, radius, h, bottom, rep, alpha, order) {
      const t = new THREE.TextureLoader().load(url); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = THREE.RepeatWrapping; t.wrapT = alpha ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.repeat.set(rep, 1);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, h, 24, 1, true), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, depthWrite: false, transparent: alpha, alphaTest: alpha ? .5 : 0 }));
      m.position.y = bottom + h / 2; m.renderOrder = order; backdrop.add(m);
    }
    function disposeAll(o) { o.traverse(c => { if (c.geometry) c.geometry.dispose(); }); }

    /* one journey: hearts, coins and finds carry from room to room, and so does what Pip already
       picked up, opened or broke in each room he has been in */
    let S = null, WORLDF = null, ARTF = null;
    const fresh = () => ({ hearts: 3, coins: 0, found: [], visited: new Set(), done: {} });
    function playWorld(world, roomId, art) { WORLDF = world; ARTF = art; S = fresh(); enter(roomId, null, true); }
    function enter(id, arrive, intro) {
      const e = WORLD.byId(WORLDF, id), r = JSON.parse(JSON.stringify(e.room));
      let spot = r.start;
      if (arrive) { const x = WORLD.exitOn(r, arrive); spot = x ? ROOM.exitSpot(r, x) : ROOM.exitSpot(r, { side: arrive, at: (arrive === 'n' || arrive === 's' ? r.size[0] : r.size[1]) / 2 - 1, w: 2 }); }
      r.start = spot; load(r, ARTF, { intro }); S.visited.add(id); onEnter?.(id, e.room.name);
    }
    function load(room, ART, opts = {}) {
      if (!S) S = fresh();
      if (W) { scene.remove(W.group); disposeAll(W.group); }
      backdrop.clear();
      const A = ART.types[room.type] || ART.types.clover_meadow;
      // backdrop bands sized so the pictures keep their shape: circumference / repeats / picture aspect
      band(A.sky, 90, 90, -15, 2, false, -12);
      band(A.mtn, 80, 2 * Math.PI * 80 / 3 / A.mtnAspect, -2.5, 3, true, -11);
      band(A.hills, 70, 2 * Math.PI * 70 / 4 / A.hillsAspect * .9, -2.5, 4, true, -10);
      W = ROOM.build(room, ART);
      scene.add(W.group); scene.background = new THREE.Color(W.type.sky); scene.fog = new THREE.Fog(W.type.fog, 26 * camK, 60 * camK);
      W.camPos = W.pip.position.clone(); W.py = W.pip.position.y; W.vy = 0; W.air = false; W.fly = null; W.intro = opts.intro === false ? 1 : 0; W.target = null; W.ouch = 0; W.knock = null; W.exitCool = 1;
      Object.defineProperties(W, { hearts: { get: () => S.hearts, set: v => S.hearts = v }, coins: { get: () => S.coins, set: v => S.coins = v }, found: { get: () => S.found } });
      // put back what this journey already changed here
      const done = S.done[W.id] ||= { items: [], chests: [], cracks: [] };
      done.items.forEach(i => { const it = W.items[i]; if (it) { it.got = true; it.m.visible = false; } });
      done.chests.forEach(i => { const c = W.chests[i]; if (c) { c.opened = true; c.open = 1; c.m.visible = true; c.m.userData.hinge.rotation.x = -1.9; c.m.userData.glow.visible = false; } });
      done.cracks.forEach(i => { const k = W.cracks[i]; if (k) { k.m.removeFromParent(); W.walls[k.z][k.x] = '.'; } });
      W.done = done; hud(); return W;
    }
    /* Low resolution with sharp pixels: at least 360 rows, and at least 240 columns on a tall phone screen.
       The camera keeps the test room's angle. On a screen narrower than the test room's (3:4), it backs
       off along that same angle so you still see as much side to side. */
    let camK = 1;
    function resize() {
      const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return;
      const k = Math.max(RES_H / h, RES_W / w); renderer.setSize(Math.round(w * k), Math.round(h * k), false);
      camera.aspect = w / h; camera.updateProjectionMatrix();
      camK = THREE.MathUtils.clamp(.75 / camera.aspect, 1, 1.7);
      if (W) scene.fog.near = 26 * camK, scene.fog.far = 60 * camK;
    }
    new ResizeObserver(resize).observe(wrap);

    /* ---------- input: tap or hold to walk ---------- */
    let held = null;
    function groundAt(cx, cy) {
      const r = canvas.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1), camera);
      const hit = ray.intersectObjects(W.grounds)[0]; return hit ? hit.point.setY(0) : null;
    }
    canvas.addEventListener('pointerdown', e => { if (!running || W.intro < 1) return; canvas.setPointerCapture(e.pointerId); held = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now() }; const p = groundAt(e.clientX, e.clientY); if (p) { W.target = p; spawnMarker(p); } });
    canvas.addEventListener('pointermove', e => { if (!running || !held || held.id !== e.pointerId) return; const p = groundAt(e.clientX, e.clientY); if (p) W.target = p; });
    const up = e => { if (held && held.id === e.pointerId) held = null; };
    canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
    addEventListener('keydown', e => { if (!running) return; const k = e.key.toLowerCase(); keys.add(k); if (k === 'j') attack(); if (k === ' ') { jump(); e.preventDefault(); } if (k === 'k' || k === 'shift') roll(); });
    addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
    function attack() { if (!W || W.pip.userData.act) return; W.target = null; MODELS.pipPlay(W.pip, 'attack'); W.hitAt = .26; }
    const hud = () => onHud?.({ hearts: W.hearts, coins: W.coins, found: W.found.slice() });
    const say = m => onMsg?.(m);
    /* walls: a square is solid if it holds a wall that is still standing */
    /* a square blocks the way if a wall still stands on it, if it is water, or if its ground is higher
       than the feet can climb: one step walking, two while jumping */
    const solidAt = (x, z, feet, reach) => { const r = W.walls[z]; if (!r) return true; const c = r[x]; if (c === undefined || c === '#' || c === '-' || c === 'x') return true;
      if (W.isWater(x, z)) return true; return feet !== undefined && W.surfAt(x, z) > feet + reach; };
    function pushOut(p, rad, feet, reach) {
      const cx = Math.floor(p.x), cz = Math.floor(p.z);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const x = cx + i, z = cz + j; if (x < 0 || z < 0 || x >= W.size[0] || z >= W.size[1] || !solidAt(x, z, feet, reach)) continue;
        const nx = THREE.MathUtils.clamp(p.x, x, x + 1), nz = THREE.MathUtils.clamp(p.z, z, z + 1), dx = p.x - nx, dz = p.z - nz, dd = Math.hypot(dx, dz);
        if (dd < rad) { if (dd > 1e-5) { p.x = nx + dx / dd * rad; p.z = nz + dz / dd * rad; } else { p.z = z + 1 + rad; } }
      }
    }
    const NAMES = PIECES.ITEMS;
    function hurt(from) {
      if (W.ouch > 0) return; W.hearts--; W.ouch = 1.2; MODELS.pipPlay(W.pip, 'hurt');
      const k = new V3().subVectors(W.pip.position, from).setY(0); if (k.lengthSq() < 1e-4) k.set(0, 0, 1); W.knock = k.normalize().multiplyScalar(5);
      if (W.hearts <= 0) { W.hearts = 0; W.respawn = .6; say('Ouch! Pip gets back up where he came in'); }
      hud();
    }
    function give(k) {
      if (k === 'coins') { W.coins += 5; say('5 coins!'); }
      else if (k === 'coin') { W.coins++; }
      else { W.found.push(k); say('Found the ' + NAMES[k] + '!'); MODELS.pipPlay(W.pip, 'victory'); }
      hud();
    }
    function roll() { if (!W || W.pip.userData.act || W.air) return; MODELS.pipPlay(W.pip, 'roll'); }
    function jump() { if (!W || W.pip.userData.act || W.air || W.intro < 1) return; W.jumpFwd = W.lastMoving; MODELS.pipPlay(W.pip, 'jump'); }
    function spawnMarker(p) {
      if (!marker) { const b = new MODELS.B(1); b.add(new THREE.RingGeometry(.25, .4, 6), 0xffe27a, { rot: [-Math.PI / 2, 0, 0], vary: 0 }); marker = b.mesh(new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); }
      marker.position.copy(p).setY(.06); marker.userData.t = 0; W.group.add(marker);
    }

    /* ---------- the loop ---------- */
    function segDist(p, a, b) { const ab = tmpV.subVectors(b, a); const t = THREE.MathUtils.clamp(new V3().subVectors(p, a).dot(ab) / ab.lengthSq(), 0, 1); return p.distanceTo(a.clone().addScaledVector(ab, t)); }
    const turnTo = (o, v, k) => { const want = Math.atan2(v.x, v.z); o.rotation.y += Math.atan2(Math.sin(want - o.rotation.y), Math.cos(want - o.rotation.y)) * k; };
    function step(dt, t) {
      const pip = W.pip, [rw, rd] = W.size; let moving = false;
      const act = pip.userData.act;
      const fwdV = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
      if (act === 'roll') { pip.position.addScaledVector(fwdV, 5.5 * dt); W.target = null; }
      if (act === 'jump' && W.jumpFwd) pip.position.addScaledVector(fwdV, 3.4 * dt);
      if (W.fly) pip.position.addScaledVector(W.fly, dt);
      if (act && act !== 'roll') W.target = null;
      const kx = (keys.has('d') || keys.has('arrowright')) - (keys.has('a') || keys.has('arrowleft')), kz = (keys.has('s') || keys.has('arrowdown')) - (keys.has('w') || keys.has('arrowup'));
      if (!act && (kx || kz)) W.target = pip.position.clone().add(new V3(kx, 0, kz).normalize().multiplyScalar(.6));
      if (W.target) {
        const d = tmpV.subVectors(W.target, pip.position).setY(0), L = d.length();
        if (L > .15) { d.normalize(); pip.position.addScaledVector(d, Math.min(L, 3.6 * dt)); turnTo(pip, d, Math.min(1, dt * 14)); moving = true; }
        else if (!held) W.target = null;
      }
      if (W.knock) { pip.position.addScaledVector(W.knock, dt); W.knock.multiplyScalar(Math.max(0, 1 - dt * 7)); if (W.knock.length() < .1) W.knock = null; }
      W.ouch = Math.max(0, W.ouch - dt);
      if (W.respawn !== undefined) { W.respawn -= dt; if (W.respawn <= 0) { W.respawn = undefined; pip.position.set(W.start.x, 0, W.start.z); W.py = W.surfAt(W.start.x, W.start.z); W.air = false; W.fly = null; S.hearts = 3; hud(); W.camPos.copy(pip.position); W.target = null; W.knock = null; } }
      for (const [x, z, r] of W.solids) { const dx = pip.position.x - x, dz = pip.position.z - z, dd = Math.hypot(dx, dz), R = r + .35; if (dd < R && dd > 0) { pip.position.x = x + dx / dd * R; pip.position.z = z + dz / dd * R; } }
      for (const c of W.chests) if (c.m.visible) { const dx = pip.position.x - c.m.position.x, dz = pip.position.z - c.m.position.z, dd = Math.hypot(dx, dz); if (dd < .95 && dd > 0) { pip.position.x = c.m.position.x + dx / dd * .95; pip.position.z = c.m.position.z + dz / dd * .95; } }
      pushOut(pip.position, .35, W.py, W.air ? .15 : act === 'jump' ? 1.05 : .55);
      pip.position.x = THREE.MathUtils.clamp(pip.position.x, .4, rw - .4); pip.position.z = THREE.MathUtils.clamp(pip.position.z, .4, rd - .4);
      // up and down: steps are walked, ledges are fallen off, bounce mushrooms throw Pip high
      const g0 = W.surfAt(pip.position.x, pip.position.z);
      if (W.air) { W.vy -= 24 * dt; W.py += W.vy * dt; if (W.py <= g0) { W.py = g0; W.air = false; W.vy = 0; W.fly = null; } }
      else if (g0 < W.py - .6) { W.air = true; W.vy = 0; }
      else W.py += (g0 - W.py) * Math.min(1, dt * 14);
      for (const b of W.bounces) {
        b.t = Math.max(0, b.t - dt); const sq = b.m.userData.squash; if (sq) sq.scale.y = 1 - Math.sin(Math.min(1, b.t / .3) * Math.PI) * .35;
        if (!W.air && Math.hypot(pip.position.x - b.x, pip.position.z - b.z) < .75 && Math.abs(W.py - b.y) < .4) { W.air = true; W.vy = 11.5; b.t = .3; W.fly = fwdV.clone().multiplyScalar(W.lastMoving ? 3.2 : 0); W.target = null; MODELS.pipPlay(pip, 'jump'); }
      }
      pip.position.y = W.py;
      for (const sg of W.signs) if (t - sg.said > 8 && Math.hypot(pip.position.x - sg.x, pip.position.z - sg.z) < 1.8) { sg.said = t; say('The sign says: “' + sg.text + '”'); }
      for (const sp of W.spinners) sp.rotation.z += dt * 1.1;
      for (const f of W.flames) f.scale.set(1 + Math.sin(t * 17) * .08, 1 + Math.sin(t * 23 + 1) * .15, 1 + Math.sin(t * 19) * .08);
      W.water.offset.set(t * .025, Math.sin(t * .6) * .04);
      W.lastMoving = moving;
      // paths out: step onto the very edge inside an exit and Pip walks into the room next door
      W.exitCool = Math.max(0, W.exitCool - dt);
      if (!W.exitCool && !W.leaving) for (const e of W.exits) {
        const p = pip.position, along = e.side === 'n' || e.side === 's' ? p.x : p.z, edge = e.side === 'n' ? p.z : e.side === 's' ? rd - p.z : e.side === 'w' ? p.x : rw - p.x;
        if (edge < .7 && along > e.at && along < e.at + e.w) {
          const t = WORLDF && WORLD.travel(WORLDF, W.id, e.side);
          if (!t) { say(WORLDF ? 'The map ends here. Draw a room beyond it on the world map.' : 'This path leads off the map.'); W.exitCool = 2; W.target = null; W.knock = new V3(-WORLD.STEP[e.side][0], 0, -WORLD.STEP[e.side][1]).multiplyScalar(3); }
          else { W.leaving = true; W.target = null; const name = WORLD.byId(WORLDF, t.to).room.name; onTravel?.(name); setTimeout(() => { if (running) enter(t.to, t.arrive, false); }, 380); }
          break;
        }
      }
      // treasure: hidden things appear when Pip comes close; walking over a coin or a findable picks it up
      for (const it of W.items) {
        if (it.got) continue; const d = Math.hypot(pip.position.x - it.m.position.x, pip.position.z - it.m.position.z);
        if (it.hidden && !it.m.visible && d < 2.6) { it.m.visible = true; it.pop = 0; say('Something was hidden here!'); }
        if (it.pop !== undefined) { it.pop = Math.min(1, it.pop + dt * 3); it.m.scale.setScalar(sm(it.pop)); if (it.pop >= 1) it.pop = undefined; }
        it.m.rotation.y += dt * 2.2; it.m.position.y = it.m.userData.y0 + Math.sin(t * 3 + it.m.position.x) * .06;
        if (it.m.visible && d < .9) { it.got = true; it.m.visible = false; W.done.items.push(W.items.indexOf(it)); give(it.k); }
      }
      for (const c of W.chests) {
        const d = Math.hypot(pip.position.x - c.m.position.x, pip.position.z - c.m.position.z);
        if (c.hidden && !c.m.visible && d < 2.6) { c.m.visible = true; say('A hidden chest!'); }
        if (c.opened && c.open < 1) { c.open = Math.min(1, c.open + dt * 2.5); c.m.userData.hinge.rotation.x = -1.9 * sm(c.open); c.m.userData.glow.visible = c.open < 1; c.m.userData.glow.scale.setScalar(1 + c.open); }
      }
      // spike traps: down for a while, a little shake, then up for one second
      for (const tr of W.traps) {
        const ph = (t + tr.phase) % 3, want = ph > 1.75 && ph < 2.75 ? 1 : 0;
        tr.up = THREE.MathUtils.lerp(tr.up, want, Math.min(1, dt * (want ? 18 : 6)));
        tr.m.userData.spikes.position.y = -.48 + tr.up * .48 + (ph > 1.35 && ph < 1.75 ? Math.sin(t * 60) * .02 + .06 : 0);
        if (tr.up > .6 && Math.abs(pip.position.x - tr.x) < .62 && Math.abs(pip.position.z - tr.z) < .62 && pip.userData.act !== 'roll') hurt(new V3(tr.x, 0, tr.z));
      }
      pip.userData.anim(pip, t, moving, dt);
      // Thornbugs: wander inside the patrol box, chase Pip when he comes close, give up when he leaves the box
      let engaged = null, best = 7;
      for (const f of W.foes) {
        const bug = f.m, [px, pz, pw, pd] = f.patrol, toPip = new V3().subVectors(pip.position, bug.position).setY(0), dp = toPip.length();
        const near = pip.position.x > px - 3 && pip.position.x < px + pw + 3 && pip.position.z > pz - 3 && pip.position.z < pz + pd + 3;
        let bm = false, face = null;
        if (!bug.visible || f.vel) { /* stunned or gone */ }
        else if (dp < 6 && near) { face = toPip; if (dp > 2.4) { bug.position.addScaledVector(toPip.clone().normalize(), 1.4 * dt); bm = true; } }
        else { f.wait -= dt; const gv = new V3().subVectors(f.goal, bug.position).setY(0);
          if (gv.length() < .3) { if (f.wait <= 0) { f.goal.set(px + .8 + Math.random() * (pw - 1.6), 0, pz + .8 + Math.random() * (pd - 1.6)); f.wait = 1.5 + Math.random() * 2; } }
          else { bug.position.addScaledVector(gv.normalize(), 1.1 * dt); face = gv; bm = true; } }
        if (face) turnTo(bug, face, Math.min(1, dt * 5));
        if (f.vel) { bug.position.addScaledVector(f.vel, dt); f.vel.multiplyScalar(Math.max(0, 1 - dt * 6)); if (f.vel.length() < .05) f.vel = null; }
        bug.position.x = THREE.MathUtils.clamp(bug.position.x, px, px + pw); bug.position.z = THREE.MathUtils.clamp(bug.position.z, pz, pz + pd); pushOut(bug.position, .6, bug.position.y, .55); bug.position.y += (W.surfAt(bug.position.x, bug.position.z) - bug.position.y) * Math.min(1, dt * 10);
        f.flash = Math.max(0, (f.flash || 0) - dt); f.mat.emissive.setRGB(f.flash > 0 ? .9 : 0, f.flash > 0 ? .25 : 0, f.flash > 0 ? .1 : 0);
        if (f.poof !== undefined) { f.poof -= dt; bug.scale.setScalar(Math.max(.01, ROOM.FOES[f.k].scale * f.poof / .35)); if (f.poof <= 0) { f.poof = undefined; bug.visible = false; f.respawn = 4; MODELS.pipPlay(pip, 'victory'); } }
        if (f.respawn !== undefined) { f.respawn -= dt; if (f.respawn <= 0) { f.respawn = undefined; bug.position.copy(f.home); f.goal.copy(f.home); bug.scale.setScalar(ROOM.FOES[f.k].scale); bug.visible = true; } }
        bug.userData.anim(bug, t, bm, dt);
        if (bug.visible && dp < best) { best = dp; engaged = f; }
      }
      // sword hits: knockback, flash, three hits and it poofs
      if (W.hitAt !== undefined) { W.hitAt -= dt; if (W.hitAt <= 0) { W.hitAt = undefined;
        const fwd = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
        for (const f of W.foes) { const d = new V3().subVectors(f.m.position, pip.position).setY(0);
          if (f.m.visible && f.poof === undefined && d.length() < 2.9 && d.clone().normalize().dot(fwd) > .2) { f.vel = d.normalize().multiplyScalar(7); f.flash = .18; f.hits++; if (f.hits >= 3) { f.hits = 0; f.poof = .35; } } }
        // a swing at a chest opens it
        for (const c of W.chests) { const d = new V3().subVectors(c.m.position, pip.position).setY(0);
          if (c.m.visible && !c.opened && d.length() < 1.9 && d.normalize().dot(fwd) > .3) { c.opened = true; W.done.chests.push(W.chests.indexOf(c)); give(c.holds); } }
        // three swings break a cracked wall and open the way
        for (const k of W.cracks) { if (!k.m.parent) continue; const d = new V3(k.x + .5 - pip.position.x, 0, k.z + .5 - pip.position.z);
          if (d.length() < 1.9 && d.normalize().dot(fwd) > .3) { k.hits++; k.shake = .25;
            if (k.hits >= 3) { k.crumble = .4; W.walls[k.z][k.x] = '.'; W.done.cracks.push(W.cracks.indexOf(k)); if (!W.saidSecret) { W.saidSecret = true; say('The cracked wall broke. A secret way!'); } } } } } }
      for (const k of W.cracks) {
        if (k.shake > 0) { k.shake -= dt; k.m.position.x = Math.sin(t * 70) * .05 * (k.shake > 0 ? 1 : 0); }
        if (k.crumble !== undefined && k.m.parent) { k.crumble -= dt; k.m.scale.set(1, Math.max(.01, k.crumble / .4), 1); if (k.crumble <= 0) k.m.removeFromParent(); }
      }
      // fixed-angle follow camera; on arrival it first swoops down from straight above, like the map coming to life
      W.camPos.lerp(pip.position, Math.min(1, dt * 4));
      camera.position.copy(W.camPos).addScaledVector(CAM_OFF, camK); const look = new V3(W.camPos.x, W.camPos.y + 1, W.camPos.z);
      if (W.intro < 1) {
        W.intro = Math.min(1, W.intro + dt / 1.9); const e = sm(sm(W.intro)), fh = Math.tan(camera.fov * Math.PI / 360);
        const H0 = Math.max(rd / 2 / fh, rw / 2 / (fh * camera.aspect)) * 1.08, P0 = new V3(rw / 2, H0, rd / 2 + H0 * .04), L0 = new V3(rw / 2, 0, rd / 2);
        camera.far = Math.max(200, H0 * 1.5); camera.updateProjectionMatrix();
        camera.position.lerpVectors(P0, camera.position, e); look.lerpVectors(L0, look, e);
        scene.fog.near = THREE.MathUtils.lerp(H0 * 2, 26 * camK, e); scene.fog.far = THREE.MathUtils.lerp(H0 * 3, 60 * camK, e);
        if (W.intro >= 1) { camera.far = 200; camera.updateProjectionMatrix(); }
      }
      camera.lookAt(look);
      // trees in the sightline to Pip, or to the foe he's fighting, dither out; foes never fade
      segB.copy(pip.position).setY(W.py + 1.1); segA.copy(camera.position);
      const bugP = engaged ? engaged.m.position.clone().setY(engaged.m.position.y + .6) : null;
      ROOM.CUT.uCamP.value.copy(segA); ROOM.CUT.uPipP.value.copy(segB); ROOM.CUT.uFoeOn.value = bugP ? 1 : 0; if (bugP) ROOM.CUT.uFoeP.value.copy(bugP);
      for (const o of W.occluders) {
        const c = new V3(o.x, o.cy, o.z);
        let hide = segDist(c, segA, segB) < o.cr || segDist(new V3(o.x, 1, o.z), segA, segB) < .7;
        if (!hide && bugP) hide = segDist(c, segA, bugP) < o.cr || segDist(new V3(o.x, 1, o.z), segA, bugP) < .7;
        o.fade = THREE.MathUtils.lerp(o.fade, hide ? .28 : 1, Math.min(1, dt * 8)); o.mat.userData.u.uFade.value = o.fade;
      }
      if (marker && marker.parent) { marker.userData.t += dt; marker.scale.setScalar(1 + marker.userData.t * 1.5); if (marker.userData.t > .5) marker.removeFromParent(); }
      backdrop.position.set(camera.position.x, 0, camera.position.z);
    }
    let clockT = 0;
    function tick(now) {
      if (!running) return;
      const dt = Math.min(.05, (now - (last || now)) / 1000); last = now; clockT += dt;
      step(dt, clockT); renderer.render(scene, camera);
      triAcc += dt; if (triAcc > .5) { triAcc = 0; onTris?.(renderer.info.render.triangles, renderer.info.render.calls); }
      requestAnimationFrame(tick);
    }
    function start() { if (running) return; running = true; last = 0; resize(); requestAnimationFrame(tick); }
    function stop() { running = false; held = null; keys.clear(); }
    /* a small picture of a model, for the builder's map and menus */
    function snapshot(obj, { px = 96, half = 2, tilt = 90, lookY = 0 } = {}) {
      const s = new THREE.Scene(); s.add(new THREE.HemisphereLight(0xfff3dc, 0xc89c70, 2.0)); const l = new THREE.DirectionalLight(0xfff0d2, 2.4); l.position.set(3, 6, 4); s.add(l); s.add(obj);
      const cam = new THREE.OrthographicCamera(-half, half, half, -half, .1, 100), a = tilt * Math.PI / 180;
      cam.position.set(0, lookY + Math.sin(a) * 30, Math.cos(a) * 30); if (tilt > 89.9) cam.up.set(0, 0, -1); cam.lookAt(0, lookY, 0);
      const rt = new THREE.WebGLRenderTarget(px, px); rt.texture.colorSpace = THREE.SRGBColorSpace; renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(s, cam);
      const buf = new Uint8Array(px * px * 4); renderer.readRenderTargetPixels(rt, 0, 0, px, px, buf); renderer.setRenderTarget(null); rt.dispose();
      const c = document.createElement('canvas'); c.width = c.height = px; const cx = c.getContext('2d'), id = cx.createImageData(px, px);
      for (let y = 0; y < px; y++) id.data.set(buf.subarray((px - 1 - y) * px * 4, (px - y) * px * 4), y * px * 4);   // flip: GL reads bottom-up
      cx.putImageData(id, 0, 0); return c;
    }
    return { load, playWorld, start, stop, attack, roll, jump, resize, snapshot, renderer, get world() { return W; }, get session() { return S; }, camera, scene };
  }
  return { create, CAM_OFF };
})();
