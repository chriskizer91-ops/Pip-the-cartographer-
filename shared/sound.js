/* ======================= shared/sound.js =======================
   Pip's sounds: the player for audio/sounds.json (Christopher approved all 40, Dec 1 2026; see docs/sound-plan.md).
   Built from the Clover Hill museum's player (its index.html, "the graph"), made general for every level.

   The page carries the sounds itself: levels/build.py puts window.__SOUNDS = { table, files } in the page, with only
   the files that level uses (the table is audio/sounds.json; files maps 'sfx/coin.mp3' to its base64).

   What it does
   - One mixer, started by the first touch or key (phones play nothing before a tap). Paused when the screen locks or
     the tab is hidden, back on when it shows again.
   - Four volume groups under a soft limiter: music, places (the background bed and placed sounds), effects, steps.
   - Footsteps on each footfall of Pip's run, chosen by the ground under him (W.groundAt: grass, sand, stone, wood,
     wade): one of 3 takes, never the same twice in a row, pitch wobbled by ±4%.
   - Landing only from a real fall (falling faster than 5.5 m/s), louder the harder he lands.
   - Coins grabbed one after another cut the last ring short, so a run of coins chains and never piles up.
   - Sword swings take turns through their 3 takes; a key item ducks the music under its fanfare.
   - Placed sounds (W.sounds, plus the nearest two live Thornbugs) get quieter with distance from Pip and pan left
     or right from the camera's current direction (the camera turns now, so it is worked out every few frames).
   - The background bed for the level (W.bed, or by the level's journey id) fades in, and crossfades when it changes.
   - Music: one track looped on the audio clock. The music button (and the M key) goes 1, 2 … 6, Off; kept on the phone.

   The game calls:  SOUND.enter(W) when a level loads · SOUND.tick(dt, W, camera) every frame · SOUND.ev(name, o) at
   each moment (the names are the `event`s in sounds.json) · SOUND.unlock() on the first touch · SOUND.cycle() for
   the music button. Tests read SOUND.api (log, counts, errors, state()).

   A level's placed sounds go in its room object as  sounds: [{ k: 'spot_waterfall', x, y, z, ref: 4, max: 32,
   gain: 1, on: () => true }]  : ref = full volume inside this distance, max = silent beyond it, on() = playing now?
   and its bed as  bed: 'amb_seaside'  (if missing, the journey id picks: cove sea, rise hilltop, mere creek, amber meadow). */
const SOUND = (() => {
  const D = (typeof window !== 'undefined' && window.__SOUNDS) || null;
  const TABLE = D ? D.table : { sounds: [], play: {} }, FILES = D ? D.files : {};
  const BY = {}; for (const s of TABLE.sounds) BY[s.event] = s;
  const CFG = Object.assign({ wobble: .04, steps_gain: .6, land_min_fall: 5.5 }, TABLE.play || {});
  const BEDS = { cove: 'amb_seaside', rise: 'amb_hilltop', mere: 'amb_creek', amber: 'amb_meadow' };
  const KEYS = new Set(['spyglass', 'conch_horn', 'thistle_shield', 'gale_feather', 'ember_acorn', 'glowcap_lantern', 'star_compass', 'wind_lens', 'inkwell_quill', 'map_fragment']);
  /* ---- the mix (the museum's numbers: every file was made at its own loudness, so each plays at its own level) ---- */
  // music: level 6 is as loud as the beds, level 1 a sixth of that, equal steps between (3.11 dB)
  const MUS6 = Math.pow(10, (-28 - (-20.44)) / 20), MSTEP = 20 * Math.log10(6) / 5;
  const MUSG = [0, 1, 2, 3, 4, 5, 6].map(n => n ? MUS6 * Math.pow(10, -(6 - n) * MSTEP / 20) : 0);
  const LOOP_AT = 129.92;   // the tune's last chord lands at 127.25 s and rings; one bar later it starts again under the ring
  const XF = 2.5;           // bed crossfade, seconds
  const LIM = { threshold: -4, knee: 4, ratio: 20, attack: .002, release: .2 }, MAKEUP = .834;
  const MUSIC = 'music';
  let ctx = null, N = {}, lvl = 2, sfxOn = true;
  try { const s = localStorage.getItem('pip.music'); if (s === 'off') lvl = 0; else if (+s >= 1 && +s <= 6) lvl = +s; } catch (e) {}
  const BUF = {}, PEND = {}, ERR = [], LOG = [], COUNT = {}, T0 = performance.now();
  const lg = (ev, o = {}) => { const e = Object.assign({ ev, t: ctx ? +ctx.currentTime.toFixed(3) : null, ms: Math.round(performance.now() - T0) }, o); LOG.push(e); if (LOG.length > 20000) LOG.splice(0, 5000); COUNT[ev] = (COUNT[ev] || 0) + 1; };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  /* ---- loading: the files are in the page; each is decoded the first time the mixer is running ---- */
  function bytes(b64) { const s = atob(b64), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a.buffer; }
  function want(f) { if (!ctx || BUF[f] || PEND[f]) return; if (!FILES[f]) { if (!ERR.includes('missing ' + f)) ERR.push('missing ' + f); return; }
    PEND[f] = 1; ctx.decodeAudioData(bytes(FILES[f])).then(b => { delete PEND[f]; BUF[f] = b; ready(f); }, e => { delete PEND[f]; ERR.push('decode ' + f); }); }
  const filesOf = id => (BY[id] ? BY[id].files : []);
  const WQ = [];   // a one-shot asked for while its file is still decoding plays as soon as it is ready (if still within 0.9 s)
  function ready(f) { for (let i = WQ.length - 1; i >= 0; i--) { const q = WQ[i]; if (q.f !== f) continue; WQ.splice(i, 1); if (performance.now() - q.at < 900) voice(f, q.o); }
    if (filesOf(MUSIC).includes(f)) musicStart(); if (bedWant && filesOf(bedWant).includes(f) && !bed) bedTo(bedWant, 1.5); }
  /* ---- the graph ---- */
  function graph() { const c = ctx;
    N.master = c.createGain(); N.lim = c.createDynamicsCompressor(); for (const k in LIM) N.lim[k].value = LIM[k]; N.post = c.createGain(); N.post.gain.value = MAKEUP;
    N.master.connect(N.lim); N.lim.connect(N.post); N.post.connect(c.destination);
    N.music = c.createGain(); N.music.gain.value = MUSG[lvl]; N.duck = c.createGain(); N.mfade = c.createGain(); N.mfade.gain.value = 0; N.mfade.connect(N.duck); N.duck.connect(N.music); N.music.connect(N.master);
    N.amb = c.createGain(); N.amb.connect(N.master);
    N.sfx = c.createGain(); N.sfx.gain.value = sfxOn ? 1 : 0; N.sfx.connect(N.master); N.steps = c.createGain(); N.steps.gain.value = CFG.steps_gain; N.steps.connect(N.sfx); }
  const ramp = (p, v, tc = .05) => { const t = ctx.currentTime; p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); p.setTargetAtTime(v, t, tc); };
  const VO = new Set(), PAN = typeof window !== 'undefined' && !!window.StereoPannerNode;
  function voice(f, { bus = 'sfx', gain = 1, rate = 1, pan = 0, loop = false, offset = 0, ev = null, extra = null } = {}) {
    if (!ctx) return null; const b = BUF[f];
    if (!b) { if (!loop) { WQ.push({ f, o: arguments[1], at: performance.now() }); want(f); } lg(ev || f, { file: f, miss: 1 }); return null; }
    const s = ctx.createBufferSource(); s.buffer = b; s.loop = loop; s.playbackRate.value = rate; const g = ctx.createGain(); g.gain.value = gain; s.connect(g); let p = null;
    if (PAN) { p = ctx.createStereoPanner(); p.pan.value = pan; g.connect(p); p.connect(N[bus]); } else g.connect(N[bus]);
    const v = { f, s, g, p, t: ctx.currentTime, loop }; s.start(ctx.currentTime, offset % b.duration); VO.add(v);
    s.onended = () => { VO.delete(v); try { g.disconnect(); p && p.disconnect(); } catch (e) {} };
    if (!loop && VO.size > 40) { let o = null; for (const q of VO) if (!q.loop && (!o || q.t < o.t)) o = q; if (o) stop(o, .03); }
    lg(ev || f, Object.assign({ file: f, bus, gain: +gain.toFixed(3), rate: +rate.toFixed(3), pan: +(+pan).toFixed(2), loop }, extra || {})); return v; }
  function stop(v, f = .05) { if (!v || v.dead) return; v.dead = true; const t = ctx.currentTime;
    try { v.g.gain.cancelScheduledValues(t); v.g.gain.setValueAtTime(v.g.gain.value, t); v.g.gain.linearRampToValueAtTime(0, t + f); v.s.stop(t + f + .02); } catch (e) {} }
  /* ---- music: one track, each pass queued on the audio clock ---- */
  const MU = { on: false, next: 0, n: 0 };
  function musicStart() { const f = filesOf(MUSIC)[0]; if (!ctx || MU.on || !f || !BUF[f]) return; MU.on = true; MU.next = ctx.currentTime + .08;
    const p = N.mfade.gain, t = ctx.currentTime; p.cancelScheduledValues(t); p.setValueAtTime(0, t); p.linearRampToValueAtTime(1, t + 2.5); lg('music-start', { level: lvl }); pump(); }
  function pump() { if (!MU.on) return; const f = filesOf(MUSIC)[0];
    while (MU.next < ctx.currentTime + 6) { const s = ctx.createBufferSource(); s.buffer = BUF[f]; s.connect(N.mfade); s.start(MU.next); lg('music-pass', { pass: ++MU.n }); s.onended = () => { try { s.disconnect(); } catch (e) {} }; MU.next += LOOP_AT; } }
  function setLevel(n) { lvl = n; try { localStorage.setItem('pip.music', n ? String(n) : 'off'); } catch (e) {} if (ctx) ramp(N.music.gain, MUSG[n], .06); lg('music-level', { level: n }); onLevel?.(n); }
  const cycle = () => setLevel(lvl === 6 ? 0 : lvl === 0 ? 1 : lvl + 1);
  let onLevel = null;
  function duck(db, hold, back = 2) { if (!ctx) return; const p = N.duck.gain, t = ctx.currentTime, v = Math.pow(10, db / 20);
    p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); p.linearRampToValueAtTime(v, t + .3); p.setValueAtTime(v, t + hold); p.linearRampToValueAtTime(1, t + hold + back); }
  /* ---- the bed: one per level, faded in, crossfaded on a change (equal-power: four short ramps along a quarter sine) ---- */
  let bed = null, bedWant = null;
  const fadeTo = (p, to, d) => { const t = ctx.currentTime, v = p.value; p.cancelScheduledValues(t); p.setValueAtTime(v, t);
    for (const k of [.25, .5, .75, 1]) { const s = Math.sin(k * Math.PI / 2); p.linearRampToValueAtTime(to > v ? v + (to - v) * s : to + (v - to) * Math.cos(k * Math.PI / 2), t + d * k); } };
  function bedTo(id, d = XF) { bedWant = id; if (!ctx) return; if (bed && bed.id === id && !bed.v.dead) return;
    if (bed) { const o = bed; fadeTo(o.v.g.gain, 0, d); o.v.dead = true; try { o.v.s.stop(ctx.currentTime + d + .1); } catch (e) {} lg('bed-out', { id: o.id }); bed = null; }
    const f = filesOf(id)[0]; if (!id || !f) return; if (!BUF[f]) { want(f); lg('bed-wait', { id }); return; }
    const v = voice(f, { bus: 'amb', gain: 0, loop: true, ev: 'bed-in', offset: Math.random() * 20 }); if (!v) return; fadeTo(v.g.gain, (BY[id].gain || 1), d); bed = { id, v }; }
  /* ---- placed sounds: quieter with distance from Pip, panned from the camera's right ---- */
  const R = { x: 1, y: 0, z: 0 };
  const fall = (d, ref, max) => (d <= ref ? 1 : ref / d) * (1 - smooth((d - max * .6) / (max * .4)));
  function panOf(x, y, z, d, ref, cam) { const dx = x - cam.position.x, dy = y - cam.position.y, dz = z - cam.position.z, l = Math.hypot(dx, dy, dz) || 1;
    return clamp((dx * R.x + dy * R.y + dz * R.z) / l, -1, 1) * .75 * Math.min(1, d / ref); }
  function place(o, x, y, z, P, cam, bus, tc) {
    const d = Math.hypot(x - P.x, y - (P.y + .6), z - P.z), on = !o.gone && (!o.on || o.on()), g = on ? fall(d, o.ref || 2, o.max || 20) * (o.gain ?? 1) * (BY[o.k]?.gain || 1) : 0;
    const f = filesOf(o.k)[0]; if (!f) return;
    if (g > .001 && !o.v && BUF[f]) { o.v = voice(f, { bus, gain: 0, loop: true, offset: o.off ?? Math.random() * 20, ev: 'spot-on' }); o.idle = 0; } else if (g > .001 && !BUF[f]) want(f);
    o.pan = cam ? panOf(x, y, z, d, o.ref || 2, cam) : 0; if (!o.v) return; ramp(o.v.g.gain, g, tc); if (o.v.p) ramp(o.v.p.pan, o.pan, .08); o.g = g; o.d = d;
    if (g <= .001) { o.idle = (o.idle || 0) + .1; if (o.idle > 2) { stop(o.v, .1); lg('spot-off', { k: o.k }); o.v = null; } } else o.idle = 0; }
  /* ---- footsteps ---- */
  const ST = { ph: null, n: 0, landT: 0 };
  function steps(dt, W) { ST.landT -= dt; const pip = W.pip, act = pip.userData.act;
    if (!W.lastMoving || W.air || W.pop || W.knock || act === 'roll' || act === 'hurt' || W.dashT > 0) { ST.ph = null; return; }
    const ph = Math.floor((W.gait || 0) * 9 / Math.PI);   // Pip's legs swing on sin(9 t): a foot comes down each half swing
    if (ST.ph === null) { ST.ph = ph; return; } if (ph === ST.ph) return; ST.ph = ph; if (ST.landT > 0) return;
    let s = W.groundAt ? W.groundAt(pip.position.x, pip.position.z) : 'grass'; if (!BY['step_' + s]) s = 'grass';
    let n = Math.floor(Math.random() * 3); if (n === ST.n) n = (n + 1) % 3; ST.n = n; const f = filesOf('step_' + s)[n] || filesOf('step_' + s)[0];
    voice(f, { bus: 'steps', gain: (.85 + Math.random() * .3) * (BY['step_' + s].gain || 1), rate: 1 + (Math.random() * 2 - 1) * CFG.wobble, ev: 'step', extra: { s } }); }
  /* ---- the level ---- */
  let LV = null, tk = 0; const BUGS = new Map();
  function enter(W) { for (const v of [...VO]) if (v.loop && (!bed || v !== bed.v)) stop(v, .3); BUGS.clear(); LV = W;
    // a builder room has no list of placed sounds: its torches crackle
    if (!(W.sounds && W.sounds.length) && W.flames && W.flames.length) W.sounds = W.flames.map(fl => { const p = fl.getWorldPosition(new THREE.Vector3()); return { k: 'spot_torch', x: p.x, y: p.y, z: p.z, ref: 1.6, max: 10 }; });
    for (const o of W.sounds || []) o.v = null;
    bedTo(W.bed || BEDS[W.journey] || (W.type && W.type.bed) || 'amb_meadow', bed ? XF : 1.5); lg('enter', { id: W.id, bed: bedWant }); }
  function world(W, cam) { if (++tk % 3) return; const P = { x: W.pip.position.x, y: W.py ?? W.pip.position.y, z: W.pip.position.z };
    if (cam) { cam.updateMatrixWorld(); const e = cam.matrixWorld.elements; R.x = e[0]; R.y = e[1]; R.z = e[2]; }   // the camera's right, as it points now
    for (const o of W.sounds || []) place(o, o.x, o.y ?? 0, o.z, P, cam, 'amb', .15);
    // the nearest two live Thornbugs within 8 m chitter
    const near = []; (W.foes || []).forEach((f, i) => { if (!/thornbug/.test(f.k || '') || !f.m.visible || f.poof !== undefined) return; const d = Math.hypot(f.m.position.x - P.x, f.m.position.z - P.z); if (d < 9) near.push([d, i]); });
    near.sort((a, b) => a[0] - b[0]); const keep = new Set(near.slice(0, 2).map(q => q[1]));
    for (const i of keep) if (!BUGS.has(i)) BUGS.set(i, { k: 'thornbug', ref: 1.5, max: 8, v: null, off: i * 1.7 });
    for (const [i, o] of BUGS) { const f = W.foes[i]; o.gone = !keep.has(i); place(o, f.m.position.x, f.m.position.y + .4, f.m.position.z, P, cam, 'sfx', .1); if (o.gone && !o.v) BUGS.delete(i); } }
  /* ---- the moments ---- */
  const CV = []; let lastCoin = -9, swingN = 0;
  function play(id, o = {}) { const S = BY[id]; if (!S) { lg(id, { none: 1 }); return null; } const fs = S.files, f = o.take !== undefined ? fs[o.take % fs.length] : fs[Math.floor(Math.random() * fs.length)];
    return voice(f, { bus: o.bus || 'sfx', gain: (S.gain || 1) * (o.gain ?? 1), rate: o.rate || 1, pan: o.pan || 0, ev: id }); }
  function ev(name, o = {}) { if (!ctx) return; try {
      if (name === 'coin') { const t = ctx.currentTime; for (let i = CV.length - 1; i >= 0; i--) if (CV[i].dead || t - CV[i].t > 1.8) CV.splice(i, 1); const fast = t - lastCoin < .3; lastCoin = t;
        while (CV.length >= (fast ? 1 : 2)) stop(CV.shift(), fast ? .04 : .06); const v = play('coin', { gain: fast ? .8 : 1 }); if (v) CV.push(v); return; }
      if (name === 'land') { const vy = o.vy || 0; if (vy > -CFG.land_min_fall) return; ST.landT = .14; play('land', { gain: clamp((-vy - 3) / 7, .45, 1) }); return; }
      if (name === 'swing') { play('swing', { take: swingN++, rate: 1 + (Math.random() * 2 - 1) * .03 }); return; }
      if (name === 'find') { const k = o.k; if (k === 'heart') return play('heart'); if (KEYS.has(k)) { duck(-9, 3.5, 2.5); return play('find_big'); } return play('find_small'); }
      play(name, o); } catch (e) { if (ERR.length < 50) ERR.push('ev ' + name + ' ' + e.message); } }
  function tick(dt, W, cam) { if (!ctx || !W) return; try { if (W !== LV) enter(W); steps(dt, W); world(W, cam); pump(); } catch (e) { if (ERR.length < 50) ERR.push('tick ' + e.message); } }
  /* ---- the first touch starts it all; a locked screen or hidden tab pauses it ---- */
  function unlock() { if (ctx) { if (ctx.state !== 'running' && !document.hidden) ctx.resume(); return; } if (!D) return;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    try { ctx = new AC({ latencyHint: 'interactive' }); } catch (e) { try { ctx = new AC(); } catch (e2) { return; } }
    graph(); ctx.resume(); lg('start', { state: ctx.state, rate: ctx.sampleRate });
    // small sounds first, then the bed, then the music
    const all = Object.keys(FILES), music = filesOf(MUSIC); all.sort((a, b) => (music.includes(a) - music.includes(b)) || (FILES[a].length - FILES[b].length)); all.forEach(want);
    if (LV) enter(LV); setInterval(() => { try { pump(); } catch (e) {} }, 1000); }
  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', () => { if (!ctx) return; if (document.hidden) { ctx.suspend(); lg('suspend'); } else { ctx.resume(); lg('resume'); } });
    addEventListener('pagehide', () => { if (ctx) ctx.suspend(); });
    for (const k of ['pointerdown', 'keydown', 'touchstart']) addEventListener(k, unlock, true);
    addEventListener('keydown', e => { if (e.code === 'KeyM' && !e.repeat && D) cycle(); });
  }
  // the effects on or off (the game's Options): steps and every one-shot; the music and the places stay
  const sfxGain = v => { sfxOn = !!v; if (ctx) ramp(N.sfx.gain, sfxOn ? 1 : 0, .05); };
  const api = { log: LOG, counts: COUNT, errors: ERR, MUSG, ev, play, cycle, setLevel, sfxGain, level: () => lvl, ctx: () => ctx, buf: f => BUF[f],
    state: () => ({ ctx: ctx && ctx.state, level: lvl, bed: bed && bed.id, decoded: Object.keys(BUF).length, files: Object.keys(FILES).length, pending: Object.keys(PEND).length,
      voices: [...VO].filter(v => !v.dead).map(v => [v.f, +v.g.gain.value.toFixed(3)]), spots: (LV?.sounds || []).map(o => [o.k, o.v ? 1 : 0, +(o.g || 0).toFixed(3), +(o.d || 0).toFixed(1), +(o.pan || 0).toFixed(2)]),
      bugs: [...BUGS].map(([i, o]) => [i, o.v ? 1 : 0, +(o.g || 0).toFixed(3)]), music: { on: MU.on, passes: MU.n }, errors: ERR.length }) };
  return { on: !!D, ev, tick, enter, unlock, cycle, setLevel, level: () => lvl, set onLevel(f) { onLevel = f; }, api };
})();
