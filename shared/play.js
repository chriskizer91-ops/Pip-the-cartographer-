/* ======================= shared/play.js =======================
   Plays a room: a follow camera you can turn and zoom, the dither fade on trees in the way, a joystick
   (phone) or WASD (laptop) to walk and run, tap-to-walk, Jump, Attack and Roll, and Thornbugs that wander
   their patrol box. The camera starts at the same angle as the Clover Hill test room in src/app.js.

   Controls (Dec 2026, Christopher's ask):
   - Phone: joystick bottom left. Lean it a little to walk, push it to the edge to run. Drag anywhere else
     on the view to turn the camera round Pip and tilt it; pinch to zoom. A quick tap still walks Pip there.
     The page's Roll, Jump and Attack buttons call roll(), jump() and attack() here.
   - Laptop: WASD or the arrow keys walk; tap a direction twice quickly and hold it to run (Shift also runs).
     Space jumps, J attacks, K rolls, L dashes, E (or U) uses the item in hand (hold it for the shield and the feather),
     R changes the item. Drag with the mouse to turn the camera, mouse wheel (or + and -) to zoom, Q and C turn it too.
   Walking is relative to the camera: "up" on the stick is always away from the camera.

   How Pip moves (Dec 2026, "get the walking mechanics down"):
   - Walk 3.6 m/s, run 8.2 m/s. He takes about 0.15 s to get up to speed and to stop, so he never slides.
   - Jump is real: he leaves the ground and keeps the speed and direction he had, so a running jump goes
     much farther than a walking one. In the air the stick steers him a little. Press Jump again in the air
     for one more jump (he does a flip). Jump still works for a moment after walking off a ledge, and a
     press just before landing jumps as he lands.
   - How high (Christopher, Dec 2026: "the jump should be at least his full height, the double jump double that"):
     one jump lifts his feet 2.75 m, Pip's own height, and the second adds another 2.75 m. The most he can get
     onto is 2.85 m with one jump and 5.6 m with two (PLAY.CLIMB), so a cliff that must stop him needs to be
     6 m or more. A 4 m terrace face can be double-jumped. He clears any creature with one jump.
   - Dash (the Dash button, or L): a burst at 18 m/s for 0.22 s, about 4 m, on the ground or once in the air
     (level, no drop). Keep pressing Dash and he keeps flying level (the sky dash). It can start out of a walk, run, jump, the end of a roll or a landed hit. Attack during
     a dash (or twice quickly with nothing near) is a dash attack: a burst forward with the sword that hits
     everything it meets, as two hits at once. The combo, the dive, dodges, foes and items: shared/combat.js.
   - Moves chain. Jump while walking or running. Roll out of a run and keep the speed; point the stick to
     roll that way. Jump out of the second half of a roll. Attack while running is a short lunge. Once the
     sword has hit, Roll or Jump cuts the swing short, and so does simply walking away.
     There is no roll in the air. A button pressed a moment early is remembered and done as soon as it can be.
   - Water is a wall while Pip is on the ground. In the air he can cross over it, and landing in it sends
     him back to the last safe spot he stood on (W.lastSafe) with a quick blink and no lost heart. The same
     happens if he lands where the level says there is no way out (W.trapAt), or falls 30 m. */
/* the joystick: bottom left, only on touch screens. It reports x (right) and y (forward), each -1..1. A thumb that lands
   just beside it still takes hold of it (its ::before is a wider, unseen edge). */
const STICK = (() => {
  const CSS = `.pip-stick{position:absolute;left:calc(14px + env(safe-area-inset-left,0px));bottom:calc(16px + env(safe-area-inset-bottom,0px));width:136px;height:136px;touch-action:none;z-index:2;opacity:.94;display:none;transition:opacity .2s}
body.touch .pip-stick{display:block}
.pip-stick::before{content:'';position:absolute;inset:-26px -8px -30px -30px;border-radius:40px}
.pip-stick>svg{position:absolute;inset:0;width:100%;height:100%;filter:drop-shadow(0 3px 3px #1b120866)}
.pip-stick i{position:absolute;left:50%;top:50%;width:62px;height:62px;margin:-31px 0 0 -31px}
.pip-stick i svg{width:100%;height:100%;display:block;filter:drop-shadow(0 3px 2px #1b120888)}
.pip-stick.run i .face{fill:#e9741f}.pip-stick.run i .mark{stroke:#fff4e2}`;
  // a ring of flat brass facets, lit from the upper left: the stick here and every round button of shared/hud.js wear it
  const BRASS = [[92, 62, 22], [255, 226, 138]];
  function bezel(n, R0, R1, turn = 0) { let o = '';
    for (let i = 0; i < n; i++) { const a = (i + turn) / n * Math.PI * 2, b = (i + 1 + turn) / n * Math.PI * 2, m = (a + b) / 2, k = Math.max(0, Math.min(1, .46 - .5 * Math.sin(m + .7) + (i % 2 ? .07 : -.05)));
      const c = BRASS[0].map((v, j) => Math.round(v + (BRASS[1][j] - v) * k)), P = (r, t) => (50 + Math.cos(t) * r).toFixed(2) + ' ' + (50 + Math.sin(t) * r).toFixed(2);
      o += `<path d="M${P(R0, a)}L${P(R1, a)}L${P(R1, b)}L${P(R0, b)}Z" fill="rgb(${c})" stroke="rgb(${c})" stroke-width=".5"/>`; }
    return o; }
  const poly = (n, R, turn = 0) => Array.from({ length: n }, (_, i) => { const a = (i + turn) / n * Math.PI * 2; return (50 + Math.cos(a) * R).toFixed(2) + ',' + (50 + Math.sin(a) * R).toFixed(2); }).join(' ');
  // the stick is a compass: brass rim, dark glass, four points; its knob is a parchment seal
  const DIAL = `<svg viewBox="0 0 100 100" aria-hidden="true"><polygon points="${poly(16, 49.5, .5)}" fill="#2b1b0e"/>${bezel(16, 42, 48, .5)}<polygon points="${poly(16, 42, .5)}" fill="#2b1b0e" opacity=".58"/>${[0, 90, 180, 270].map(a => `<path d="M50 13l4.6 8.6h-9.2z" fill="${a ? '#f3e3bd' : '#ff8a3c'}" opacity=".95" transform="rotate(${a} 50 50)"/>`).join('')}</svg>`;
  const KNOB = `<svg viewBox="0 0 100 100"><polygon points="${poly(12, 49, .5)}" fill="#2b1b0e"/>${bezel(12, 38, 46, .5)}<polygon class="face" points="${poly(12, 38, .5)}" fill="#f6e8c8"/><path class="mark" d="M50 32v36M32 50h36" stroke="#8a6236" stroke-width="5" stroke-linecap="round"/></svg>`;
  const coarse = () => matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && !matchMedia('(any-pointer: fine)').matches);
  let letGo = null;
  function mount(wrap, set) {
    if (!wrap) return null;
    // a touch screen shows the stick and the buttons; a laptop does not, unless a finger touches its screen
    document.body.classList.toggle('touch', coarse());
    addEventListener('pointerdown', e => { if (e.pointerType === 'touch') document.body.classList.add('touch'); }, true);
    if (!document.getElementById('pip-stick-css')) { const s = document.createElement('style'); s.id = 'pip-stick-css'; s.textContent = CSS; document.head.append(s); }
    const el = document.createElement('div'), knob = document.createElement('i'); el.className = 'pip-stick'; el.setAttribute('aria-label', 'Walk: lean to walk, push to the edge to run'); el.innerHTML = DIAL; knob.innerHTML = KNOB; el.append(knob); wrap.append(el);
    const R = 52; let id = null;
    function move(e) {
      const r = el.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2), L = Math.hypot(dx, dy), k = L > R ? R / L : 1;
      knob.style.transform = `translate(${dx * k}px,${dy * k}px)`; const x = dx * k / R, y = -dy * k / R;
      el.classList.toggle('run', Math.hypot(x, y) > .78); set(x, y);
    }
    function end(e) { if (e.pointerId !== id) return; id = null; knob.style.transform = ''; el.classList.remove('run'); set(0, 0); }
    el.addEventListener('pointerdown', e => { if (id !== null && id !== e.pointerId && el.hasPointerCapture?.(id)) return; id = e.pointerId; try { el.setPointerCapture(id); } catch (x) { /* a finger that is already gone */ } move(e); e.preventDefault(); });
    el.addEventListener('pointermove', e => { if (e.pointerId === id) move(e); });
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end); el.addEventListener('lostpointercapture', end);
    letGo = () => { if (id !== null) end({ pointerId: id }); };   // the page lost the finger (a phone call, another app): the stick springs back
    return el;
  }
  return { mount, bezel, poly, letGo: () => letGo?.() };
})();
const PLAY = (() => {
  const V3 = THREE.Vector3, sm = x => x * x * (3 - 2 * x);
  const CAM_OFF = new V3(0, 7.5, 11);
  const WALK = 3.6, RUN = 8.2;                            // metres per second; walking is the old speed
  /* ---------- how Pip moves: the numbers, in metres and seconds ---------- */
  const GRAV = 34;                                        // how hard he is pulled down, m/s each second (stronger than before, so the big jump stays snappy)
  const PIP_H = 2.75;                                     // Pip's own height, ears included
  const JUMP_H = PIP_H, AIR_H = PIP_H;                    // Christopher: one jump is at least his full height, the double jump twice that
  const LIP = .1;                                         // in the air he gets onto a ledge if his feet are within this of its top
  const JUMP_V = Math.sqrt(2 * GRAV * JUMP_H), AIR_V = Math.sqrt(2 * GRAV * AIR_H);   // the take-off speeds that give those heights
  const CLIMB = { one: JUMP_H + LIP, two: JUMP_H + AIR_H + LIP };   // the highest ledge he can get onto: 2.85 m with one jump, 5.6 m with two
  const DASH_V = 18, DASH_T = .22, DASH_CD = .45;         // Dash: a burst at 18 m/s for 0.22 s (about 4 m), then a short wait before the next
  const SKY = .3;                                         // the sky dash: press Dash again this soon after an air dash and it goes on
  const ACCEL = 55, BRAKE = 60, TURN = 85;                // speeding up, stopping, turning right round: each takes about 0.15 to 0.2 s at a run
  const AIR_ACCEL = 10;                                   // steering in the air is gentle
  const COYOTE = .1, BUFFER = .12;                        // Jump still works this long after walking off a ledge; a Jump pressed this early still counts
  const ROLL_V = 5.5, ROLL_OUT = .36;                     // a roll from standing; from this far into a roll (0.62 s long) Jump may cut it short
  const LUNGE_BRAKE = 14;                                 // an attack on the move slides to a stop (how fast it starts: shared/combat.js)
  const SAFE_T = .25, FALL_OUT = 30, POP_T = .4;          // on good ground this long = a safe spot; a fall this deep, or water, pops him back; the blink lasts this long
  const CAM0 = { yaw: 0, pitch: .30, dist: 10.4 };          // a little above and behind Pip, low enough to see the hills and the sky
  const PITCH = [.06, 1.35], DIST = [4.5, 90];   // zoom out far enough to see a whole level (no minimap needed)
  function create({ canvas, wrap, onTris, onHud, onMsg, onTravel, onEnter, onLeave }) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: /[?&]keep/.test(location.search) });
    renderer.setPixelRatio(1); renderer.outputColorSpace = THREE.SRGBColorSpace;
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, .1, 200);
    LOOK.start({ renderer, scene, camera, canvas, wrap }); LOOK.onSize = () => resize();   // the sun, the sky and how sharp the picture is (shared/look.js)
    const look = new V3(), ray = new THREE.Raycaster(), tmpV = new V3(), segA = new V3(), segB = new V3();
    let W = null, running = false, marker = null, last = 0, triAcc = 0, keys = new Set();

    function disposeAll(o) { o.traverse(c => { if (c.geometry) c.geometry.dispose(); }); }

    /* one journey: hearts, coins and finds carry from room to room, and so does what Pip already
       picked up, opened or broke in each room he has been in */
    let S = null, WORLDF = null, ARTF = null;
    const fresh = () => ({ hearts: 3, maxHearts: 3, coins: 0, found: [], visited: new Set(), done: {} });
    function playWorld(world, roomId, art) { WORLDF = world; ARTF = art; S = fresh(); enter(roomId, null, true); }
    function enter(id, arrive, intro) {
      const e = WORLD.byId(WORLDF, id), r = JSON.parse(JSON.stringify(e.room));
      let spot = r.start;
      if (arrive) { const x = WORLD.exitOn(r, arrive); spot = x ? ROOM.exitSpot(r, x) : ROOM.exitSpot(r, { side: arrive, at: (arrive === 'n' || arrive === 's' ? r.size[0] : r.size[1]) / 2 - 1, w: 2 }); }
      r.start = spot; load(r, ARTF, { intro }); S.visited.add(id); onEnter?.(id, e.room.name);
    }
    // in a hand-made level the journey remembers coins, the number of hearts and what was already taken (shared/journey.js)
    const KEEP = () => typeof J !== 'undefined' && !WORLDF;
    function load(room, ART, opts = {}) {
      if (!S) { S = fresh(); if (KEEP()) { S.hearts = S.maxHearts = J.val('maxHearts', 3); S.coins = J.val('coins', 0); } }
      if (W) { scene.remove(W.group); disposeAll(W.group); }
      W = ROOM.build(room, ART);
      scene.add(W.group); W.moodType = room.type; LOOK.enter(W); if (W.landAt) VIEW.dress(W); fogFit();
      W.camPos = W.pip.position.clone(); W.py = W.pip.position.y; W.vy = 0; W.air = false; W.intro = opts.intro === false || FX.calm || W.ownIntro ? 1 : 0;   // (no swoop for a phone that asks for less motion)
      W.target = null; W.ouch = 0; W.knock = null; W.exitCool = 1;
      // moving: his speed along the ground, the jump left in the air, and the safe spots he has stood on
      W.vel = new V3(); W.rollV = ROLL_V; W.dashT = 0; W.dashCd = 0; W.airDash = 1; W.skyT = 9; W.dashAtk = false; W.dashId = 0; W.coyote = 0; W.airJumps = 1; W.airT = 0; W.takeY = W.py; W.flip = undefined; W.pop = null; W.told = {};
      // (a level may open on a lower, wider view; it eases back as he walks)
      { const q = W.start.pitch ?? room.start.pitch; cam.yaw = W.pip.rotation.y + Math.PI; cam.pitch = q ?? CAM0.pitch; W.openView = q !== undefined; }
      W.lastSafe = null; W.safeLog = []; W.safeT = 0; wish = null; veil.style.opacity = 0;
      if (!(W.wetAt ? W.wetAt(W.pip.position.x, W.pip.position.z) : W.isWater(Math.floor(W.pip.position.x), Math.floor(W.pip.position.z)))) W.lastSafe = { x: W.pip.position.x, y: W.py, z: W.pip.position.z };
      // a soft round shadow on the ground under Pip, so you can see how high he is and where a jump will come down
      W.shadow = new THREE.Mesh(new THREE.CircleGeometry(.44, 20), new THREE.MeshBasicMaterial({ color: 0x1a2a34, transparent: true, opacity: .34, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
      W.shadow.rotation.x = -Math.PI / 2; W.shadow.renderOrder = 2; W.shadow.position.set(W.pip.position.x, W.py + .04, W.pip.position.z); W.group.add(W.shadow);
      Object.defineProperties(W, { hearts: { get: () => S.hearts, set: v => S.hearts = v }, maxHearts: { get: () => S.maxHearts, set: v => { S.maxHearts = v; if (KEEP()) J.put('maxHearts', v); } }, coins: { get: () => S.coins, set: v => { S.coins = v; if (KEEP()) J.put('coins', v); } }, found: { get: () => S.found } });
      // put back what this journey already changed here
      const done = S.done[W.id] ||= { items: [], chests: [], cracks: [] };
      if (KEEP()) { for (const k of ['items', 'chests', 'cracks']) done[k] = J.taken(W.id, k, W[k].length);
        W.chests.forEach((c, i) => { if (W.journey && J.has('chest.' + W.journey + '.' + i) && !done.chests.includes(i)) done.chests.push(i); });   // (saves from before `took`)
        W.items.forEach((it, i) => { if (it.k !== 'coin' && J.has('item.' + it.k) && !done.items.includes(i)) done.items.push(i); });
        for (const k of ['items', 'chests', 'cracks']) { const id = W.id, of = W[k].length, plain = done[k].push; done[k].push = function (i) { J.took(id, k, i, of); return plain.call(this, i); }; } }   // from here on, whatever is added is kept for good
      done.items.forEach(i => { const it = W.items[i]; if (it) { it.got = true; it.m.visible = false; } });
      done.chests.forEach(i => { const c = W.chests[i]; if (c) { c.opened = true; c.open = 1; if (c.hidden) c.m.visible = true; if (c.m.userData.hinge) { c.m.userData.hinge.rotation.x = -1.9; c.m.userData.glow.visible = false; } else c.m.userData.play?.('open'); } });
      done.cracks.forEach(i => { const k = W.cracks[i]; if (k) { k.m.removeFromParent(); for (const [x, z] of k.cells || [[k.x, k.z]]) W.walls[z][x] = '.'; } });
      W.done = done; if (typeof GLIDE !== 'undefined') GLIDE.fill(W); if (typeof DRAW !== 'undefined') DRAW.fill(W);             // the places only the sky dash reaches (shared/glide.js)
      if (typeof SKYRACE !== 'undefined') SKYRACE.fill(W, { cam, eye: camera.position, give, hand: () => !!drag || handT > 0 || camMode !== 'follow' });   // the sky races (shared/skyrace.js)
      FX.start(W, scene); COMBAT.start(W, { S: () => S, begin, want: readWant, say, give, hud, popBack, pushOut, crackHit, scene, camera });
      hud(); if (typeof SOUND !== 'undefined') SOUND.enter(W); if (typeof CAST !== 'undefined') CAST.enter(W, cam); if (typeof LIFE !== 'undefined') LIFE.enter(W); return W;
    }
    /* The picture fills the window; LOOK decides how sharp. Upright phones get a taller lens and stand a little farther
       back, so Pip stays a good size and you still see to both sides. */
    const eyeO = {}, foeP = new V3(); let camK = 1, portrait = false, stale = true;   // stale: the last picture is gone (a new size), so it must be drawn again even while the world waits
    function resize() {
      const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return;
      const [rw, rh] = LOOK.size(w, h); renderer.setSize(rw, rh, false); stale = true;
      camera.aspect = w / h; portrait = camera.aspect < .8; camera.fov = THREE.MathUtils.clamp(43 + (1.5 - camera.aspect) * 15, 43, 58); camera.updateProjectionMatrix();
      camK = THREE.MathUtils.clamp(1.18 / Math.sqrt(camera.aspect), .92, 1.42);
      if (W) fogFit();
    }
    new ResizeObserver(resize).observe(wrap);

    /* ---------- the camera: turn round Pip, tilt, zoom ---------- */
    const cam = { ...CAM0 };   // (a level's start may tilt it its own way: start.pitch; and open with a shot of its own instead of the swoop: W.ownIntro)
    const zoomK = () => Math.max(1, cam.dist / CAM0.dist);
    // the haze keeps its distance at every zoom, so zooming out shows more of the level, not more haze
    function fogFit() { if (!scene.fog) return; const z = zoomK(), m = LOOK.mood; scene.fog.near = m.near + cam.dist * camK * .6 * z; scene.fog.far = m.far * Math.max(1, z * .7); camera.near = .25; camera.far = Math.max(620, scene.fog.far * 1.5); camera.updateProjectionMatrix(); }
    function orbit(dYaw, dPitch) { handT = 1.6; if (W) W.openView = false; cam.yaw += dYaw; cam.pitch = THREE.MathUtils.clamp(cam.pitch + dPitch, PITCH[0], PITCH[1]); }
    function zoom(f) { cam.dist = THREE.MathUtils.clamp(cam.dist * f, DIST[0], DIST[1]); fogFit(); }
    function resetCam() { Object.assign(cam, CAM0); if (W) { cam.yaw = W.pip.rotation.y + Math.PI; VIEW.snap(W); } fogFit(); }
    // Follow: the camera swings round behind Pip as he runs, unless a finger has just turned it. Free: only you turn it.
    let camMode = 'follow', handT = 0; function setCamMode(m) { camMode = m === 'free' ? 'free' : 'follow'; }

    /* ---------- input ---------- */
    // the stick: x right, y forward, each -1..1; run when pushed past RUN_AT
    const stick = { x: 0, y: 0 }, RUN_AT = .78, DEAD = .14;
    function setStick(x, y) { stick.x = x; stick.y = y; }
    // keys: a direction tapped twice within 300 ms and held runs
    const dirKeys = { w: 'f', arrowup: 'f', s: 'b', arrowdown: 'b', a: 'l', arrowleft: 'l', d: 'r', arrowright: 'r' };
    let keyRun = false, lastTap = { dir: null, t: 0 };
    // canvas: one finger or the mouse drags the camera round; a quick tap walks there; two fingers pinch to zoom
    const ptrs = new Map(); let drag = null, pinch0 = 0;
    function groundAt(cx, cy) {
      const r = canvas.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1), camera);
      const hit = ray.intersectObjects(W.grounds)[0]; return hit ? hit.point.setY(0) : null;
    }
    canvas.addEventListener('pointerdown', e => {
      if (!running || W.intro < 1) return; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* a finger that is already gone */ } ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (ptrs.size === 1) drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, t: performance.now(), moved: false };
      else { drag = null; const [a, b] = [...ptrs.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); }
    });
    canvas.addEventListener('pointermove', e => {
      if (!ptrs.has(e.pointerId)) return; ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (ptrs.size === 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (pinch0 > 0 && d > 0) zoom(pinch0 / d); pinch0 = d; return; }
      if (!drag || drag.id !== e.pointerId) return;
      if (!drag.moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) > 8) drag.moved = true;
      if (drag.moved) { const s = 4 / Math.max(300, canvas.clientWidth); orbit(-(e.clientX - drag.x) * s, (e.clientY - drag.y) * s * .7); }
      drag.x = e.clientX; drag.y = e.clientY;
    });
    const up = e => {
      if (drag && drag.id === e.pointerId && !drag.moved && performance.now() - drag.t < 350 && W && W.intro >= 1) { const p = groundAt(e.clientX, e.clientY); if (p) { W.target = p; spawnMarker(p); } }
      ptrs.delete(e.pointerId); if (drag && drag.id === e.pointerId) drag = null; if (ptrs.size < 2) pinch0 = 0;
      if (!drag && ptrs.size === 1) { const [id, a] = [...ptrs][0]; drag = { id, x0: a.x, y0: a.y, x: a.x, y: a.y, t: 0, moved: true }; }   // one finger lifted out of a pinch: the other goes on turning the view
    };
    canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', e => { if (!running) return; e.preventDefault(); zoom(Math.exp(e.deltaY * .0012)); }, { passive: false });
    addEventListener('keydown', e => {
      if (!running) return; const k = e.key.toLowerCase();
      if (dirKeys[k] && !e.repeat) { const now = performance.now(); if (lastTap.dir === dirKeys[k] && now - lastTap.t < 300) keyRun = true; lastTap = { dir: dirKeys[k], t: now }; if (k.startsWith('arrow')) e.preventDefault(); }
      keys.add(k);
      // one press, one move: a held key does not repeat it
      if (!e.repeat) { if (k === 'j') attack(); if (k === ' ') jump(); if (k === 'k') roll(); if (k === 'l') dash(); if (k === 'e' || k === 'u') COMBAT.use(); if (k === 'r') COMBAT.cycle(); }
      if (k === ' ') e.preventDefault();
      if (k === '+' || k === '=') zoom(.85); if (k === '-' || k === '_') zoom(1 / .85);
    });
    addEventListener('keyup', e => { const k = e.key.toLowerCase(); if (running && (k === 'e' || k === 'u')) COMBAT.useEnd(); keys.delete(k); if (!Object.keys(dirKeys).some(k => keys.has(k))) keyRun = false; });
    // the page is left, or something covers it: every key and finger counts as let go
    function letGo() { keys.clear(); keyRun = false; drag = null; pinch0 = 0; ptrs.clear(); STICK.letGo(); setStick(0, 0); if (running && W) COMBAT.useEnd(); }
    addEventListener('blur', letGo); document.addEventListener('visibilitychange', () => { if (document.hidden) letGo(); });
    // what the stick or the keys ask for right now, turned to match the camera (forward is away from it):
    // a direction along the ground, and whether it is a walk or a run
    const want = { x: 0, z: 0, on: false, run: false };
    const busy = () => typeof HUD !== 'undefined' && HUD.busy() || typeof SKYRACE !== 'undefined' && SKYRACE.hold;   // someone is talking, or a parchment is open: Pip stands still
    function readWant() {
      if (busy()) { want.on = want.run = false; if (W) W.target = null; return want; }
      const kx = (keys.has('d') || keys.has('arrowright')) - (keys.has('a') || keys.has('arrowleft')), kf = (keys.has('w') || keys.has('arrowup')) - (keys.has('s') || keys.has('arrowdown'));
      let ix = stick.x, iy = stick.y, mag = Math.min(1, Math.hypot(ix, iy)), run = mag > RUN_AT;
      if (kx || kf) { const n = Math.hypot(kx, kf); ix = kx / n; iy = kf / n; mag = 1; run = keyRun || keys.has('shift'); }
      want.on = mag > DEAD; want.run = run; want.ix = ix; want.iy = iy;
      const yaw = typeof LADDER !== 'undefined' ? LADDER.yaw(cam.yaw, ix, iy, want.on) : cam.yaw;   // (just off a ladder the same thumb still means "on": shared/climb.js)
      if (want.on) { const sy = Math.sin(yaw), cy = Math.cos(yaw), x = ix * cy - iy * sy, z = -ix * sy - iy * cy, L = Math.hypot(x, z) || 1; want.x = x / L; want.z = z / L; }
      return want;
    }
    /* ---------- the three moves: Jump, Roll, Attack ----------
       begin() starts a move if Pip can do it this instant, and says whether he did. Moves chain: each one
       may start from standing, walking or running, and may cut the END of another short:
         a roll, from 0.36 s in      -> Jump (he keeps the roll's speed)
         an attack, once it has hit  -> Roll or Jump (to get away)
         a landing                   -> anything
       A victory wave cannot be cut short, and a hurt flinch only after its first third of a second. */
    function begin(what) {
      if (!W || W.intro < 1 || W.pop || W.respawn !== undefined || W.airAtk) return false;
      if (W.climb) return LADDER.press(W, what);                                    // on a ladder (shared/climb.js)
      const pip = W.pip, u = pip.userData, act = u.act, at = u.actT, w = readWant();
      const rollEnd = act === 'roll' && at >= ROLL_OUT, hitDone = COMBAT.swingDone() || (act === 'hurt' && at > .32), hop = !!COMBAT.SOFT[act];
      if (what === 'jump') {
        if (act && !hop && !rollEnd && !hitDone) return false;
        if (!W.air || W.coyote > 0) { W.vy = JUMP_V; W.airJumps = 1; W.sprung = false; W.takeY = W.py; W.flip = undefined; }   // off the ground (or just off a ledge)
        else if (W.airJumps > 0) { W.airJumps--; W.vy = Math.max(W.vy, AIR_V); W.flip = 0; }                 // the one extra jump in the air, with a flip
        else return false;
        W.air = true; W.coyote = 0; W.airT = 0; MODELS.pipPlay(pip, 'jump'); SND('jump'); return true;
      }
      if (what === 'dash' || what === 'dashAttack') {
        // a burst of speed the way the stick points (or the way he faces), on the ground or once in the air.
        // It may start from anything a jump may start from, and from an attack that has just begun (that is the dash attack).
        const atkStart = what === 'dashAttack' && (!!W.atk || W.dashT > 0);   // the dash attack: out of an attack just begun, or out of a dash already going
        // the sky dash (Christopher: an old glitch he wants kept, as the way to special spots): once Pip has dashed in the
        // air, pressing Dash again and again keeps him flying level, for as long as the presses keep coming. Attack is not
        // part of it: in the air it is the dive, or the dash attack during a dash.
        const sky = what === 'dash' && W.air && W.airDash <= 0 && W.skyT < SKY;
        if (sky && W.dashT > .08) return false;                                     // a little early: the press is remembered and follows on without a dip
        if (W.dashCd > 0 && !atkStart && !sky) return false;
        if (act && !hop && !rollEnd && !hitDone && !atkStart && !sky) return false;
        if (W.air && W.airDash <= 0 && !atkStart && !sky) return false;
        if (w.on) pip.rotation.y = Math.atan2(w.x, w.z);
        const sp = what === 'dashAttack' ? DASH_V * 1.1 : DASH_V;
        W.vel.set(Math.sin(pip.rotation.y) * sp, 0, Math.cos(pip.rotation.y) * sp);
        W.dashT = DASH_T; W.dashCd = DASH_CD; W.target = null; W.flip = undefined;
        if (W.air) { W.airDash--; W.vy = 0; W.skyT = 0; W.skyN = (W.skyN || 0) + 1; }                             // in the air it goes level, no drop, no rise
        if (sky) FX.ring(pip.position.x, W.py + .7, pip.position.z, { r0: .25, r1: 1.15, life: .28, color: 0xcff6ff, w: .22 });
        W.dashAtk = what === 'dashAttack'; W.dashId++;
        W.hitAt = undefined;
        if (W.dashAtk) { COMBAT.dashPose(); SND('swing'); }
        else { COMBAT.dodged('dash'); if (act !== 'jump') u.act = null; }
        return true;
      }
      if (what === 'roll') {
        if (W.air || (act && !hop && !hitDone)) return false;                       // no roll in the air
        if (w.on) pip.rotation.y = Math.atan2(w.x, w.z);                            // roll the way the stick points, else the way he faces
        W.rollV = THREE.MathUtils.clamp(Math.hypot(W.vel.x, W.vel.z), ROLL_V, RUN); // out of a run the roll keeps the run's speed
        COMBAT.dodged('roll'); W.hitAt = undefined; MODELS.pipPlay(pip, 'roll'); SND('roll'); return true;
      }
      return false;
    }
    // a button pressed a moment too early is remembered for a short time and done as soon as Pip can
    let wish = null;
    function press(what) { wish = begin(what) ? null : { what, t: what === 'jump' ? BUFFER : .18 }; }
    const attack = () => COMBAT.attack();   // the combo, the dash attack and the dive (shared/combat.js)
    const roll = () => press('roll'), jump = () => press('jump'), dash = () => press('dash');
    const hud = () => onHud?.({ hearts: W.hearts, maxHearts: S.maxHearts || 3, coins: W.coins, found: W.found.slice() });
    const say = (m, who) => onMsg?.(m, who);   // who: the speaker's name, shown above the line (lines never start with it)
    // sounds (shared/sound.js): a moment by name from audio/sounds.json; nothing happens on a page without sound
    const SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
    /* walls: a square is solid if it holds a wall that is still standing */
    /* a square blocks the way if a wall still stands on it, if it is water, or if its ground is higher
       than the feet can climb. Water only blocks on the ground: in the air (`over`) Pip may cross it. */
    const solidAt = (x, z, feet, reach, over) => { const r = W.walls[z]; if (!r) return true; const c = r[x]; if (c === undefined || c === '#' || c === '-' || c === 'x') return true;
      if (!over && (W.wetCell ? W.wetCell(x, z) : W.isWater(x, z))) return true; return feet !== undefined && W.surfAt(x, z) > feet + reach; };
    function pushOut(p, rad, feet, reach, over) {
      const cx = Math.floor(p.x), cz = Math.floor(p.z);
      // coming down onto a slope: the drawn ground under him may be lower than its square's own height. He is over it, not in it
      const lid = over && feet !== undefined && W.surfAt(p.x, p.z) <= feet + reach ? W.surfAt(cx, cz) + .01 : -1e9;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const x = cx + i, z = cz + j; if (lid > -1e8 && lid < 90 && W.surfAt(x, z) <= lid && W.walls[z]?.[x] === '.') continue; if (x < 0 || z < 0 || x >= W.size[0] || z >= W.size[1] || !solidAt(x, z, feet, reach, over)) continue;
        const nx = THREE.MathUtils.clamp(p.x, x, x + 1), nz = THREE.MathUtils.clamp(p.z, z, z + 1), dx = p.x - nx, dz = p.z - nz, dd = Math.hypot(dx, dz);
        if (dd < rad) { if (dd > 1e-5) { p.x = nx + dx / dd * rad; p.z = nz + dz / dd * rad; }
          else { // his middle is inside a solid square (a ferry has just left it, or it closed on him): out by the nearest open side, never through what is behind
            let b = 9, bx = 0, bz = 0; for (const [ax, az, e] of [[-1, 0, p.x - x], [1, 0, x + 1 - p.x], [0, -1, p.z - z], [0, 1, z + 1 - p.z]]) if (e < b && !solidAt(x + ax, z + az, feet, reach, over)) { b = e; bx = ax; bz = az; }
            if (b < 9) { if (bx) p.x = bx < 0 ? x - rad : x + 1 + rad; else p.z = bz < 0 ? z - rad : z + 1 + rad; } } }
      }
    }
    /* ---------- the safe return ----------
       W.lastSafe is the last spot Pip was on good ground for a quarter of a second: on his feet (standing,
       walking or running), not in the air or mid-roll, not on water, not on something that is moving (a
       lift), not at the very brink of a drop or of water, and not where the level's own W.trapAt(x, z)
       says "no way back to the path from here".
       popBack() blinks the screen and puts him there: no lost heart. A few older spots are kept too, in case
       the newest has moved away since (he stood on a lift) or is no good any more. */
    const veil = document.createElement('div');   // the blink: a cream sheet over the view, clear except during a pop back
    veil.style.cssText = 'position:absolute;inset:0;background:#fff8ee;opacity:0;pointer-events:none;z-index:1';
    wrap?.append(veil);
    // water under a point. A hand-made level can answer for the exact point (W.wetAt), so a moving floor over water
    // (a ferry) counts as dry only where it really is; whole squares (W.wetCell) are what blocks walking.
    const wetAt = (x, z) => W.wetAt ? W.wetAt(x, z) : W.isWater(Math.floor(x), Math.floor(z));
    const goodSpot = s => s && !wetAt(s.x, s.z) && !W.onMover?.(s.x, s.z) && !W.trapAt?.(s.x, s.z) && Math.abs(W.surfAt(s.x, s.z) - s.y) < .1;
    function safeSpot() { for (const s of [W.lastSafe, ...W.safeLog.slice().reverse()]) if (goodSpot(s)) return s; const st = { x: W.start.x, y: W.surfAt(W.start.x, W.start.z), z: W.start.z }; return goodSpot(st) ? st : null; }
    // puts him down somewhere else in the level, camera behind him, looking `face` way: an arrival by road, or back where he left off.
    // False, and nothing moves, if he could not stand there (water, a wall, a tree, no way back to the path)
    function placeAt(x, z, face = W.pip.rotation.y, h) {   // h: the height he stood at, where floors lie over each other
      if (!(x > .5 && z > .5 && x < W.size[0] - .5 && z < W.size[1] - .5)) return false; const was = [W.py, W.air]; if (h !== undefined) { W.py = h; W.air = false; W.layers?.(W); } const y = W.surfAt(x, z);
      if (h !== undefined && Math.abs(y - h) > 1 || y > 90 || wetAt(x, z) || solidAt(Math.floor(x), Math.floor(z)) || W.onMover?.(x, z) || W.trapAt?.(x, z) || W.solids.some(([a, b, r]) => Math.hypot(a - x, b - z) < r + .3)) { [W.py, W.air] = was; return false; }
      if (W.ownIntro) { W.ownIntro = false; W.opening = W.shotCam = null; document.body.classList.remove('card'); }   // the opening shot is for the start only
      const p = W.pip; p.position.set(x, y, z); p.rotation.y = face; W.py = y; W.vy = 0; W.air = false; W.vel.set(0, 0, 0); W.target = W.knock = null; W.camPos.set(x, y, z); W.lead?.set(0, 0, 0); VIEW.snap(W); W.exitCool = 2.5; cam.yaw = face + Math.PI; W.lastSafe = { x, y, z }; W.safeLog.length = 0; return true;
    }
    const POP_SAY = { water: 'Splash! Pip hops back onto dry land.', trap: 'No way out down there. Back to the path.', blank: 'Nothing is drawn there yet. Back to the bank.', fall: 'A long way down! Back to the path.', faint: 'Pip comes round, good as new. Nothing lost!' };
    function popBack(why = 'trap') {
      if (!W || W.pop) return false; const to = safeSpot(); if (!to) return false;
      W.pop = { t: 0, to: { x: to.x, y: to.y, z: to.z }, why, moved: false }; W.target = null; W.knock = null; wish = null; if (why === 'water') SND('splash');
      if (!W.told[why]) { W.told[why] = true; say(POP_SAY[why]); }   // explained once per room, then it is only the blink
      return true;
    }
    const NAMES = PIECES.ITEMS;
    const folkView = new THREE.Frustum(), folkBall = new THREE.Sphere(new V3(), 2.6), tmpM = new THREE.Matrix4();
    let folkBudget = 32, folkUsed = 0; const DRAW_CAP = 76;
    const FOLK_FAR = 140, FOLK_DRAWS = 32;   // creatures and folk farther than this from the camera are not drawn (a few pixels by then), nor more than 32 draws of them, nearest first (each is up to 17)
    // who is drawn: decided as each picture is drawn (see step). The list is kept and only re-measured, so nothing is thrown away each picture
    const drawList = [], hid = []; let drawN = 0; const put = m => { const e = drawList[drawN] ||= { m: null, d: 0 }; e.m = m; drawN++; };
    scene.onBeforeRender = (r, sc, cam) => { if (!W) return; const far = Math.min(sc.fog ? sc.fog.far + 4 : 1e9, FOLK_FAR); let used = 0; drawN = 0;
      cam.updateMatrixWorld(); folkView.setFromProjectionMatrix(tmpM.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
      for (const f of W.foes) if (f.m.visible) put(f.m); for (const n of W.npcs || []) put(n.m); for (const m of W.cull || []) if (m.visible && m.parent) put(m); for (const c of W.chests) if (c.m.visible && !c.m.userData.hinge) put(c.m); for (const k of W.cracks) if (k.m.parent && k.m.userData.play) put(k.m);
      for (let i = 0; i < drawN; i++) drawList[i].d = cam.position.distanceTo(drawList[i].m.position);
      for (let i = 1; i < drawN; i++) { const e = drawList[i]; let j = i - 1; while (j >= 0 && drawList[j].d > e.d) { drawList[j + 1] = drawList[j]; j--; } drawList[j + 1] = e; }   // nearest first (it is nearly in order from the last picture)
      for (let i = 0; i < drawN; i++) { const { m, d } = drawList[i], u = m.userData; if (u.draws === undefined) { let k = 0; m.traverse(o => { if (o.isMesh) k++; }); u.draws = k; }
        folkBall.center.copy(m.position).y += 1.2; const on = d < far && folkView.intersectsSphere(folkBall) && (u.must || used + u.draws <= folkBudget); if (on) used += u.draws;
        u.seen = on; if (!on) for (const c of m.children) if (c.visible) { c.visible = false; hid.push(c); } }   // hidden for this one picture only: a part the level itself has hidden stays hidden
      folkUsed = used; };
    // the folk get what the rest of the picture leaves under the draw budget (measured on the last picture), at most FOLK_DRAWS
    scene.onAfterRender = r => { for (const c of hid) c.visible = true; hid.length = 0; folkBudget = THREE.MathUtils.clamp(DRAW_CAP - (r.info.render.calls - folkUsed), 0, FOLK_DRAWS); };
    const hurt = from => COMBAT.hurt(from);
    function give(k) {
      const n = { coin: 1, coins: 5, coins10: 10, coins25: 25 }[k];
      if (n) { W.coins += n; if (k === 'coin') SND('coin'); else { if (typeof HUD === 'undefined') say(n + ' coins!'); SND('find', { k }); } }
      else if (k === 'heart') {                                                  // one heart back; with every heart full it is worth coins instead
        if (W.hearts < S.maxHearts) W.hearts++; else W.coins += 5;
        SND('heart'); }
      else if (k === 'heart_container' && S.maxHearts >= 8) { W.coins += 50; W.hearts = S.maxHearts; SND('find', { k: 'coins25' }); say('Every heart already! 50 coins instead.'); }
      else if (k === 'heart_container') { W.maxHearts = Math.min(8, S.maxHearts + 1); W.hearts = S.maxHearts; SND('find', { k: 'heart' }); say('One more heart, for good!'); }
      else { SND('find', { k }); W.found.push(k); if (typeof HUD !== 'undefined') HUD.found(k, NAMES[k] || k); else say('Found the ' + (NAMES[k] || k) + '!'); MODELS.pipPlay(W.pip, 'victory'); if (typeof J !== 'undefined') J.item(k); }   // the journey remembers key items
      hud();
    }
    // a cracked wall or boulder takes `n` blows (the sword 1, a dive 2, the Ember Acorn 3) and breaks at three
    function crackHit(k, n) {
      if (!k.m.parent || k.crumble !== undefined) return; k.hits += n; k.shake = .25; SND(k.hits >= 3 ? 'wall_break' : 'clink');
      const x = k.cx ?? k.x + .5, z = k.cz ?? k.z + .5, y = W.surfAt(pipAt(x, W.size[0]), pipAt(z, W.size[1])), y0 = Math.abs(y - W.py) < 3 ? y : W.py;
      FX.burst('dust', x, y0 + .8, z, { n: 3 + 2 * n, power: 1.5, color: 0xcfc8ba }); FX.shake(k.hits >= 3 ? .2 : .06);
      if (k.hits < 3) return;
      k.crumble = k.m.userData.play ? 1.6 : .4; for (const [x, z] of k.cells || [[k.x, k.z]]) W.walls[z][x] = '.'; W.done.cracks.push(W.cracks.indexOf(k)); k.m.userData.play?.('break'); FX.burst('poof', x, y0 + .8, z, { n: 12, power: 1.4 });
      if (!W.saidSecret) { W.saidSecret = true; say(k.m.userData.play ? 'The cracked boulder breaks apart. Something was behind it!' : 'The cracked wall broke. A secret way!'); }
    }
    const pipAt = (v, m) => THREE.MathUtils.clamp(v, .1, m - .1);
    function spawnMarker(p) {
      if (!marker) { const b = new MODELS.B(1); b.add(new THREE.RingGeometry(.25, .4, 6), 0xffe27a, { rot: [-Math.PI / 2, 0, 0], vary: 0 }); marker = b.mesh(new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); }
      marker.position.copy(p).setY(.06); marker.userData.t = 0; W.group.add(marker);
    }

    function openChest(c) { if (c.opened) return; c.opened = true; if (c.flag) J.set(c.flag); else { W.done.chests.push(W.chests.indexOf(c)); if (typeof J !== 'undefined' && W.journey) J.chest(W.journey, W.chests.indexOf(c)); } if (!c.m.userData.hinge) c.m.userData.play?.('open'); SND('chest_open'); give(c.holds); }
    /* What the one context button offers right now (shared/hud.js shows it): the nearest person to talk to, sign to read,
       chest to open, or thing a swing works. Pressing it turns Pip to it. Nothing while he is in the air or being chased. */
    const faceTo = (x, z) => { W.pip.rotation.y = Math.atan2(x - W.pip.position.x, z - W.pip.position.z); W.vel.set(0, 0, 0); W.target = null; };
    function nearby() {
      if (W.air || W.climb || W.pop || W.leaving || W.intro < 1 || W.respawn !== undefined || W.dashT > 0) return null;
      if (typeof SKYRACE !== 'undefined' && SKYRACE.on) return null;
      const p = W.pip.position; let best = null, bd = 9;
      const fx = Math.sin(W.pip.rotation.y), fz = Math.cos(W.pip.rotation.y);   // (with two things close by, the one he looks at wins)
      const near = (d, y, label, x, z, act, icon) => { d += .9 - .9 * ((x - p.x) * fx + (z - p.z) * fz) / (Math.hypot(x - p.x, z - p.z) || 1); if (d < bd && Math.abs(y - W.py) < 2) { bd = d; best = { label, icon, act: () => { faceTo(x, z); act(); } }; } };
      for (const n of W.npcs || []) { const q = n.m.position, d = Math.hypot(p.x - q.x, p.z - q.z);
        if (n.m.visible && d < (n.talk || 2.8) && !n.moving && !n.ferry?.mv.rider) { const st = linesOf(n); if (n.shop && n.told === st.key && typeof SHOP !== 'undefined') near(d, q.y, 'Shop', q.x, q.z, () => SHOP.open(n)); else if (st.lines.length) near(d, q.y, 'Talk', q.x, q.z, () => talkTo(n)); } }
      for (const sg of W.signs) { const d = Math.hypot(p.x - sg.x, p.z - sg.z); if (d < 1.9) near(d, W.surfAt(sg.x, sg.z), 'Read', sg.x, sg.z, () => readSign(sg)); }
      for (const c of W.chests) { const q = c.m.position, d = Math.hypot(p.x - q.x, p.z - q.z); if (c.m.visible && !c.opened && d < 1.9) near(d, q.y, 'Open', q.x, q.z, () => openChest(c)); }
      for (const h of W.hits || []) { const d = Math.hypot(p.x - h.x, p.z - h.z); if (!h.off && d < (h.r || 1.9)) near(d, h.y ?? W.py, h.label || 'Use', h.x, h.z, () => h.hit({ say, give, W }), h.icon); }
      return best;
    }
    const linesOf = n => n.when && typeof J !== 'undefined' ? J.linesFor(n) : { key: 'first', lines: n.lines || [] };
    // a talk: every line for now, one after another in the talking box; the first one said is `met`, and the gift comes after the last
    function talkTo(n) {
      const st = linesOf(n), u2 = n.m.userData; n.said = clockT;
      HUD.talk({ name: n.name, id: n.id, npc: n, lines: st.lines,
        line: k => { SND('sign', { gain: .8 }); if (k === 0 && n.id && typeof J !== 'undefined') J.met(n.id);
          const act = k === 0 && n.hello && !n.waved ? n.hello : n.talkAct === undefined ? 'talk' : n.talkAct; if (k === 0) n.waved = true; if (act) u2.play?.(act); },
        done: () => { if (n.gives && st.key === 'first' && !(typeof J !== 'undefined' && J.has('item.' + n.gives))) give(n.gives); n.told = linesOf(n).key; } });
    }
    function readSign(sg) { sg.said = clockT; const lines = sg.when && typeof J !== 'undefined' ? J.linesFor(sg).lines : [sg.text]; if (!lines[0]) return; SND('sign'); HUD.talk({ sign: true, name: '', lines }); }

    /* ---------- the loop ---------- */
    function segDist(p, a, b) { const ab = tmpV.subVectors(b, a); const t = THREE.MathUtils.clamp(new V3().subVectors(p, a).dot(ab) / ab.lengthSq(), 0, 1); return p.distanceTo(a.clone().addScaledVector(ab, t)); }
    const turnTo = (o, v, k) => { const want = Math.atan2(v.x, v.z); o.rotation.y += Math.atan2(Math.sin(want - o.rotation.y), Math.cos(want - o.rotation.y)) * k; };
    // moves a speed toward the wanted speed by at most `by`, in a straight line: this is the short ease in and out
    function ease(v, x, z, by) { const ex = x - v.x, ez = z - v.z, L = Math.hypot(ex, ez); if (L <= by) { v.x = x; v.z = z; } else { v.x += ex / L * by; v.z += ez / L * by; } }
    function step(dt, t) {
      const pip = W.pip, u = pip.userData, vel = W.vel, [rw, rd] = W.size;
      if (wish && (begin(wish.what) || (wish.t -= dt) <= 0)) wish = null;      // try the remembered button press again
      COMBAT.before(dt);                                                         // presses, the swing's clock, the dive, the glide and the shield
      const act = u.act, at = u.actT, soft = !!COMBAT.SOFT[act], swung = COMBAT.swingDone();
      const fwdV = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
      if (act && act !== 'roll' && !soft) W.target = null;
      // where Pip is asked to go: the stick or the keys first, else the tapped spot. (dx, dz) is the way, sp the speed.
      const w = readWant(), held = typeof LADDER !== 'undefined' && LADDER.step(dt, W, w, cam, camMode === 'follow' && !handT && !drag); let dx = 0, dz = 0, sp = 0;   // held: he is on a ladder, and shared/climb.js moves him
      if (held) W.target = null; else if (w.on) { W.target = null; dx = w.x; dz = w.z; sp = w.run ? RUN : WALK; }
      else if (W.target) {
        const tx = W.target.x - pip.position.x, tz = W.target.z - pip.position.z, L = Math.hypot(tx, tz);
        if (L > .15) { dx = tx / L; dz = tz / L; sp = Math.min(WALK, L * 10); } else W.target = null;
      }
      // he is free to steer when no move is playing, during a jump, and once an attack has hit
      const free = !W.airAtk && (!act || soft || swung);
      if (W.blocking) sp = Math.min(sp, WALK * .5); else if (W.gliding && sp) sp = RUN;
      W.dashCd = Math.max(0, W.dashCd - dt); if (W.dashT <= 0 || !W.air) W.skyT += dt;
      if (W.dashT > 0) {
        // a dash goes straight at full speed; when it ends he carries on at a run if the stick is held, else he slows as usual
        W.dashT -= dt; if (W.air) W.vy = 0;
        if (W.dashT <= 0) { W.dashT = 0; W.dashAtk = false; const s = Math.hypot(vel.x, vel.z), k = (sp ? RUN : WALK) / (s || 1); vel.multiplyScalar(Math.min(1, k)); }
      }
      if (W.pop || W.respawn !== undefined || W.climb) vel.set(0, 0, 0);
      else if (held) { /* just off the ladder */ }
      else if (W.dashT > 0) { /* dashing: speed is held */ }
      else if (act === 'roll') vel.copy(fwdV).multiplyScalar(W.rollV);                                   // a roll goes straight, at the speed it started with
      else if (W.air) { if (sp && free) { ease(vel, dx * sp, dz * sp, (W.gliding || W.sprung ? 18 : AIR_ACCEL) * dt); turnTo(pip, tmpV.set(dx, 0, dz), Math.min(1, dt * 8)); } }   // in the air he keeps his speed; the stick only nudges it
      else if (sp && free) {
        ease(vel, dx * sp, dz * sp, (vel.x * dx + vel.z * dz < 0 ? TURN : ACCEL) * dt); turnTo(pip, tmpV.set(dx, 0, dz), Math.min(1, dt * 14));
        if (W.atk && swung) u.actT += dt * 2;                                                           // walking away after a hit hurries the rest of the swing
      }
      else ease(vel, 0, 0, (W.atk || act === 'attack' ? LUNGE_BRAKE : BRAKE) * dt);                                // no push on the stick: stop (an attack's lunge slides a little)
      W.ouch = Math.max(0, W.ouch - dt);
      if (W.respawn !== undefined) COMBAT.faint(dt);
      // (ax, az) is where he would get to this frame with nothing in the way: his own speed, plus any knock back
      const x0 = pip.position.x, z0 = pip.position.z, ax = x0 + (vel.x + (W.knock ? W.knock.x : 0)) * dt, az = z0 + (vel.z + (W.knock ? W.knock.z : 0)) * dt;
      if (W.knock) { W.knock.multiplyScalar(Math.max(0, 1 - dt * 7)); if (W.knock.length() < .1) W.knock = null; }
      // on the ground he steps up 0.55 m. In the air he gets onto a ledge once his feet have nearly cleared it (LIP);
      // while he is still above where he took off he also gets onto the small steps he could have walked up from there.
      const reach = !W.air ? .75 : W.py >= W.takeY - .01 ? Math.max(LIP, W.takeY + .55 - W.py) : LIP;
      // he goes there in hops of a quarter of a metre at most, each one checked against trees, chests and walls,
      // so that even on a slow frame a fast run or roll cannot slip through a wall
      const hops = W.pop || held ? 0 : Math.max(1, Math.ceil(Math.hypot(ax - x0, az - z0) / .25));   // (during a pop back he is held still)
      for (let h = 0; h < hops; h++) {
        pip.position.x += (ax - x0) / hops; pip.position.z += (az - z0) / hops;
        for (const [x, z, r] of W.solids) { const dx = pip.position.x - x, dz = pip.position.z - z, dd = Math.hypot(dx, dz), R = r + .35; if (dd < R && dd > 0 && !(W.air && W.py > W.surfAt(x, z) + 13)) { pip.position.x = x + dx / dd * R; pip.position.z = z + dz / dd * R; } }
        for (const c of W.chests) if (c.m.visible && W.py < c.m.position.y + 6) { const dx = pip.position.x - c.m.position.x, dz = pip.position.z - c.m.position.z, dd = Math.hypot(dx, dz); if (dd < .95 && dd > 0) { pip.position.x = c.m.position.x + dx / dd * .95; pip.position.z = c.m.position.z + dz / dd * .95; } }
        pushOut(pip.position, .35, W.py, reach, W.air);
        pip.position.x = THREE.MathUtils.clamp(pip.position.x, .4, rw - .4); pip.position.z = THREE.MathUtils.clamp(pip.position.z, .4, rd - .4);
      }
      // whatever he ran into takes that part of his speed away, so he does not keep "running" inside a wall
      if (dt > 0 && hops) { const cx = (pip.position.x - ax) / dt, cz = (pip.position.z - az) / dt; if (cx || cz) { const s0 = Math.hypot(vel.x, vel.z); vel.x += cx; vel.z += cz; const s1 = Math.hypot(vel.x, vel.z); if (s1 > s0) vel.multiplyScalar(s0 / s1); } }
      // up and down: steps are walked, ledges are fallen off, jumps rise and fall, bounce mushrooms throw Pip high
      const g0 = W.surfAt(pip.position.x, pip.position.z);
      if (W.pop) {
        // the pop back: the view blinks to cream, Pip is moved while nothing can be seen, the view clears again
        // (the ground is asked for first: until he is moved, a level with walkways answers for the height he is going to, after that for the one he fell to)
        const P = W.pop; P.t += dt; if (P.why === 'water' && !P.moved) W.py -= dt * 1.6;                 // he sinks a little into the water first
        if (!P.moved && P.t >= POP_T / 2) { const top = W.surfAt(P.to.x, P.to.z); P.moved = true; pip.position.set(P.to.x, 0, P.to.z); W.py = top; W.air = W.sprung = false; W.vy = 0; W.airJumps = 1; W.flip = undefined; W.safeT = 0; u.act = null; W.camPos.set(P.to.x, W.py, P.to.z); W.lead?.set(0, 0, 0); VIEW.snap(W); }
        veil.style.opacity = Math.max(0, 1 - Math.abs(P.t - POP_T / 2) / (POP_T / 2)).toFixed(2);
        if (P.t >= POP_T) { W.pop = null; veil.style.opacity = 0; }
      }
      else if (held) { /* on a ladder: neither falling nor standing */ }
      else if (W.air) {
        W.coyote = Math.max(0, W.coyote - dt); W.airT += dt;
        const g = W.dashT > 0 ? 0 : GRAV;                                                                // an air dash goes level
        W.py += W.vy * dt - .5 * g * dt * dt; W.vy -= g * dt;                                            // the same jump height at any frame rate
        COMBAT.stomp();                                                                                  // coming down onto a foe's back bounces him up off it
        if (W.py <= g0) { W.py = g0; if (W.vy <= 0) { SND('land', { vy: W.vy }); W.air = W.sprung = false; W.skyN = 0; W.vy = 0; W.airJumps = 1; W.airDash = 1; W.flip = undefined; if (u.act === 'jump') u.actT = Math.max(u.actT, .65); } }   // touched down (lifts included: g0 is where the lift is now)
        else if (!u.act && W.airT > .2) MODELS.pipPlay(pip, 'jump');                                     // a long drop uses the jump's falling pose
        if (W.lastSafe && W.py < Math.min(W.lastSafe.y, W.glideY ?? 1e9) - FALL_OUT) popBack('fall');   // (a glide is no fall)
      }
      else if (g0 < W.py - .6) { W.air = true; W.vy = 0; W.coyote = COYOTE; W.airT = 0; W.takeY = W.py; }   // walked off a ledge: Jump still works for a moment
      else W.py += (g0 - W.py) * Math.min(1, dt * 14);
      for (const b of W.bounces) {
        b.t = Math.max(0, b.t - dt); const sq = b.m.userData.squash; if (sq) sq.scale.y = 1 - Math.sin(Math.min(1, b.t / .3) * Math.PI) * .35;
        // a bounce mushroom throws him as high as before; that throw uses up the extra jump, so a mushroom never reaches higher than it did
        // (one the player drew has a throw of its own, b.v, and he steers better on the way: W.sprung)
        if (!W.air && !held && !W.airAtk && !W.pop && Math.hypot(pip.position.x - b.x, pip.position.z - b.z) < (b.r || .75) && Math.abs(W.py - b.y) < .4) { W.air = true; W.vy = b.v || 11.5; W.sprung = !!b.v; W.coyote = 0; W.airJumps = 0; W.airT = 0; W.takeY = W.py; b.t = .3; SND('bounce'); if (W.lastMoving && Math.hypot(vel.x, vel.z) < 3.2) vel.copy(fwdV).multiplyScalar(3.2); W.target = null; MODELS.pipPlay(pip, 'jump'); }
      }
      // touching down on water, or where the level says there is no way out, sends him back
      if (!W.air && !held && !W.pop) { if (wetAt(pip.position.x, pip.position.z)) popBack(W.blankAt?.(pip.position.x, pip.position.z) ? 'blank' : 'water'); else if (W.trapAt?.(pip.position.x, pip.position.z)) popBack('trap'); }
      // remember where he is once he has been on good, still ground for a quarter of a second
      { const gx = Math.floor(pip.position.x), gz = Math.floor(pip.position.z), key = gx + gz * 4096, gs = W.surfAt(gx, gz), lifted = key === W.gKey && Math.abs(gs - W.gLast) > 1e-4; W.gKey = key; W.gLast = gs;
        // (and not at the very brink: a third of a metre every way must also be dry ground with no drop)
        const px = pip.position.x, pz = pip.position.z, firm = (x, z) => !wetAt(x, z) && !W.trapAt?.(x, z) && W.surfAt(x, z) > g0 - .6;
        const good = !W.air && !held && !W.pop && !W.knock && !lifted && act !== 'roll' && act !== 'hurt' && W.respawn === undefined && Math.abs(g0 - W.py) < .08 && !W.onMover?.(px, pz) && firm(px, pz) && firm(px + .3, pz) && firm(px - .3, pz) && firm(px, pz + .3) && firm(px, pz - .3);
        W.safeT = good ? W.safeT + dt : 0;
        if (W.safeT >= SAFE_T) { const s = W.lastSafe ||= {}; s.x = pip.position.x; s.y = g0; s.z = pip.position.z;
          const o = W.safeLog[W.safeLog.length - 1]; if (!o || Math.hypot(o.x - s.x, o.z - s.z) > 2) { W.safeLog.push({ x: s.x, y: s.y, z: s.z }); if (W.safeLog.length > 8) W.safeLog.shift(); } } }
      const spd = Math.hypot(vel.x, vel.z), moving = !W.pop && !held && (spd > .5 || (sp > 0 && free && act !== 'roll'));
      W.running = spd > WALK + .5;
      pip.position.y = W.py;
      W.shadow.position.set(pip.position.x, g0 + .04, pip.position.z); W.shadow.scale.setScalar(THREE.MathUtils.clamp(1 - (W.py - g0) / 8, .5, 1));   // smaller the higher he is
      if (typeof HUD === 'undefined') for (const sg of W.signs) if (t - sg.said > 8 && Math.hypot(pip.position.x - sg.x, pip.position.z - sg.z) < 1.8) { sg.said = t; const tx = sg.when && typeof J !== 'undefined' ? J.linesFor(sg).lines[0] : sg.text; if (tx) { say('The sign says: “' + tx + '”'); SND('sign'); } }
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
          // a hand-made level in the game: the game (levels/game.js) knows where this road goes; it answers true if Pip goes
          if (!t && !WORLDF && onLeave) { const r = onLeave(e.side, W.id);
            if (r === true) { W.leaving = true; W.target = null; break; }
            if (typeof r === 'string') { say(r); W.exitCool = 2; W.target = null; W.knock = new V3(-WORLD.STEP[e.side][0], 0, -WORLD.STEP[e.side][1]).multiplyScalar(3); break; } }
          if (!t) { say(WORLDF ? 'The map ends here. Draw a room beyond it on the world map.' : 'This path leads off the map.'); W.exitCool = 2; W.target = null; W.knock = new V3(-WORLD.STEP[e.side][0], 0, -WORLD.STEP[e.side][1]).multiplyScalar(3); }
          else { W.leaving = true; W.target = null; const name = WORLD.byId(WORLDF, t.to).room.name; onTravel?.(name); setTimeout(() => { if (running) enter(t.to, t.arrive, false); }, 380); }
          break;
        }
      }
      // places that do something when Pip steps there: a survey pin, the teacher's clue, a toast on a sleeping hill
      for (const zn of W.zones || []) { const inside = !zn.off && Math.hypot(pip.position.x - zn.x, pip.position.z - zn.z) < (zn.r || 1.5) && Math.abs((zn.y ?? W.py) - W.py) < (zn.dy || 1.6);
        if (inside && !zn.in) zn.enter?.({ say, give, W }); else if (!inside && zn.in) zn.leave?.({ say, give, W }); zn.in = inside; }
      // treasure: hidden things appear when Pip comes close; walking over a coin or a findable picks it up
      for (const it of W.items) {
        if (it.got) continue; const d = Math.hypot(pip.position.x - it.m.position.x, pip.position.z - it.m.position.z);
        if (it.hidden && !it.m.visible && d < 2.6) { it.m.visible = true; it.pop = 0; say('Something was hidden here!'); SND('sign'); }
        if (it.pop !== undefined) { it.pop = Math.min(1, it.pop + dt * 3); it.m.scale.setScalar(sm(it.pop)); if (it.pop >= 1) it.pop = undefined; }
        it.m.rotation.y += dt * 2.2; it.m.position.y = it.m.userData.y0 + Math.sin(t * 3 + it.m.position.x) * .06;
        if (it.m.visible && d < .9 && Math.abs(it.m.userData.y0 - W.py) < (it.sky ? 2.6 : 6.5)) { it.got = true; it.m.visible = false; if (!it.sky) W.done.items.push(W.items.indexOf(it)); give(it.k); }
      }
      if (typeof GLIDE !== 'undefined') GLIDE.tick(dt, W); if (typeof DRAW !== 'undefined') DRAW.tick(dt, W, cam);
      if (typeof SKYRACE !== 'undefined') SKYRACE.tick(dt, W);
      for (const c of W.chests) {
        const d = Math.hypot(pip.position.x - c.m.position.x, pip.position.z - c.m.position.z);
        if (c.hidden && !c.m.visible && d < 2.6) { c.m.visible = true; say('A hidden chest!'); SND('sign'); }
        if (!c.m.userData.hinge) { if (c.m.visible) c.m.userData.anim?.(c.m, t, false, dt); }   // the real chest (makeTreasureChest) opens itself
        else if (c.opened && c.open < 1) { c.open = Math.min(1, c.open + dt * 2.5); c.m.userData.hinge.rotation.x = -1.9 * sm(c.open); c.m.userData.glow.visible = c.open < 1; c.m.userData.glow.scale.setScalar(1 + c.open); }
      }
      // spike traps: down for a while, a little shake, then up for one second
      for (const tr of W.traps) {
        const ph = (t + tr.phase) % 3, want = ph > 1.75 && ph < 2.75 ? 1 : 0;
        if (want && !tr.was && Math.hypot(pip.position.x - tr.x, pip.position.z - tr.z) < 8) SND('spikes'); tr.was = want;
        tr.up = THREE.MathUtils.lerp(tr.up, want, Math.min(1, dt * (want ? 18 : 6)));
        tr.m.userData.spikes.position.y = -.48 + tr.up * .48 + (ph > 1.35 && ph < 1.75 ? Math.sin(t * 60) * .02 + .06 : 0);
        if (tr.up > .6 && Math.abs(pip.position.x - tr.x) < .62 && Math.abs(pip.position.z - tr.z) < .62 && W.py - tr.m.position.y < .5 && pip.userData.act !== 'roll' && !(W.dashT > 0)) hurt(new V3(tr.x, 0, tr.z));   // jumped clear over, or rolling: no hurt
      }
      // in the air the jump lasts as long as the real jump does (shared/pipmotion.js poses it from W.vy)
      if (W.air && u.act === 'jump') u.actT = Math.min(u.actT, .6 - dt);
      // what shared/pipmotion.js needs to pose him; it also counts his footfalls, and the step sounds follow those (W.gait)
      u.W = W; u.speed = W.pop ? 0 : spd; u.steer = sp > 0 && !W.pop; u.sx = dx; u.sz = dz;
      if (W.flip !== undefined) { W.flip += dt; if (W.flip >= .5) W.flip = undefined; }                  // the second jump's flip
      u.anim(pip, t, moving, dt); W.gait = (u.steps + .01) * Math.PI / 9;
      COMBAT.dress(dt, t);                                                       // what the sword, shield, feather or a faint add to his pose, and the blade's trail
      // creatures and folk past the fog are not drawn or animated (they still think and move): a character is up to
      // 17 moving pieces, so a whole cove of them would cost 200 draws in a wide view where none of them can be seen
      // (decided as each picture is drawn, from the camera actually drawing it, so a postcard or vista camera counts too)
      const drawn = m => m.userData.seen !== false;   // (a foe that is fighting Pip is always drawn: userData.must)
      //  and at most FOLK_DRAWS draws of them, nearest first, so zooming right out over a crowded cove stays under budget
      //  (only the ones inside the picture count: the rest are skipped anyway)
      // the foes: how each kind thinks and fights is in shared/combat.js. The nearest one with its eye on Pip comes back
      const engaged = COMBAT.foes(dt, t);
      // the folk who live here: they turn to Pip when he comes near and say their lines one at a time
      for (const n of W.npcs || []) {
        const m = n.m, dx = pip.position.x - m.position.x, dz = pip.position.z - m.position.z, dn = Math.hypot(dx, dz), u2 = m.userData;
        if (n.still) { /* it keeps its own heading (Shellback) */ }
        else if (dn < (n.look || 6) && Math.abs(W.py - m.position.y) < 3) turnTo(m, new V3(dx, 0, dz), Math.min(1, dt * 3)); else if (n.face !== undefined) turnTo(m, new V3(Math.sin(n.face), 0, Math.cos(n.face)), Math.min(1, dt * 1.5));
        // (talking is the context button's work: nearby() and talkTo() above; which lines, the journey's flags pick: shared/journey.js)
        n.tick?.(n, dt, t, dn, W);
        if (drawn(m)) u2.anim?.(m, t, !!n.moving, dt);
      }
      // the sword lands: on foes (shared/combat.js), then on whatever else a swing works
      if (W.dashAtk && W.dashT > 0) COMBAT.dashStrike();
      if (W.hitAt !== undefined) { W.hitAt -= dt; if (W.hitAt <= 0) { W.hitAt = undefined;
        const fwd = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
        COMBAT.strike();
        // a swing at a chest opens it
        for (const c of W.chests) { const d = new V3().subVectors(c.m.position, pip.position).setY(0);
          if (c.m.visible && !c.opened && d.length() < 1.9 && d.normalize().dot(fwd) > .3) openChest(c); }
        // things a swing works: a crank, a conch to blow, the X to dig (W.hits: { x, y, z, r, hit() })
        for (const h of W.hits || []) { const d = new V3(h.x - pip.position.x, 0, h.z - pip.position.z);
          if (!h.off && d.length() < (h.r || 1.9) && (d.length() < .6 || d.normalize().dot(fwd) > .25) && Math.abs((h.y ?? W.py) - W.py) < (h.dy || 2.5)) h.hit({ say, give, W }); }
        // three swings break a cracked wall and open the way
        for (const k of W.cracks) { if (!k.m.parent || k.crumble !== undefined) continue; const d = new V3((k.cx ?? k.x + .5) - pip.position.x, 0, (k.cz ?? k.z + .5) - pip.position.z);
          if (d.length() < (k.r || 1.9) && d.normalize().dot(fwd) > .3) crackHit(k, 1); } } }
      for (const k of W.cracks) {
        if (k.shake > 0) { k.shake -= dt; k.x0 ??= k.m.position.x; k.m.position.x = k.x0 + Math.sin(t * 70) * .05 * (k.shake > 0 ? 1 : 0); }
        if (k.crumble !== undefined && k.m.parent) { k.crumble -= dt; if (k.m.userData.play) k.m.userData.anim?.(k.m, t, false, dt); else k.m.scale.set(1, Math.max(.01, k.crumble / .4), 1); if (k.crumble <= 0) k.m.removeFromParent(); }
      }
      COMBAT.after(dt, t);                                                       // spores, coins that foes drop, items at work, dust and sparkles
      // follow camera, turned and zoomed by the player; on arrival it first swoops down from straight above, like the map coming to life
      // (a hop barely lifts the camera; a climb or a long fall is followed)
      { const ck = Math.min(1, dt * (W.running ? 7 : 5)), cy = W.air && Math.abs(W.py - W.camPos.y) < 3 ? Math.min(1, dt * 1.4) : ck;
        W.camPos.x += (pip.position.x - W.camPos.x) * ck; W.camPos.z += (pip.position.z - W.camPos.z) * ck; W.camPos.y += (W.py - W.camPos.y) * cy; }
      for (const [kk, s] of [['q', 1], ['c', -1]]) if (keys.has(kk)) orbit(s * dt * 1.8, 0);
      // swinging round behind him: only as far as he goes sideways across the picture, so walking toward you never spins the view
      handT = Math.max(0, handT - dt); if (W.openView && spd > 1.2) { cam.pitch += (CAM0.pitch - cam.pitch) * Math.min(1, dt * .7); if (Math.abs(CAM0.pitch - cam.pitch) < .005) W.openView = false; }
      if (camMode === 'follow' && !handT && !drag && spd > 1.2 && !W.pop) { const side = (vel.x * Math.cos(cam.yaw) - vel.z * Math.sin(cam.yaw)) / RUN; W.swing = THREE.MathUtils.lerp(W.swing || 0, side, Math.min(1, dt * 4)); } else W.swing = THREE.MathUtils.lerp(W.swing || 0, 0, Math.min(1, dt * 6));
      cam.yaw -= W.swing * dt * (W.fighting ? .5 : 1.45);
      { const R = cam.dist * camK;
        // the point it looks at: Pip's chest, a little ahead of where he's going, and higher on an upright phone (his feet stay above the buttons)
        W.lead ||= new V3(); W.lead.x += (vel.x * .16 - W.lead.x) * Math.min(1, dt * 2.5); W.lead.z += (vel.z * .16 - W.lead.z) * Math.min(1, dt * 2.5);
        const near = Math.min(1, 14 / cam.dist), ox = W.camPos.x + W.lead.x * near, oy = W.camPos.y + (portrait ? 1.35 : 1.75), oz = W.camPos.z + W.lead.z * near;
        // where it may stand: over what is behind him, never inside it, toward an open side, with the foe in view (shared/view.js)
        const E = W.fighting && W.engaged && W.engaged.m.position, hand = !!drag || handT > 0 || keys.has('q') || keys.has('c'), v = VIEW.follow(W, cam, Object.assign(eyeO, { x: ox, y: oy, z: oz, yaw: cam.yaw, pitch: cam.pitch, R, dt, held: !!drag || keys.has('q') || keys.has('c'), follow: camMode === 'follow' && !hand && !W.pop && !busy(), foe: E, half: Math.tan(camera.fov * Math.PI / 360) * camera.aspect * R, moving: spd > 1.2 }));
        const cp2 = Math.cos(v.pitch), x = ox + Math.sin(v.yaw) * cp2 * v.dist, y = oy + Math.sin(v.pitch) * v.dist, z = oz + Math.cos(v.yaw) * cp2 * v.dist;
        camera.position.set(x, y, z); look.set(ox, oy + (portrait ? .35 : .1), oz); }
      if (W.intro < 1) {
        W.intro = Math.min(1, W.intro + dt / 1.9); const e = sm(sm(W.intro)), fh = Math.tan(camera.fov * Math.PI / 360);
        const H0 = Math.max(rd / 2 / fh, rw / 2 / (fh * camera.aspect)) * 1.08, P0 = new V3(rw / 2, H0, rd / 2 + H0 * .04), L0 = new V3(rw / 2, 0, rd / 2);
        camera.far = Math.max(620, H0 * 1.5); camera.updateProjectionMatrix();
        camera.position.lerpVectors(P0, camera.position, e); look.lerpVectors(L0, look, e);
        const m = LOOK.mood; scene.fog.near = THREE.MathUtils.lerp(H0 * 2, m.near, e); scene.fog.far = THREE.MathUtils.lerp(H0 * 3, m.far, e);
        if (W.intro >= 1) fogFit();
      }
      // a shot of its own for a moment (a planted pin, a talk): shared/hud.js sets W.shotCam = { pos, look, k (0..1), fog (metres) }
      if (W.shotCam && W.shotCam.k > 0) { const c = W.shotCam; camera.position.lerp(c.pos, c.k); look.lerp(c.look, c.k);
        if (c.fog && scene.fog) { fogFit(); scene.fog.near = THREE.MathUtils.lerp(scene.fog.near, c.fog * .5, c.k); scene.fog.far = THREE.MathUtils.lerp(scene.fog.far, c.fog, c.k); camera.far = Math.max(camera.far, scene.fog.far * 1.6); camera.updateProjectionMatrix(); W.shotFog = true; } }
      else if (W.shotFog) { W.shotFog = false; fogFit(); }
      camera.lookAt(look);
      LOOK.frame(dt, W.camPos, 30 + cam.dist * 1.1); if (typeof LIFE !== 'undefined') LIFE.frame(dt, W); if (typeof GRASS !== 'undefined') GRASS.frame(camera, W.camPos, pip.position);
      // trees in the sightline to Pip, or to the foe he's fighting, dither out; foes never fade
      segB.copy(pip.position).setY(W.py + 1.1); segA.copy(camera.position);
      const seeToo = W.shotCam && W.shotCam.who || (engaged && engaged.m.position), bugP = seeToo ? foeP.copy(seeToo).setY(seeToo.y + 1.1) : null;
      ROOM.CUT.uCamP.value.copy(segA); ROOM.CUT.uPipP.value.copy(segB); ROOM.CUT.uFoeOn.value = bugP ? 1 : 0; if (bugP) ROOM.CUT.uFoeP.value.copy(bugP);
      for (const o of W.occluders) {
        const c = new V3(o.x, o.cy, o.z);
        let hide = segDist(c, segA, segB) < o.cr || segDist(new V3(o.x, 1, o.z), segA, segB) < .7;
        if (!hide && bugP) hide = segDist(c, segA, bugP) < o.cr || segDist(new V3(o.x, 1, o.z), segA, bugP) < .7;
        o.fade = THREE.MathUtils.lerp(o.fade, hide ? .28 : 1, Math.min(1, dt * 8)); o.mat.userData.u.uFade.value = o.fade;
      }
      if (marker && marker.parent) { marker.userData.t += dt; marker.scale.setScalar(1 + marker.userData.t * 1.5); if (marker.userData.t > .5) marker.removeFromParent(); }
    }
    let clockT = 0;
    // before the first picture (levels/page.js, behind the loading sheet): everything drawn once, and every face for the talking box taken
    // tick: moves the level's own parts one step, so whatever moves by itself (sails, wheels) is known and left out of the camera's block picture
    async function warm(tick) {
      const at = new Map(), key = o => { const e = o.matrixWorld.elements; return e[0] + e[1] * 3 + e[2] * 7 + e[8] * 11 + e[12] * 13 + e[13] * 17 + e[14] * 19; };
      W.group.updateMatrixWorld(true); W.group.traverse(o => { if (o.isMesh) at.set(o, key(o)); }); for (let i = 0; i < 3; i++) tick?.(1 / 30, W); W.group.updateMatrixWorld(true);
      const moving = new Set(); for (const [o, k] of at) if (key(o) !== k) moving.add(o); VIEW.build(W, moving); VIEW.snap(W); await new Promise(r => setTimeout(r, 0));
      if ((window.__frame || window.__noRender) && !/[?&]warm/.test(location.search)) return;   // (tests that step the frames by hand, or draw nothing, don't need it)
      const dot = new MODELS.B(9); dot.add(new THREE.OctahedronGeometry(.01), 0xffffff, {});   // (the golden "!" over a head is painted this way)
      await LOOK.warm([...COMBAT.models(), dot.mesh(new THREE.MeshBasicMaterial({ vertexColors: true }))]); if (typeof HUD === 'undefined') return;
      for (const it of COMBAT.items()) HUD.pic(it.k);
      for (const n of W.npcs || []) if (n.id && !FACED.has(n.id)) { FACED.add(n.id); try { n.m.userData.anim?.(n.m, .4, false, 1 / 60); HUD.portrait(n); } catch (e) { /* it is taken when they talk */ } await new Promise(r => setTimeout(r, 0)); }
    }
    const FACED = new Set();
    function tick(now) {
      if (!running) return;
      // a parchment covers the view: nothing moves and nothing is drawn behind it (the last picture stays), so the phone rests too
      if (typeof HUD !== 'undefined' && HUD.still()) { last = now; if (stale) { stale = false; renderer.shadowMap.needsUpdate = true; renderer.render(scene, camera); } requestAnimationFrame(tick); return; }
      const real = Math.min(.05, (now - (last || now)) / 1000), dt = FX.timeScale(real); last = now; clockT += dt;   // hit-stop and slow motion
      step(dt, clockT); FX.update(real, camera); camera.position.add(FX.shakeVec); if (typeof SOUND !== 'undefined') SOUND.tick(dt, W, camera); renderer.render(scene, camera);
      triAcc += dt; if (triAcc > .5) { triAcc = 0; onTris?.(renderer.info.render.triangles, renderer.info.render.calls); }
      requestAnimationFrame(tick);
    }
    function start() { if (running) return; running = true; last = 0; resize(); requestAnimationFrame(tick); }
    function stop() { running = false; drag = null; ptrs.clear(); keys.clear(); keyRun = false; setStick(0, 0); wish = null; if (W) COMBAT.useEnd(); veil.style.opacity = 0; }
    /* a small picture of a model, for the builder's map and menus */
    // half: half the picture's height in metres · tilt: how far from above (90 = straight down) · lookY: the height it looks at
    // turn: turns the model (radians) · live: the model is standing in the world: it is borrowed for the picture and put back
    const drawPlain = renderer.render.bind(renderer);   // (the page wraps renderer.render for its title and its special views)
    function snapshot(obj, { px = 96, half = 2, tilt = 90, lookX = 0, lookY = 0, turn, live = false, smooth = false } = {}) {
      const s = new THREE.Scene(); s.add(new THREE.HemisphereLight(0xfff3dc, 0xc89c70, 2.0)); const l = new THREE.DirectionalLight(0xfff0d2, 2.4); l.position.set(3, 6, 4); s.add(l);
      const was = live && { par: obj.parent, p: obj.position.clone(), r: obj.rotation.clone(), on: obj.children.map(c => c.visible) };
      if (live) { obj.position.set(0, 0, 0); obj.children.forEach(c => { c.visible = true; }); } if (turn !== undefined) obj.rotation.y = turn; s.add(obj);
      const cam = new THREE.OrthographicCamera(-half, half, half, -half, .1, 100), a = tilt * Math.PI / 180, big = smooth ? px * 2 : px;
      cam.position.set(lookX, lookY + Math.sin(a) * 30, Math.cos(a) * 30); if (tilt > 89.9) cam.up.set(0, 0, -1); cam.lookAt(lookX, lookY, 0);
      const rt = new THREE.WebGLRenderTarget(big, big); rt.texture.colorSpace = THREE.SRGBColorSpace; const shot = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
      renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(); drawPlain(s, cam);
      const buf = new Uint8Array(big * big * 4); renderer.readRenderTargetPixels(rt, 0, 0, big, big, buf); renderer.setRenderTarget(null); rt.dispose(); renderer.shadowMap.autoUpdate = shot;
      if (live) { obj.position.copy(was.p); obj.rotation.copy(was.r); obj.children.forEach((c, i) => { c.visible = was.on[i]; }); was.par?.add(obj); }
      let c = document.createElement('canvas'); c.width = c.height = big; const cx = c.getContext('2d'), id = cx.createImageData(big, big);
      for (let y = 0; y < big; y++) id.data.set(buf.subarray((big - 1 - y) * big * 4, (big - y) * big * 4), y * big * 4);   // flip: GL reads bottom-up
      cx.putImageData(id, 0, 0);
      if (smooth) { const d = document.createElement('canvas'); d.width = d.height = px; const g = d.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, px, px); c = d; }   // drawn twice the size and shrunk, so the facets' edges are smooth
      return c;
    }
    STICK.mount(wrap, setStick);
    return { load, playWorld, warm, redraw: () => { stale = true; LOOK.fresh(); }, placeAt, start, stop, attack, roll, jump, dash, use: () => COMBAT.use(), useEnd: () => COMBAT.useEnd(), get combat() { return COMBAT; }, get fx() { return FX; }, popBack, resize, snapshot, give, nearby, openChest, get running() { return running; }, renderer, get world() { return W; }, get session() { return S; }, camera, scene, cam, orbit, zoom, resetCam, setCamMode, setStick };
  }
  return { create, CAM_OFF, CAM0, WALK, RUN, CLIMB, JUMP_H, AIR_H, DASH_V };
})();
