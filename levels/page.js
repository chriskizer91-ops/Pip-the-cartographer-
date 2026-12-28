/* ======================= levels/page.js =======================
   The playable page every hand-made level uses: drops Pip at the level's start with the game's own camera,
   and shows the live triangle count, draw calls and frame rate. The level's own file defines LEVEL.
   #postcard and #top (if the level gives them) show fixed views, for screenshots. */
{
  const $ = id => document.getElementById(id), ART = window.__ROOMART;
  let tris = 0, calls = 0, fps = 0, frames = 0, fpsT = 0;
  const game = PLAY.create({ canvas: $('cv'), wrap: $('view'),
    onTris: (n, c) => { tris = n; calls = c; },
    onHud: h => HUD.hud(h), onMsg: (m, who) => HUD.say(m, who),
    onLeave: (side, id) => window.GAMEUI ? GAMEUI.leave(side, id) : false });   // the full game knows where each road goes (levels/game.js)
  HUD.mount({ game });   // hearts, buttons, talking, goals: shared/hud.js
  game.load(LEVEL.room(), ART); game.start();
  $('lname').textContent = LEVEL.name; $('lsub').textContent = LEVEL.subtitle || ''; document.title = LEVEL.name + ' · ' + (LEVEL.subtitle || '');
  /* the painted backdrop bands sit 70-90 m from the camera, and the far canyon is farther than that, so the
     bands were drawn over the land. Drawn first and never in front, they stay behind everything.
     (shared/play.js: the bands are `transparent`, which sends them to the last pass. Noted in PROGRESS.md.) */
  game.scene.traverse(o => { if (o.isMesh && o.material.side === THREE.BackSide && o.material.fog === false) { o.material.transparent = false; o.material.depthTest = false; o.material.needsUpdate = true; } });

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
  /* the level's own moving parts (the lift), and the counters */
  let last = 0;
  function loop(now) {
    const dt = Math.min(.05, (now - (last || now)) / 1000); last = now;
    LEVEL.update(dt, game.world); HUD.update(dt, game.world, game.camera);
    frames++; fpsT += dt; if (fpsT >= 1) { fps = Math.round(frames / fpsT); frames = 0; fpsT = 0; }
    $('nTri').textContent = tris.toLocaleString(); $('nCall').textContent = calls; $('nFps').textContent = fps;
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
  window.COVE_TEST = window.LEVEL_TEST = { game, COVE: LEVEL, LEVEL, MODELS, LIFE: typeof LIFE !== 'undefined' ? LIFE : null, ROOM, LAND, J, HUD, SHOP, GOALS, FINDS, SOUND: typeof SOUND !== 'undefined' ? SOUND : null, get stats() { return { tris, calls, fps }; } };
}
