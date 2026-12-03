/* ======================= levels/page.js =======================
   The playable page every hand-made level uses: drops Pip at the level's start with the game's own camera,
   and shows the live triangle count, draw calls and frame rate. The level's own file defines LEVEL.
   #postcard and #top (if the level gives them) show fixed views, for screenshots. */
{
  const $ = id => document.getElementById(id), ART = window.__ROOMART;
  let tris = 0, calls = 0, fps = 0, frames = 0, fpsT = 0;
  const game = PLAY.create({ canvas: $('cv'), wrap: $('view'),
    onTris: (n, c) => { tris = n; calls = c; },
    onHud: h => { $('hearts').innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < h.hearts ? 'on' : ''}"><path d="M12 21s-7.5-4.6-9.5-9.3C1 8 3.2 4.5 6.8 4.5c2.1 0 3.6 1.1 5.2 3 1.6-1.9 3.1-3 5.2-3 3.6 0 5.8 3.5 4.3 7.2C19.5 16.4 12 21 12 21z"/></svg>`).join(''); $('coins').textContent = h.coins; },
    onMsg: (m, who) => toast(m, who),
    onLeave: (side, id) => window.GAMEUI ? GAMEUI.leave(side, id) : false });   // the full game knows where each road goes (levels/game.js)
  let toastT = 0;
  // a line, with the speaker's name above it when someone is talking; long lines stay up longer
  function toast(m, who) { const t = $('toast'); t.textContent = '';
    if (who) { const b = document.createElement('b'); b.textContent = who; t.append(b, document.createElement('br')); }
    t.append(m); t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600 + m.length * 25); }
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
    LEVEL.update(dt, game.world);
    frames++; fpsT += dt; if (fpsT >= 1) { fps = Math.round(frames / fpsT); frames = 0; fpsT = 0; }
    $('nTri').textContent = tris.toLocaleString(); $('nCall').textContent = calls; $('nFps').textContent = fps;
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
  // the buttons fire the moment a thumb touches them, not when it lifts, so Jump feels instant
  for (const [id, act] of [['atkBtn', () => game.attack()], ['jumpBtn', () => game.jump()], ['rollBtn', () => game.roll()], ['dashBtn', () => game.dash()]]) {
    const b = $(id); b.addEventListener('pointerdown', e => { e.preventDefault(); act(); }); b.addEventListener('keydown', e => { if (e.key === 'Enter') act(); });
  }
  /* the music button: each tap goes 1, 2 … 6, Off (kept on the phone). The first touch anywhere starts the sound. */
  { const b = $('musBtn'), S = typeof SOUND !== 'undefined' && SOUND.on ? SOUND : null;
    if (!S) b.hidden = true;
    else { const show = n => { $('musN').textContent = n ? n : 'off'; b.classList.toggle('off', !n); b.setAttribute('aria-label', n ? 'Music volume ' + n + ' of 6' : 'Music off'); };
      show(S.level()); S.onLevel = show; b.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); S.unlock(); S.cycle(); }); } }
  window.COVE_TEST = window.LEVEL_TEST = { game, COVE: LEVEL, LEVEL, MODELS, ROOM, LAND, J, SOUND: typeof SOUND !== 'undefined' ? SOUND : null, get stats() { return { tris, calls, fps }; } };
}
