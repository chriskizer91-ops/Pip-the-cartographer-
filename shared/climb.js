/* ======================= shared/climb.js =======================
   Climbing a ladder (the ladders are drawn on the map: shared/draw.js).

   W.ladders holds them: { x, z a point of the cliff's face, nx, nz the way the face looks, y0 its foot, y1 the ledge }.
   - Walk into the ladder and he takes hold. From the ledge above, walk out over it: he turns round and climbs down.
   - Stick up climbs, stick down comes down (the way he was going when he took hold counts as "on" until the stick is let go,
     so it never matters where the camera stood). Pushed to its edge he climbs quicker.
   - Stepping off, he walks on the way he was going for as long as the thumb stays where it was: away from the rock at the foot,
     inland at the top. (The camera came round while he climbed, so the same thumb would otherwise send him straight back.)
     The view swings round behind him until thumb and picture agree again.
   - Jump lets go with a small hop away from the rock. Dash, Roll, Attack and items do nothing here.
   - At the top he steps onto the ledge, at the bottom he steps off, both by himself.
   - A knock, a faint or being carried back lets go for him, so nothing can leave him hanging.

     LADDER.step(dt, W, want, cam, free)   play.js, every frame; true while he is on a ladder (W.climb). free: the camera may turn by itself
     LADDER.yaw(yaw, x, y, on)             play.js, readWant: the camera's bearing the stick is measured by (its own, but just after a ladder)
     LADDER.press(W, what)                 play.js, a button pressed on a ladder
   While he climbs W.climb is { of, y, k, dir }: k is what he is doing ('take', 'on', 'top'); shared/pipmotion.js poses him by it. */
const LADDER = (() => {
  const OFF = 1.06, SLOW = 2.3, FAST = 3.7, REACH = 1.2, TOP_T = .46, TURN_T = .5, clamp = (v, a, b) => v < a ? a : v > b ? b : v, ease = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const snd = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
  let rest = 0;                                            // a moment after letting go before he may take hold again
  // just off a ladder with the stick still held: { x, y the stick then, yaw the bearing by which it means "on", t }
  let on_ = null; const COS = .6, same = (x, y, h) => (x * h[0] + y * h[1]) / (Math.hypot(x, y) || 1) / (Math.hypot(h[0], h[1]) || 1) >= COS;
  function onward(c, nx, nz, cam) { const h = c.stick; if (!h) return; const yaw = Math.atan2(nx, nz) - Math.PI + Math.atan2(h[0], h[1]); on_ = !cam || Math.abs(wrap(cam.yaw - yaw)) > .5 ? { h, yaw, t: 0 } : null; }
  function yaw(own, x, y, on) { if (on_ && !(on && same(x, y, on_.h))) on_ = null; return on_ ? on_.yaw : own; }
  function take(W, l, y, dir, w, t) {
    const p = W.pip.position, u = W.pip.userData; if (u.act) u.act = null; W.atk = null; W.hitAt = undefined;
    W.climb = { of: l, y, dir, k: 'take', t: 0, T: t, from: [p.x, W.py, p.z, W.pip.rotation.y], hold: w.on ? [w.ix, w.iy, dir] : null, step: 0 };
    on_ = null; W.air = false; W.vy = 0; W.vel.set(0, 0, 0); W.target = null; W.flip = undefined; W.sprung = false; W.coyote = 0; W.airJumps = 1; W.airDash = 1; W.skyN = 0; W.dashT = 0; snd('step_wood', { gain: .7 });
  }
  function find(W, w) {
    const p = W.pip.position, u = W.pip.userData; if (!w.on || rest > 0 || (typeof SKYRACE !== 'undefined' && SKYRACE.on) || W.pop || W.respawn !== undefined || W.airAtk || W.dashT > 0 || W.blocking || W.gliding || W.knock || W.ouch > .7 || (u.act && u.act !== 'jump' && u.act !== 'land')) return false;
    for (const l of W.ladders) {
      const dx = p.x - l.x, dz = p.z - l.z, out = dx * l.nx + dz * l.nz, side = Math.abs(dx * l.nz - dz * l.nx); if (side > .95 || out < -1 || out > 1.65) continue; const push = -(w.x * l.nx + w.z * l.nz);
      if (out > .2 && side < .85 && push > .5 && W.py > l.y0 - .5 && W.py < l.y1 - .15 && (!W.air || W.vy < 7)) { take(W, l, clamp(W.py, l.y0, l.y1 - REACH), 1, w, .16); return true; }
      if (!W.air && out < .15 && push < -.5 && Math.abs(W.py - l.y1) < .5) { take(W, l, l.y1 - REACH, -1, w, TURN_T); return true; }
    }
    return false;
  }
  function let_go(W, hop) {
    const c = W.climb; if (!c) return; if (hop && c.dir < 0) onward(c, c.of.nx, c.of.nz, null); W.climb = null; rest = hop ? .5 : .3; W.air = true; W.airT = 0; W.takeY = W.py; W.vy = hop ? 6.4 : 0; W.airJumps = 1; W.airDash = 1; W.coyote = 0;
    if (hop) { W.vel.set(c.of.nx * 3.4, 0, c.of.nz * 3.4); MODELS.pipPlay(W.pip, 'jump'); snd('jump'); }
  }
  function press(W, what) { if (what === 'jump' && W.climb.k !== 'top') let_go(W, true); return true; }   // (every other button is heard, and nothing comes of it)
  function step(dt, W, w, cam, free) {
    rest = Math.max(0, rest - dt); const c = W.climb, p = W.pip.position;
    if (!c && on_) { on_.t += dt; if (free && on_.h[1] > 0 && on_.t < 2.5) cam.yaw += wrap(on_.yaw - cam.yaw) * Math.min(1, dt * 2.6); if (Math.abs(wrap(on_.yaw - cam.yaw)) < .1) on_ = null; }
    if (!c) return !!(W.ladders && W.ladders.length) && find(W, w);
    c.stick = w.on ? [w.ix, w.iy] : null;
    const l = c.of; if (W.pop || W.respawn !== undefined || W.knock || W.pip.userData.act === 'hurt' || !W.ladders.includes(l)) { let_go(W, false); return false; }
    const X = l.x + l.nx * OFF, Z = l.z + l.nz * OFF, face = Math.atan2(-l.nx, -l.nz); W.target = null; W.vel.set(0, 0, 0); W.vy = 0; c.t += dt;
    if (c.k === 'take') {
      const u = clamp(c.t / c.T, 0, 1), a = c.dir < 0 ? ease(u / .6) : ease(u), b = c.dir < 0 ? ease((u - .25) / .75) : ease(u);
      p.x = c.from[0] + (X - c.from[0]) * a; p.z = c.from[2] + (Z - c.from[2]) * a; W.py = c.from[1] + (c.y - c.from[1]) * b; W.pip.rotation.y = c.from[3] + wrap(face - c.from[3]) * ease(u * 1.4); if (u >= 1) c.k = 'on';
    } else if (c.k === 'top') {
      const u = clamp(c.t / TOP_T, 0, 1), a = ease((u - .3) / .7), s = OFF - (OFF + .75) * a; p.x = l.x + l.nx * s; p.z = l.z + l.nz * s; W.py = c.y + (l.y1 - c.y) * ease(u / .75); W.pip.rotation.y = face;
      if (u >= 1) { W.climb = null; onward(c, -l.nx, -l.nz, cam); rest = .25; W.air = false; W.py = W.surfAt(p.x, p.z); if (w.on) W.vel.set(-l.nx * 2.5, 0, -l.nz * 2.5); return true; }
    } else {
      // up or down: the way he was going goes on while the stick stays where it was; let go of it, and up is up
      let d = 0; if (!w.on) c.hold = null; else { const m = Math.hypot(w.ix, w.iy) || 1; if (c.hold && !same(w.ix, w.iy, c.hold)) c.hold = null; d = c.hold ? c.hold[2] : Math.abs(w.iy) / m > .3 ? Math.sign(w.iy) : 0; }
      c.dir = d; const was = Math.floor(c.y / .45); c.y += d * (w.run ? FAST : SLOW) * dt; if (Math.floor(c.y / .45) !== was) snd('step_wood', { gain: .45, rate: .95 + Math.random() * .15 });
      p.x = X; p.z = Z; W.pip.rotation.y = face;
      if (c.y >= l.y1 - REACH && d > 0) { c.y = l.y1 - REACH; c.k = 'top'; c.t = 0; } else c.y = Math.min(c.y, l.y1 - REACH);
      if (c.y <= l.y0) { c.y = l.y0; if (d < 0) { W.climb = null; onward(c, l.nx, l.nz, cam); rest = .35; W.py = l.y0; W.air = false; return true; } } W.py = c.y;
    }
    if (free) cam.yaw += wrap(face + Math.PI - cam.yaw) * Math.min(1, dt * 2.8);
    return true;
  }
  return { step, press, yaw, let_go };
})();
