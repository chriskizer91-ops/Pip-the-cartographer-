/* ======================= levels/page.js =======================
   The playable page every hand-made level uses: drops Pip at the level's start with the game's own camera,
   and shows the live triangle count, draw calls and frame rate. The level's own file defines LEVEL.
   #postcard and #top (if the level gives them) show fixed views, for screenshots.
   The loading sheet (levels/shell.html) stays up until the land is built, every picture on it has arrived and the phone's
   graphics have drawn it all once, so nothing pops in and nothing stutters the first time it is seen. */
{
  const $ = id => document.getElementById(id), ART = window.__ROOMART, BOOT = window.BOOT || { at() {}, done() {}, stop() {} };
  const breath = () => new Promise(r => setTimeout(r, 24));   // lets the loading sheet draw itself between the big steps
  // every picture a model or the land asks for goes through here
  const pics = { n: 0, of: 0 }; THREE.DefaultLoadingManager.onProgress = (u, n, of) => { pics.n = n; pics.of = of; };
  await breath();
  let tris = 0, calls = 0, fps = 0, frames = 0, fpsT = 0;
  const game = PLAY.create({ canvas: $('cv'), wrap: $('view'),
    onTris: (n, c) => { tris = n; calls = c; },
    onHud: h => HUD.hud(h), onMsg: (m, who) => HUD.say(m, who),
    onLeave: (side, id) => window.GAMEUI ? GAMEUI.leave(side, id) : false });   // the full game knows where each road goes (levels/game.js)
  HUD.mount({ game });   // hearts, buttons, talking, goals: shared/hud.js
  const room = LEVEL.room(); BOOT.at(.78); await breath();
  game.load(room, ART); BOOT.at(.82); await breath();
  $('lname').textContent = LEVEL.name; $('lsub').textContent = LEVEL.subtitle || ''; document.title = LEVEL.name + ' · ' + (LEVEL.subtitle || '');
  /* the painted backdrop bands sit 70-90 m from the camera, and the far canyon is farther than that, so the
     bands were drawn over the land. Drawn first and never in front, they stay behind everything.
     (shared/play.js: the bands are `transparent`, which sends them to the last pass. Noted in PROGRESS.md.) */
  game.scene.traverse(o => { if (o.isMesh && o.material.side === THREE.BackSide && o.material.fog === false) { o.material.transparent = false; o.material.depthTest = false; o.material.needsUpdate = true; } });

  // the pictures, then one warm-up drawing of everything there is (with a limit, so one lost picture never holds Pip up)
  { const t0 = performance.now(); let still = 0; while (performance.now() - t0 < 20000 && still < 2) { still = pics.n >= pics.of ? still + 1 : 0; BOOT.at(.82 + .1 * (pics.of ? pics.n / pics.of : 1)); await breath(); } }
  await game.warm((dt, W) => LEVEL.update(dt, W)); BOOT.at(.98); await breath();

  /* special views, for screenshots and for looking around: they only move the camera */
  const VIEWS = LEVEL.VIEWS || {};
  let view = null;
  const pickView = () => { view = VIEWS[location.hash.slice(1)] || null; document.body.classList.toggle('still', !!view); };
  addEventListener('hashchange', pickView); pickView();
  const render = game.renderer.render.bind(game.renderer);
  game.renderer.render = (s, c) => {
    if (window.__noRender) return;
    if (view) { const f = c.fov; c.fov = view.fov; c.far = 400; c.position.set(...view.pos); c.up.set(...(view.up || [0, 1, 0])); c.lookAt(...view.look); c.updateProjectionMatrix();
      const fn = s.fog.near, ff = s.fog.far; s.fog.near = view.hazeNear || 70; s.fog.far = view.hazeFar || 420; /* the far land fades into a lavender haze, as in the concept picture */ render(s, c); s.fog.near = fn; s.fog.far = ff; c.fov = f; c.far = 200; c.up.set(0, 1, 0); c.updateProjectionMatrix(); }
    else render(s, c);
  };
  /* the phone can take the graphics chip away (memory runs short, the screen was off a long time). Usually it comes back by
     itself in a moment; if not, a parchment says so and one tap opens the page again, with everything Pip had. */
  { const cv = $('cv'); let t = 0;
    const lost = () => { HUD.hold('dark', true); J.flush(); clearTimeout(t);
      t = setTimeout(() => BOOT.stop('The picture faded for a moment. Nothing is lost!', 'Carry on', () => location.reload()), 1500); };
    cv.addEventListener('webglcontextlost', e => { e.preventDefault(); lost(); });
    cv.addEventListener('webglcontextrestored', () => { clearTimeout(t); HUD.hold('dark', false); game.redraw(); BOOT.done(); });
    if (game.renderer.getContext().isContextLost()) lost(); }   // (it went while the level was loading)

  /* the level's own moving parts (the lift), and the counters */
  let last = 0, drawn = 0;
  function loop(now) {
    const dt = Math.min(.05, (now - (last || now)) / 1000); last = now;
    if (!HUD.still()) LEVEL.update(dt, game.world); HUD.update(dt, game.world, game.camera);   // (lifts and ferries wait too while a parchment covers the view)
    if (drawn < 3 && ++drawn === 3) BOOT.done();
    frames++; fpsT += dt; if (fpsT >= 1) { fps = Math.round(frames / fpsT); frames = 0; fpsT = 0; }
    $('nTri').textContent = tris.toLocaleString(); $('nCall').textContent = calls; $('nFps').textContent = fps;
    requestAnimationFrame(loop);
  }
  game.start(); requestAnimationFrame(loop);
  window.COVE_TEST = window.LEVEL_TEST = { game, COVE: LEVEL, LEVEL, MODELS, LIFE: typeof LIFE !== 'undefined' ? LIFE : null, ROOM, LAND, J, HUD, SHOP, GOALS, FINDS, SOUND: typeof SOUND !== 'undefined' ? SOUND : null, get stats() { return { tris, calls, fps }; } };
}
