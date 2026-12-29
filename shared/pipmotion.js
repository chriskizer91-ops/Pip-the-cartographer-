/* ======================= shared/pipmotion.js =======================
   How Pip moves. src/app.js builds him (makePip); this file poses him every frame.

   How it works, in one breath: every pose is a list of a few plain targets (where each paw and boot is, which way the blade
   points, how the body, head and tail turn, how far the hips drop). Walking, jumping and each move only say where those targets
   should be; one solver at the end bends the arms and legs to reach them. So a planted boot stays planted, poses blend
   without popping, and springs can add the follow-through (tail, ears, hair, scarf end, satchel, squash and stretch).

   Lengths are metres in Pip's own space: feet at y = 0, he faces +z, his sword paw (handL) is on the -x side, his free paw
   (handR) and the satchel are on the +x side. Paw targets are given as if his body stood upright; they turn with it.
   Turns are radians: body [bend forward +, turn, lean]; the same for the head, on top of the body.

   PIPMOTION.play(pip, name)   starts a move:
     attack .38 s (hits .14)   attack2 .38 (hits .14, back-hand)   attack3 .55 (hits .24, spin)   dashatk .45   airatk .5 (sword down)
     throw .4 (lets go .18)    plant 1.2   read 1.0   roll .62   jump .75   hurt .55   victory 1.15
     block   lasts while pip.userData.blocking   glide   lasts while pip.userData.gliding
     land    a landing dip; never holds him up
     idle / run / walk   the loop a viewer shows; look, map, scratch, tap, shoulder, sit   the little idles, on demand
   PIPMOTION.anim(pip, t, moving, dt)   once a frame (it is pip.userData.anim).
   PIPMOTION.DUR[name]   how long a move lasts.
   What the game tells him, all optional (shared/play.js sets them just before anim):
     userData.W      the world: air, vy, flip, dashT, hearts, foes, npcs, pop, surfAt are read, never written
     userData.speed  metres per second along the ground;   userData.steer, sx, sz   whether, and which way, he is being steered
   What he tells the game: userData.steps counts his footfalls; userData.onStep(side, speed) and userData.onLand(fallSpeed). */
const PIPMOTION = (() => {
  const V3 = THREE.Vector3, Q = THREE.Quaternion, PI = Math.PI, TAU = PI * 2;
  const cl = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, mix = (a, b, k) => a + (b - a) * k;
  const st = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
  const wrap = a => a - TAU * Math.floor((a + PI) / TAU), frac = x => x - Math.floor(x);
  /* ---------- the targets: name -> [first slot, how many] ---------- */
  const CH = { body: [0, 3], head: [3, 3], tail: [6, 3], L: [9, 3], bl: [12, 3], ed: [15, 3], R: [18, 3], fL: [21, 3], fR: [24, 3], hip: [27, 3], root: [30, 3], sq: [33, 1], ear: [34, 2], po: [36, 2], tk: [38, 1] }, N = 39;
  // standing at ease, the sword held low in front of him
  const STAND = { body: [0, 0, 0], head: [0, 0, 0], tail: [0, 0, 0], L: [-.5, .84, .1], bl: [-.14, .4, .9], ed: [1, 0, 0], R: [.5, .8, .03], fL: [-.19, 0, 0], fR: [.19, 0, .02], hip: [0, 0, 0], root: [0, 0, 0], sq: [0], ear: [0, 0], po: [0, 0], tk: [0] };
  const pose = (o, base = STAND) => { const a = new Float32Array(N); for (const k in CH) (o[k] || base[k] || STAND[k]).forEach((v, i) => a[CH[k][0] + i] = v); return a; };
  const P_STAND = pose({});
  /* ---------- in the air: on the way up, at the top, on the way down ---------- */
  const P_RISE = pose({ body: [.02, .18, 0], head: [-.2, -.12, 0], tail: [-.5, 0, 0], L: [-.62, .92, -.22], bl: [-.35, .05, -.93], R: [.68, 1.44, .16], fL: [-.18, .02, -.22], fR: [.19, .3, .2], ear: [-.35, 0], po: [0, .4] });
  const P_TOP = pose({ body: [.2, .05, 0], head: [-.06, 0, 0], tail: [.1, .1, 0], L: [-.7, 1.18, -.02], bl: [-.7, .3, -.2], R: [.68, 1.3, .14], fL: [-.2, .26, -.04], fR: [.2, .32, .16], ear: [0, .1], po: [.5, .5] });
  const P_FALL = pose({ body: [.14, 0, 0], head: [.16, 0, 0], tail: [.55, 0, 0], L: [-.7, 1.46, .02], bl: [-.72, .62, .1], R: [.7, 1.48, .06], fL: [-.22, .1, .2], fR: [.22, .03, -.08], ear: [.25, .22], po: [.8, .8] });
  const P_TUCK = pose({ body: [1.0, 0, 0], head: [.75, 0, 0], tail: [1.0, -.5, 0], L: [-.44, .82, .3], bl: [-.25, .8, -.55], R: [.38, .76, .36], fL: [-.16, .5, .24], fR: [.16, .5, .24], ear: [-1.8, -.1], tk: [.8] });
  const P_DASH = pose({ body: [.78, .12, 0], head: [-.62, -.1, 0], tail: [-.45, 0, 0], L: [-.6, 1.0, -.34], bl: [-.22, .42, -.88], R: [.56, 1.02, -.34], fL: [-.16, .2, -.42], fR: [.17, .06, .26], hip: [0, -.07, .04], ear: [-.7, 0] });
  const P_DASHAIR = pose({ body: [.95, .1, 0], head: [-.75, -.1, 0], tail: [-.4, 0, 0], L: [-.62, 1.02, -.34], bl: [-.22, .42, -.88], R: [.36, 1.42, .3], fL: [-.16, .16, -.4], fR: [.16, .3, -.26], ear: [-.7, 0] });
  const P_SPLASH = pose({ body: [-.12, 0, 0], head: [-.2, 0, 0], tail: [.7, 0, 0], L: [-.62, 1.6, .05], bl: [-.5, .85, .1], R: [.62, 1.6, .05], fL: [-.26, .12, .2], fR: [.26, .16, -.12], ear: [.3, .3], po: [.8, .8] });
  const P_SIT = pose({ body: [-.1, 0, 0], head: [.06, 0, 0], tail: [.25, .5, 0], L: [-.36, .86, .3], bl: [.9, .12, .42], ed: [0, 0, 1], R: [.5, .8, .2], fL: [-.24, .02, .5], fR: [.26, .02, .47], hip: [0, -.44, -.04] });
  const P_TEETER = pose({ body: [.2, 0, 0], head: [.12, 0, 0], tail: [.5, 0, 0], L: [-.72, 1.36, .05], bl: [-.8, .5, .2], R: [.72, 1.36, .05], fL: [-.17, 0, .04], fR: [.22, .16, -.16], hip: [0, -.02, -.03], ear: [.15, .25], po: [.8, .8] });
  const P_SKID = pose({ body: [-.26, -.15, 0], head: [.2, .1, 0], tail: [.35, 0, 0], L: [-.64, 1.0, .12], bl: [-.6, .35, .7], R: [.66, 1.05, .16], fL: [-.2, 0, .3], fR: [.21, 0, -.06], hip: [0, -.07, -.09], ear: [.25, 0] });
  // on a ladder (W.climb, shared/climb.js): close to the rungs, looking up it; and hauling himself over the top
  const P_CLIMB = pose({ body: [.1, 0, 0], head: [-.3, 0, 0], tail: [.3, 0, 0], L: [-.27, 1.4, .42], bl: [-.42, -.72, -.56], ed: [1, 0, 0], R: [.27, 1.4, .42], fL: [-.17, .2, .26], fR: [.17, .2, .26], ear: [-.1, 0], po: [.35, .35] });
  const P_HAUL = pose({ body: [.62, 0, 0], head: [-.3, 0, 0], tail: [-.1, 0, 0], L: [-.4, .8, .36], bl: [-.7, .1, .7], R: [.4, .8, .36], fL: [-.17, .02, -.16], fR: [.19, .42, .3], hip: [0, -.05, .04], ear: [-.3, 0], po: [.6, .6] });
  /* the ladder's rungs are .45 m apart. Each paw and boot holds a rung while he passes it, then reaches for the next but one;
     s: metres up the ladder; o: when in the round this one lets go; hi: how high above his feet it takes hold */
  function rungs(X, i, s, o, hi) { const f = frac(s / .9 + o), e = f < .5 ? 0 : (f - .5) * 2, k = e * e * (3 - 2 * e); X[i + 1] = f < .5 ? hi - f * .9 : hi - .45 + .45 * k; X[i + 2] -= .15 * Math.sin(PI * e); return e; }
  /* ---------- the moves: for each target, [time, value] keys. A target a move does not name keeps doing what it was doing. ---------- */
  const hold = v => [[0, v]];
  const ACTS = {
    // forehand: up and back on the sword side, a fast cut down across the front with a step, and the body follows it round
    attack: { dur: .38, face: 'determined', cut: [.05, .24], blend: .05, tr: {
      body: [[.045, [-.06, -.62, .04]], [.1, [.1, -.18, 0]], [.14, [.18, .3, 0]], [.21, [.2, .66, .04]], [.38, [.12, .58, .02]]], head: [[.045, [0, .45, 0]], [.14, [-.08, -.2, 0]], [.21, [-.12, -.46, 0]], [.38, [-.06, -.4, 0]]],
      L: [[.045, [-.62, 1.52, -.14]], [.09, [-.5, 1.58, .2]], [.14, [-.18, 1.26, .42]], [.19, [-.02, 1.0, .33]], [.26, [.0, .92, .3]], [.38, [-.02, .95, .3]]],
      bl: [[.045, [-.4, .72, -.62]], [.09, [-.3, .85, .4]], [.14, [.12, .15, 1]], [.19, [.86, -.3, .45]], [.26, [.95, -.35, -.02]], [.38, [.95, -.28, .05]]], ed: [[0, [.75, -.65, 0]], [.14, [.75, -.65, 0]], [.2, [.45, -.6, -.65]]],
      R: [[.045, [.44, 1.02, .34]], [.16, [.66, 1.02, -.22]], [.38, [.62, .98, -.16]]], tail: [[.045, [.1, -.35, 0]], [.18, [.25, .5, 0]], [.38, [.15, .3, 0]]],
      fR: [[.03, [.19, .03, .02]], [.08, [.2, .09, .2]], [.13, [.21, 0, .33]], [.38, [.21, 0, .33]]], fL: [[.05, [-.19, 0, -.1]], [.38, [-.2, 0, -.17]]], hip: [[.045, [0, -.03, -.04]], [.14, [0, -.07, .1]], [.38, [0, -.06, .09]]], ear: hold([-.25, 0]), sq: [[.045, [.03]], [.14, [-.03]], [.3, [0]]] } },
    // back-hand: from where the first cut ended, rising back across to the sword side, stepping through
    attack2: { dur: .38, face: 'determined', cut: [.04, .25], blend: .05, tr: {
      body: [[.04, [.12, .8, .03]], [.1, [.12, .3, 0]], [.14, [.1, -.08, 0]], [.21, [.02, -.66, -.06]], [.38, [.04, -.56, -.03]]], head: [[.04, [0, -.55, 0]], [.14, [0, .05, 0]], [.21, [0, .5, .04]], [.38, [0, .44, 0]]],
      L: [[.04, [-.04, .98, .3]], [.1, [-.12, 1.12, .4]], [.14, [-.38, 1.26, .42]], [.2, [-.72, 1.36, .05]], [.28, [-.7, 1.38, -.12]], [.38, [-.68, 1.28, -.1]]],
      bl: [[.04, [.95, -.18, -.25]], [.1, [.72, 0, .7]], [.14, [-.05, .14, 1]], [.2, [-.9, .36, .1]], [.28, [-.78, .46, -.5]], [.38, [-.72, .5, -.45]]], ed: [[0, [-1, .25, 0]], [.14, [-1, .25, 0]], [.22, [-.3, .3, -.9]]],
      R: [[.04, [.62, 1.0, -.18]], [.14, [.6, 1.1, .1]], [.21, [.5, 1.0, .3]], [.38, [.52, .96, .24]]], tail: [[.04, [.1, .5, 0]], [.18, [.25, -.5, 0]], [.38, [.15, -.3, 0]]],
      fL: [[.02, [-.2, .02, -.12]], [.08, [-.2, .1, .1]], [.13, [-.21, 0, .3]], [.38, [-.21, 0, .3]]], fR: [[.04, [.2, 0, .06]], [.38, [.21, 0, -.14]]], hip: [[.04, [0, -.05, 0]], [.14, [0, -.06, .1]], [.38, [0, -.05, .08]]], ear: hold([-.25, 0]) } },
    // the finish: coil low, one full turn with the blade out, land wide and hold the pose for a breath
    attack3: { dur: .55, face: 'determined', cut: [.05, .4], blend: .06, tr: {
      root: [[0, [0, 0, 0]], [.05, [0, -.12, 0]], [.33, [0, TAU, 0]], [.55, [0, TAU, 0]]],
      body: [[.05, [.24, -.6, .04]], [.16, [.12, -.32, .1]], [.26, [.1, 0, .06]], [.35, [.26, .52, 0]], [.55, [.18, .46, 0]]], head: [[.05, [-.1, .5, 0]], [.16, [-.05, .5, 0]], [.35, [-.18, -.36, 0]], [.55, [-.1, -.3, 0]]],
      L: [[.05, [-.6, 1.0, -.2]], [.14, [-.74, 1.08, .02]], [.24, [-.7, 1.08, .16]], [.32, [-.36, 1.05, .42]], [.38, [-.08, .95, .32]], [.55, [-.06, .94, .32]]],
      bl: [[.05, [-.65, -.1, -.75]], [.14, [-.98, 0, -.1]], [.24, [-.9, -.05, .4]], [.32, [-.1, -.1, 1]], [.38, [.85, -.22, .5]], [.55, [.92, -.24, .3]]], ed: [[0, [.4, 0, 1]], [.24, [.6, 0, .9]], [.34, [1, -.1, 0]]],
      R: [[.05, [.42, 1.04, .32]], [.16, [.74, 1.2, .02]], [.26, [.72, 1.2, -.08]], [.35, [.64, 1.14, -.26]], [.55, [.62, 1.06, -.22]]], tail: [[.05, [.1, -.4, 0]], [.2, [.55, -.5, 0]], [.36, [.35, .6, 0]], [.55, [.2, .3, 0]]],
      fL: [[.05, [-.2, 0, -.06]], [.14, [-.12, .05, 0]], [.28, [-.14, .05, 0]], [.34, [-.26, 0, -.24]], [.55, [-.26, 0, -.24]]], fR: [[.05, [.2, 0, .1]], [.14, [.26, .16, -.1]], [.25, [.26, .16, .02]], [.33, [.25, 0, .33]], [.55, [.25, 0, .33]]],
      hip: [[.05, [0, -.12, 0]], [.16, [0, .05, 0]], [.25, [0, .06, 0]], [.35, [0, -.13, .06]], [.55, [0, -.1, .05]]], ear: [[0, [-.5, 0]], [.35, [-.4, 0]], [.55, [0, 0]]], sq: [[.05, [-.07]], [.18, [.06]], [.35, [-.08]], [.45, [0]]] } },
    // a long low thrust while the dash carries him
    dashatk: { dur: .45, face: 'determined', cut: [0, .14], blend: .05, tr: {
      body: [[.03, [.3, -.45, 0]], [.09, [.62, .42, 0]], [.28, [.58, .4, 0]], [.45, [.16, .2, 0]]], head: [[.03, [-.2, .3, 0]], [.09, [-.52, -.35, 0]], [.28, [-.5, -.32, 0]], [.45, [-.1, -.15, 0]]],
      L: [[.03, [-.6, 1.1, -.12]], [.09, [-.2, 1.34, .38]], [.28, [-.2, 1.34, .38]], [.45, [-.42, 1.02, .24]]], bl: [[.03, [-.1, .4, .9]], [.09, [-.2, .5, .84]], [.28, [-.2, .5, .84]], [.45, [-.05, .3, .95]]], ed: hold([.8, -.5, 0]),
      R: [[.03, [.5, 1.05, .2]], [.1, [.6, 1.08, -.32]], [.3, [.6, 1.08, -.32]], [.45, [.58, .95, -.1]]], fL: [[.03, [-.17, .06, -.2]], [.1, [-.16, .1, -.44]], [.28, [-.16, .06, -.42]], [.45, [-.19, 0, -.16]]], fR: [[.03, [.18, .06, .16]], [.1, [.18, 0, .34]], [.3, [.18, 0, .34]], [.45, [.19, 0, .2]]],
      hip: [[.03, [0, -.06, 0]], [.1, [0, -.12, .1]], [.3, [0, -.11, .1]], [.45, [0, -.04, .04]]], tail: hold([-.4, 0, 0]), ear: [[0, [-.75, 0]], [.3, [-.6, 0]], [.45, [-.1, 0]]], sq: [[.08, [.06]], [.3, [0]]] } },
    // both paws bring the sword overhead, then it points straight down and he drops on it. On the ground the same move ends kneeling on it.
    airatk: { dur: .5, face: 'determined', cut: [0, .24], blend: .05, air: true, tr: {
      body: [[.07, [-.3, 0, 0]], [.16, [.3, 0, 0]], [.5, [.26, 0, 0]]], head: [[.07, [-.12, 0, 0]], [.16, [.05, 0, 0]], [.5, [.08, 0, 0]]], L: [[.07, [-.24, 1.5, .33]], [.13, [-.2, 1.4, .4]], [.19, [-.12, 1.06, .4]], [.5, [-.12, 1.04, .4]]],
      bl: [[.06, [0, .85, -.5]], [.1, [0, .9, .5]], [.14, [0, .1, 1]], [.19, [0, -.98, .18]], [.5, [0, -.98, .16]]], ed: hold([1, 0, 0]), R: [[.07, [.2, 1.5, .34]], [.13, [.16, 1.4, .4]], [.19, [.1, 1.12, .41]], [.5, [.1, 1.1, .41]]],
      fL: [[.08, [-.18, .12, -.24]], [.18, [-.2, .34, .06]], [.5, [-.2, .32, .04]]], fR: [[.08, [.18, .14, -.18]], [.18, [.2, .28, -.12]], [.5, [.2, .26, -.12]]], tail: [[.08, [-.3, 0, 0]], [.2, [.7, 0, 0]]], ear: [[.08, [-.3, 0]], [.2, [.05, .15]]], sq: [[.08, [.05]], [.2, [.05]]] },
      ground: { body: hold([.42, 0, 0]), head: hold([-.22, 0, 0]), fL: hold([-.21, 0, -.26]), fR: hold([.22, 0, .22]), hip: hold([0, -.17, .02]), sq: hold([0]), tail: hold([.3, 0, 0]) } },
    // overarm with the free paw, stepping into it
    throw: { dur: .4, face: 'determined', blend: .05, tr: {
      body: [[.07, [-.12, .66, .1]], [.13, [.02, .3, 0]], [.18, [.16, -.28, -.04]], [.25, [.22, -.52, -.04]], [.4, [.1, -.3, 0]]], head: [[.07, [0, -.5, 0]], [.18, [-.1, .2, 0]], [.25, [-.14, .4, 0]], [.4, [-.05, .24, 0]]],
      R: [[.07, [.68, 1.46, -.2]], [.13, [.6, 1.62, .06]], [.18, [.36, 1.48, .36]], [.25, [.1, 1.02, .36]], [.4, [.28, .94, .3]]], L: [[.07, [-.52, 1.02, .34]], [.2, [-.66, 1.0, -.1]], [.4, [-.58, .9, 0]]], bl: [[.07, [-.2, .4, .9]], [.2, [-.4, .3, .8]]], po: hold([0, .8]),
      fL: [[.03, [-.19, .04, 0]], [.09, [-.2, .1, .18]], [.15, [-.2, 0, .32]], [.4, [-.2, 0, .32]]], fR: hold([.2, 0, -.12]), hip: [[.07, [0, 0, -.06]], [.18, [0, -.06, .09]], [.4, [0, -.05, .07]]], tail: [[.07, [.1, .4, 0]], [.2, [.2, -.4, 0]]], ear: hold([-.2, 0]) } },
    // guard: free arm across the front, weight low, sword cocked behind
    block: { dur: 1e9, face: 'determined', blend: .07, loop: 'blocking', tr: {
      body: hold([.2, -.5, 0]), head: hold([-.12, .45, 0]), R: hold([.24, 1.2, .43]), L: hold([-.7, 1.12, -.12]), bl: hold([-.35, .8, -.35]), fR: hold([.21, 0, .22]), fL: hold([-.22, 0, -.2]), hip: hold([0, -.1, 0]), tail: hold([.2, .3, 0]), ear: hold([-.45, 0]), po: hold([0, .5]) } },
    // hanging from the wind: free paw high, legs trailing
    glide: { dur: 1e9, face: 'happy', blend: .12, loop: 'gliding', air: true, tr: {
      body: hold([.3, -.12, 0]), head: hold([-.22, .08, 0]), R: hold([.7, 1.46, .1]), L: hold([-.74, 1.24, -.06]), bl: hold([-.88, .18, -.42]), fL: hold([-.17, .12, -.3]), fR: hold([.17, .2, -.24]), tail: hold([.15, 0, 0]), ear: hold([-.5, 0]), po: hold([.6, .6]) } },
    // the spyglass comes out of the satchel, goes down on the pin, and he bends to look through it
    plant: { dur: 1.2, face: 'happy', blend: .1, prop: 'glass', tr: {
      body: [[.16, [.14, -.35, -.04]], [.4, [.04, 0, 0]], [.56, [.44, .05, 0]], [.72, [.4, .05, 0]], [.95, [.5, .04, 0]], [1.12, [.46, .04, 0]], [1.2, [.1, 0, 0]]], head: [[.16, [.3, -.25, 0]], [.4, [-.05, 0, 0]], [.56, [.05, 0, 0]], [.95, [-.02, 0, -.14]], [1.12, [-.02, 0, -.14]], [1.2, [0, 0, 0]]],
      R: [[.16, [.42, .8, .24]], [.38, [.4, 1.42, .34]], [.56, [.14, 1.04, .4]], [.72, [.14, 1.04, .4]], [.95, [.16, 1.22, .42]], [1.12, [.16, 1.22, .42]], [1.2, [.4, .9, .25]]], L: hold([-.62, .9, -.02]), bl: hold([-.4, .1, .9]),
      fR: [[.3, [.2, 0, .02]], [.42, [.21, .08, .16]], [.52, [.22, 0, .28]], [1.2, [.22, 0, .28]]], fL: hold([-.2, 0, -.12]), hip: [[.3, [0, 0, 0]], [.56, [0, -.1, .06]], [1.12, [0, -.1, .06]], [1.2, [0, -.02, .02]]], tail: [[.4, [.1, .25, 0]], [.6, [.3, -.25, 0]], [.8, [.3, .3, 0]], [1, [.3, -.3, 0]], [1.2, [.1, 0, 0]]], ear: [[0, [0, 0]], [.6, [.12, .12]]] } },
    // the map held up in the free paw, a tilt of the head, a nod
    read: { dur: 1.0, face: 'neutral', blend: .12, prop: 'map', tr: {
      body: [[.15, [.02, .1, 0]], [.8, [.02, .1, 0]], [1, [0, 0, 0]]], head: [[.18, [.22, .22, .1]], [.45, [.22, .3, .12]], [.62, [.36, .3, .1]], [.74, [.2, .3, .1]], [1, [.05, .1, 0]]], R: [[.18, [.44, 1.12, .4]], [.8, [.44, 1.12, .4]], [1, [.42, .95, .28]]], L: hold([-.6, .86, -.04]), bl: hold([-.35, .1, .92]), ear: hold([.1, .1]) } },
    // a tight ball (see the roll's own turn and ground contact in anim)
    roll: { dur: .62, face: 'happy', blend: .07, ball: true, tr: {
      body: [[.07, [1.25, 0, 0]], [.46, [1.25, 0, 0]], [.62, [.3, 0, 0]]], head: [[.07, [.95, 0, 0]], [.44, [.95, 0, 0]], [.62, [-.1, 0, 0]]], L: [[.07, [-.46, .8, .3]], [.5, [-.46, .8, .3]], [.62, [-.54, .9, .2]]], bl: [[0, [-.22, .85, -.5]], [.48, [-.22, .85, -.5]], [.62, [-.3, .6, .6]]], R: [[.07, [.4, .74, .34]], [.5, [.4, .74, .34]], [.62, [.52, .86, .2]]],
      fL: [[.09, [-.15, .56, .2]], [.44, [-.15, .56, .2]], [.58, [-.2, 0, .2]]], fR: [[.09, [.15, .58, .2]], [.46, [.15, .58, .2]], [.6, [.2, 0, -.06]]], hip: [[.46, [0, 0, 0]], [.57, [0, -.12, 0]], [.62, [0, -.07, 0]]], tail: [[.07, [1.25, -.6, 0]], [.48, [1.25, -.6, 0]], [.62, [.1, 0, 0]]], ear: [[.07, [-2.0, -.1]], [.48, [-2.0, -.1]], [.62, [-.2, 0]]], tk: [[.07, [1]], [.46, [1]], [.6, [0]]] } },
    jump: { dur: .75, face: 'happy', blend: .07, tr: {} },              // the real jump is read from the world (see air below); on its own he hops on the spot
    // knocked back: head snaps, arms fly, he catches himself on the back foot
    hurt: { dur: .55, face: 'hurt', blend: .04, tr: {
      body: [[.06, [-.42, .16, .12]], [.2, [-.3, .1, .08]], [.36, [.2, 0, 0]], [.55, [.04, 0, 0]]], head: [[.06, [-.28, 0, .28]], [.16, [.22, 0, .2]], [.36, [.12, 0, .06]], [.55, [0, 0, 0]]], L: [[.06, [-.74, 1.22, .16]], [.22, [-.72, 1.12, .08]], [.55, [-.52, .88, .1]]], bl: [[.06, [-.75, .5, .4]], [.3, [-.5, .3, .8]], [.55, [-.14, .4, .9]]],
      R: [[.06, [.74, 1.34, .12]], [.22, [.7, 1.16, .1]], [.55, [.5, .84, .06]]], fL: [[.06, [-.22, .16, .24]], [.2, [-.22, .05, .12]], [.3, [-.21, 0, .06]], [.55, [-.19, 0, .02]]], fR: [[.05, [.2, 0, -.06]], [.12, [.22, .06, -.2]], [.2, [.22, 0, -.3]], [.55, [.2, 0, -.14]]], hip: [[.08, [0, -.02, -.1]], [.25, [0, -.1, -.1]], [.55, [0, -.01, -.02]]],
      tail: [[.06, [-.6, .3, 0]], [.3, [.4, 0, 0]], [.55, [0, 0, 0]]], ear: [[.06, [-.8, -.2]], [.4, [-.4, 0]], [.55, [0, 0]]], sq: [[.05, [-.08]], [.16, [.04]], [.3, [-.03]], [.45, [0]]] } },
    // a hop with a twirl, sword up, tail going; he drops it the moment you steer
    victory: { dur: 1.15, face: 'happy', blend: .07, wag: true, tr: {
      root: [[0, [0, 0, 0]], [.1, [0, -.2, 0]], [.5, [0, TAU, 0]], [1.15, [0, TAU, 0]]], hip: [[.1, [0, -.16, 0]], [.2, [0, .16, 0]], [.31, [0, .36, 0]], [.42, [0, .16, 0]], [.5, [0, -.08, 0]], [.6, [0, -.02, 0]], [1.15, [0, 0, 0]]],
      fL: [[.1, [-.2, 0, 0]], [.2, [-.18, .12, -.1]], [.31, [-.18, .44, -.16]], [.42, [-.18, .16, -.04]], [.5, [-.24, 0, -.02]], [1.15, [-.2, 0, 0]]], fR: [[.1, [.2, 0, 0]], [.2, [.18, .14, .06]], [.31, [.18, .5, .1]], [.42, [.2, .17, .08]], [.5, [.24, 0, .08]], [1.15, [.2, 0, .02]]],
      body: [[.1, [.2, -.2, 0]], [.3, [-.1, 0, 0]], [.52, [.02, 0, .06]], [.65, [-.1, 0, .07]], [1.02, [-.08, 0, .05]], [1.15, [0, 0, 0]]], head: [[.1, [.1, 0, 0]], [.3, [-.12, 0, 0]], [.6, [-.08, 0, .14]], [1.02, [-.06, 0, .14]], [1.15, [0, 0, 0]]],
      L: [[.1, [-.52, .82, .16]], [.24, [-.7, 1.36, .12]], [.34, [-.68, 1.5, .08]], [1.0, [-.68, 1.5, .08]], [1.15, [-.56, 1.1, .16]]], bl: [[.1, [-.3, .3, .9]], [.26, [-.5, .85, .2]], [.5, [-.28, 1, .06]], [1.0, [-.28, 1, .06]], [1.15, [-.2, .6, .7]]], R: [[.1, [.52, .82, .1]], [.3, [.7, 1.24, .02]], [.52, [.5, 1.0, .32]], [.62, [.48, 1.36, .3]], [.72, [.48, 1.18, .34]], [1.0, [.48, 1.22, .32]], [1.15, [.5, .9, .1]]],
      po: [[0, [.4, .2]]], ear: [[0, [0, .1]], [.3, [-.4, 0]], [.6, [.12, .2]], [1.15, [0, 0]]], sq: [[.1, [-.12]], [.2, [.1]], [.36, [.02]], [.5, [-.11]], [.62, [.04]], [.74, [0]]] } }
  };
  /* ---------- the little idles: same shape, and anything else he does ends them ---------- */
  const IDLES = {
    look: { dur: 3.0, blend: .3, tr: { head: [[.35, [0, .8, .05]], [1.1, [-.05, .85, .05]], [1.6, [0, -.7, -.05]], [2.5, [-.08, -.75, -.05]], [2.9, [0, 0, 0]]], body: [[.4, [0, .22, 0]], [1.1, [0, .24, 0]], [1.7, [0, -.2, 0]], [2.5, [0, -.22, 0]], [2.95, [0, 0, 0]]], ear: [[.3, [.15, .15]], [2.6, [.15, .15]], [3, [0, 0]]], L: [[.4, [-.52, .88, .12]], [2.8, [-.5, .84, .1]]] } },
    map: { dur: 4.4, blend: .3, prop: 'map', from: .75, to: 3.95, tr: { head: [[.4, [.34, -.2, 0]], [.75, [.34, -.2, 0]], [1.2, [.22, .2, .1]], [1.9, [.26, .34, .14]], [2.4, [-.14, .1, 0]], [2.9, [-.1, -.3, -.05]], [3.3, [.26, .26, .1]], [3.55, [.36, .24, .1]], [3.75, [.2, .2, .08]], [4.1, [.3, -.2, 0]], [4.4, [0, 0, 0]]],
      body: [[.5, [.1, -.22, -.03]], [1.2, [.02, .1, 0]], [3.7, [.02, .1, 0]], [4.05, [.08, -.2, -.03]], [4.4, [0, 0, 0]]], R: [[.45, [.42, .82, .22]], [.8, [.4, .78, .24]], [1.2, [.44, 1.12, .4]], [3.6, [.44, 1.12, .4]], [4.0, [.4, .8, .24]], [4.4, [.5, .8, .03]]], L: [[.4, [-.54, .82, .06]], [4, [-.54, .82, .06]]], bl: [[.5, [-.3, .05, .95]], [3.9, [-.3, .05, .95]], [4.4, [-.14, .4, .9]]], ear: [[1.2, [.1, .1]], [4, [0, 0]]] } },
    scratch: { dur: 2.2, blend: .25, itch: true, face: 'happy', tr: { head: [[.35, [.1, -.12, -.42]], [1.7, [.1, -.12, -.42]], [2.2, [0, 0, 0]]], body: [[.35, [.04, 0, -.1]], [1.7, [.04, 0, -.1]], [2.2, [0, 0, 0]]], R: [[.35, [.64, 1.56, .06]], [1.7, [.64, 1.56, .06]], [2.15, [.5, .82, .04]]], po: [[.3, [0, 1]], [1.8, [0, 1]], [2.2, [0, 0]]], hip: [[.4, [-.03, 0, 0]], [1.7, [-.03, 0, 0]], [2.2, [0, 0, 0]]] } },
    tap: { dur: 3.0, blend: .25, tap: true, face: 'smug', tr: { body: [[.4, [-.04, .12, .06]], [2.6, [-.04, .12, .06]], [3, [0, 0, 0]]], head: [[.4, [0, -.2, -.1]], [1.4, [0, -.25, -.1]], [1.8, [-.08, .3, .06]], [2.6, [-.08, .3, .06]], [3, [0, 0, 0]]], R: [[.4, [.47, .86, .16]], [2.6, [.47, .86, .16]], [3, [.5, .8, .03]]], po: [[.4, [0, .7]], [2.6, [0, .7]], [3, [0, 0]]], hip: [[.4, [-.035, -.005, 0]], [2.6, [-.035, -.005, 0]], [3, [0, 0, 0]]], fR: [[.35, [.24, 0, .14]], [2.7, [.24, 0, .14]], [3, [.19, 0, .02]]] } },
    shoulder: { dur: 3.6, blend: .3, tr: { L: [[.3, [-.62, 1.0, .28]], [.65, [-.56, 1.16, .26]], [3, [-.56, 1.16, .26]], [3.6, [-.5, .84, .1]]], bl: [[.3, [-.45, .75, .5]], [.7, [-.6, .72, -.38]], [3, [-.6, .72, -.38]], [3.35, [-.45, .8, .4]], [3.6, [-.14, .4, .9]]], ed: [[0, [1, 0, 0]], [.7, [.5, 0, -.9]], [3, [.5, 0, -.9]], [3.6, [1, 0, 0]]], body: [[.6, [-.05, -.12, .04]], [3, [-.05, .1, .04]], [3.6, [0, 0, 0]]], head: [[.8, [-.05, .5, .06]], [1.7, [-.05, .5, .06]], [2.2, [-.1, -.4, 0]], [3, [-.08, -.4, 0]], [3.6, [0, 0, 0]]], hip: [[.7, [.03, 0, 0]], [3, [.03, 0, 0]], [3.6, [0, 0, 0]]] } }
  };
  const IDLE_NAMES = Object.keys(IDLES), IDLE_WAIT = 6, SIT_WAIT = 60, BELLY = .9;
  const DUR = {}; for (const [n, A] of Object.entries(ACTS)) DUR[n] = A.dur;
  DUR.land = .22;
  /* keys -> curves: smooth through every key, never past one (so a paw never swings through him between two good poses) */
  function compile(tr) {
    return Object.entries(tr).filter(([k]) => CH[k]).map(([k, keys]) => {
      const n = CH[k][1], T = Float32Array.from(keys, q => q[0]), V = keys.map(q => Float32Array.from(q[1])), M = keys.map(() => new Float32Array(n));
      for (let i = 1; i < keys.length - 1; i++) for (let c = 0; c < n; c++) { const h0 = T[i] - T[i - 1], h1 = T[i + 1] - T[i], d0 = (V[i][c] - V[i - 1][c]) / h0, d1 = (V[i + 1][c] - V[i][c]) / h1;
        M[i][c] = d0 * d1 <= 0 ? 0 : 3 * (h0 + h1) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1); }
      return { at: CH[k][0], n, k, T, V, M };
    });
  }
  for (const A of [...Object.values(ACTS), ...Object.values(IDLES)]) { A.c = compile(A.tr); if (A.ground) A.g = compile(A.ground); }
  function readCurves(cs, t, X, skipLegs) {
    for (const c of cs) {
      if (skipLegs && (c.k === 'fL' || c.k === 'fR' || c.k === 'hip')) continue;
      const { T, V, M, n, at } = c, last = T.length - 1; let i = 0; while (i < last && t >= T[i + 1]) i++;
      if (i === last || t <= T[0]) { const v = V[t <= T[0] ? 0 : last]; for (let j = 0; j < n; j++) X[at + j] = v[j]; continue; }
      const h = T[i + 1] - T[i], s = (t - T[i]) / h, s2 = s * s, s3 = s2 * s, a = 2 * s3 - 3 * s2 + 1, b = (s3 - 2 * s2 + s) * h, d = -2 * s3 + 3 * s2, e = (s3 - s2) * h;
      for (let j = 0; j < n; j++) X[at + j] = a * V[i][j] + b * M[i][j] + d * V[i + 1][j] + e * M[i + 1][j];
    }
  }
  const lay = (X, P, k) => { for (let i = 0; i < N; i++) X[i] += (P[i] - X[i]) * k; };

  /* ---------- the solver: targets -> joints ---------- */
  const NAMES = ['body', 'head', 'tail', 'armL', 'elbowL', 'handL', 'armR', 'elbowR', 'handR', 'legL', 'kneeL', 'legR', 'kneeR'];
  const eu = new THREE.Euler(), a1 = new V3(), a2 = new V3(), a3 = new V3(), a4 = new V3(), a5 = new V3(), q1 = new Q(), q2 = new Q(), q3 = new Q(), m4 = new THREE.Matrix4(), IDQ = new Q();
  const BASEQ = new Q().setFromAxisAngle(new V3(1, 0, 0), 1).invert();       // the blade's resting turn in his paw, undone
  /* two bones reach for a point, bending toward `pole`. up, lo: the bones at rest; out: the first joint's turn and the second's, on top of it */
  function reach(S, up, lo, tx, ty, tz, pole, o1, o2) {
    const A = up.length(), B = lo.length(), d = a1.set(tx - S.x, ty - S.y, tz - S.z); let L = d.length(); if (L < 1e-4) { d.set(0, -1, 0); L = 1; } d.divideScalar(L);
    L = cl(L, Math.abs(A - B) + .012, (A + B) * .997); const x = (A * A - B * B + L * L) / (2 * L), h = Math.sqrt(Math.max(0, A * A - x * x));
    a2.copy(pole).addScaledVector(d, -pole.dot(d)); if (a2.lengthSq() < 1e-6) a2.set(0, 0, 1).addScaledVector(d, -d.z); a2.normalize();
    a3.copy(d).multiplyScalar(x).addScaledVector(a2, h);                                                  // the elbow or knee, from the shoulder or hip
    a4.copy(d).multiplyScalar(L).sub(a3).normalize();                                                    // which way the second bone points
    o1.setFromUnitVectors(a5.copy(up).divideScalar(A), a3.divideScalar(A));
    a4.applyQuaternion(q3.copy(o1).invert()); o2.setFromUnitVectors(a5.copy(lo).divideScalar(B), a4);
  }
  const pole = new V3(), FORE = new V3(0, 0, 1), eX = new V3(), eY = new V3(), eZ = new V3(), foot = new V3();
  function solve(s, X, q) {
    const R = s.rest;
    q.body.setFromEuler(eu.set(X[0], X[1], X[2], 'YXZ')); q.head.setFromEuler(eu.set(X[3], X[4], X[5], 'YXZ')); q.tail.setFromEuler(eu.set(X[6], X[7], X[8], 'YXZ'));
    for (const [side, S, i, pi] of ARMS) reach(R['arm' + S], R['up' + S], R['lo' + S], X[i], X[i + 1], X[i + 2], pole.set(side * .75, -.4 + X[pi] * 1.1, -.6 + X[pi] * .5).normalize(), q['arm' + S], q['elbow' + S]);
    // the blade: which way it points, and which way its edge leads (either edge will do, so it takes the nearer one)
    eY.set(X[12], X[13], X[14]); if (eY.lengthSq() < 1e-5) eY.copy(s.eY); eY.normalize(); eX.set(X[15], X[16], X[17]).addScaledVector(eY, -(X[15] * eY.x + X[16] * eY.y + X[17] * eY.z)); if (eX.lengthSq() < 1e-4) eX.copy(s.eX).addScaledVector(eY, -s.eX.dot(eY)); eX.normalize();
    if (eX.dot(s.eX) < 0) eX.negate(); s.eX.copy(eX); s.eY.copy(eY); eZ.crossVectors(eX, eY);
    q1.setFromRotationMatrix(m4.makeBasis(eX, eY, eZ)); q.handL.multiplyQuaternions(q.armL, q.elbowL).invert().multiply(q1).multiply(BASEQ);
    // the legs: the boot's heel or toe touches down, so a tilted boot stays on top of the ground
    for (const [S, i] of LEGS) { const fx = X[i] - X[27], fy = X[i + 1] - X[28], fz = X[i + 2] - X[29], down = 1 - st(.1, .3, X[i + 1]); let up = 0, on = 0;
      for (let n = 0; n < 5; n++) { reach(R['leg' + S], R.upG, R.loG, fx, fy + up, fz + on, FORE, q['leg' + S], q['knee' + S]);
        foot.set(0, -1, 0).applyQuaternion(q1.multiplyQuaternions(q['leg' + S], q['knee' + S])); const f = Math.atan2(-foot.z, -foot.y), g = Math.atan2(-fz - on, R.hipY - fy - up), a = f > 0 ? cl(f, 0, Math.max(0, g) * 1.5 + .1) : f, r = a > 0 ? .3 : -.17;   // rolling onto the toe or back on the heel, which stays where it is
        up += (down * r * Math.sin(a) - up) * .7; on += (down * r * (1 - Math.cos(a)) - on) * .7; } }
  }
  const ARMS = [[-1, 'L', 9, 36], [1, 'R', 18, 37]], LEGS = [['L', 21], ['R', 24]];

  /* ---------- one Pip's own state ---------- */
  function init(u) {
    const J = u.J, s = { X: P_STAND.slice(), T: P_STAND.slice(), off: new Float32Array(N), bt: 1, bT: .001, key: 'go', n: 0, q: {}, pq: {}, sp: new Float32Array(24), sv: new Float32Array(24), eX: new V3(1, 0, 0), eY: new V3(0, .5, .8), bl0: new V3(0, .5, .8), bl1: new V3(0, .5, .8),
      ph: 0, k: 0, r: 0, speed: 0, idle: 0, fid: null, fidT: 0, fidLast: -1, next: IDLE_WAIT, clk: Math.random() * 20, land: 0, landT: 9, air: false, vy: 0, ry: null, px: 0, pz: 0, om: 0, look: 0, lookT: 0, lx: 0, lz: 0, ly: 0, lw: 0, near: 0, edge: 0, edgeT: 0, ex: 0, ez: 0, skid: 9, sat: 0, props: {}, steps: 0, first: true, fit: 0, lift: 0, soft: 0 };
    for (const n of NAMES) { s.q[n] = new Q(); s.pq[n] = new Q(); }
    const P = n => J[n].userData.rest, up = n => P(n).clone(), rest = {};
    for (const S of ['L', 'R']) { rest['arm' + S] = up('arm' + S).add(P('body')); rest['up' + S] = up('elbow' + S); rest['lo' + S] = up('hand' + S); rest['leg' + S] = up('leg' + S); }
    rest.hipY = P('legL').y; rest.upG = up('kneeL').setX(0); rest.loG = new V3(0, -(P('legL').y + P('kneeL').y), 0); s.rest = rest; u.steps = 0; return s;
  }
  // springs: a value that chases its target and overshoots a little; that is the follow-through
  function spring(s, i, to, k, c, dt) { const n = dt > .02 ? 3 : 1, h = dt / n; for (let j = 0; j < n; j++) { s.sv[i] += ((to - s.sp[i]) * k - s.sv[i] * c) * h; s.sp[i] += s.sv[i] * h; } return s.sp[i]; }

  function play(m, name) {
    const u = m.userData, s = u.mo ||= init(u);
    if (name === 'land') { s.landT = 0; s.land = Math.max(s.land, .6); s.sv[12] -= 1.6; return; }
    if (IDLES[name]) { s.fid = name; s.fidT = 0; s.n++; return; }
    if (name === 'sit') { s.idle = SIT_WAIT; return; }
    if (name === 'idle' || name === 'run' || name === 'walk') { u.loop = name; s.idle = 0; s.fid = null; return; }
    if (!ACTS[name]) name = 'attack';                                       // a move he does not know is a plain swing, never a crash
    if (name === 'jump' && !(u.act === 'jump')) s.sv[12] += 2.2;             // the stretch of a take-off
    u.act = name; u.actT = 0; s.n++; s.idle = 0; s.fid = null; s.next = IDLE_WAIT;
  }

  /* ---------- walking and running: the boots are planted, the ground goes by under them ---------- */
  const STEP_MAX = .7;                                                      // the farthest a planted boot is carried under him, front to back
  function stride(v) { return .35 + .264 * v; }                             // metres for a left step and a right step: 1.3 m walking, 2.5 m running (he leaves the ground)
  function gait(s, X, v, k, r) {
    const L = stride(v), D = Math.min(.64, STEP_MAX / L), S = D * L, ph = s.ph, c1 = Math.cos(TAU * ph), s1 = Math.sin(TAU * ph), mid = Math.cos(TAU * 2 * (ph - D / 2)), lift = mix(.13, .28, r);
    for (const [i, side, o] of [[21, -1, 0], [24, 1, .5]]) {
      const p = frac(ph + o); let y = 0, z;
      if (p < D) z = S * (.5 - p / D); else { const w = (p - D) / (1 - D), e = w * w * (3 - 2 * w); z = S * (-.5 + e) - r * .16 * Math.sin(PI * Math.min(1, w * 1.7)); y = lift * Math.sin(PI * Math.pow(w, .75)) * (1 - .25 * r * w); }
      const x = side * mix(.17, .1, r); X[i] = mix(X[i], x, k); X[i + 1] = mix(X[i + 1], y, k); X[i + 2] = mix(X[i + 2], z - .03 * r, k); }
    const add = (i, v2) => { X[i] += v2 * k; }, to = (i, v2) => { X[i] += (v2 - X[i]) * k; };
    to(27, -mix(.035, .02, r) * Math.cos(TAU * (ph - D / 2))); to(28, mix(-.035 + .02 * mid, -.015 + .085 * Math.max(0, -mid - .15), r));                              // up between steps; on the step the whole of him squashes (below) to(29, .02 * r);
    to(0, mix(.07, .3, r)); to(1, -mix(.16, .3, r) * c1); to(2, mix(.05, .04, r) * Math.cos(TAU * (ph - D / 2)));
    to(3, -mix(.06, .27, r) + mix(.02, .045, r) * Math.cos(TAU * 2 * (ph - D / 2) - 1)); to(4, mix(.12, .24, r) * c1); to(5, -mix(.03, .03, r) * Math.cos(TAU * (ph - D / 2) - .6));
    to(6, mix(.05, -.25, r) + .06 * mid); to(7, mix(.16, .22, r) * s1);
    // free arm: swings long at a walk, pumps bent at a run
    to(18, mix(.5, .52, r) - .03 * c1 * r); to(19, mix(.82 + .02 * Math.abs(c1), .97 + .09 * c1, r)); to(20, mix(.05, .1, r) + mix(.26, .29, r) * c1);
    // sword arm: low and easy at a walk; at a run the blade streams behind him, clear of his legs
    to(9, mix(-.52, -.62, r)); to(10, mix(.84, .98, r) - .05 * c1 * r); to(11, mix(.08, -.16, r) - mix(.16, .14, r) * c1);
    to(12, mix(-.16, -.42, r)); to(13, mix(.28, .3, r) + .05 * s1); to(14, mix(.95, -.86, r)); to(34, -.3 * r); add(33, -mix(.01, .05, r) * mid); to(37, .15 * r);
  }

  /* ---------- things he takes out: the map from his satchel, the spyglass ---------- */
  function mapSheet() {
    const p = [], c = [], q = (x0, y0, x1, y1, col, lift = 0, slant = 0) => { const zz = x => foldZ(x) + lift, v = [[x0, y0], [x1, y0 + slant], [x1, y1 + slant], [x0, y0 + (y1 - y0)]]; for (const i of [0, 1, 2, 0, 2, 3]) { p.push(v[i][0], v[i][1], zz(v[i][0])); c.push(...col); } };
    const foldZ = x => { const f = (x + .3) / .15, k = Math.floor(f), w = f - k; return .035 * (k % 2 ? 1 - w : w); };
    const rgb = h => { const k = new THREE.Color(h); return [k.r, k.g, k.b]; }, W = .3, H = .4;
    for (let i = 0; i < 4; i++) for (const [y0, y1, d] of [[0, .13, 0], [.13, .27, 1], [.27, H, 0]]) q(-W + i * .15, y0, -W + (i + 1) * .15, y1, rgb([[0xe9d3a0, 0xdcc089], [0xdfc48e, 0xf0dcae]][(i + d) % 2][i % 2]));
    const ink = rgb(0x6b4a2c), red = rgb(0xc8452c), sea = rgb(0x4f9c93), hill = rgb(0x8fa35a);
    for (const f of [.004, -.004]) {                                       // drawn on both faces, so the camera reads it from behind him too
      q(-.27, .3, -.17, .36, sea, f, .02); q(-.26, .06, -.16, .15, hill, f, .03); q(.04, .27, .13, .34, hill, f, -.02); q(.17, .05, .27, .12, sea, f, -.01);
      for (const [x, y, s] of [[-.21, .19, .02], [-.13, .22, .012], [-.05, .235, 0], [.03, .22, -.012], [.1, .19, -.02]]) q(x, y, x + .05, y + .014, ink, f, s);
      for (let i = 0; i < 3; i++) { q(.175 + i * .018, .16 + i * .018, .195 + i * .018, .178 + i * .018, red, f * 1.5); q(.175 + i * .018, .196 - i * .018, .195 + i * .018, .214 - i * .018, red, f * 1.5); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.computeVertexNormals();
    const o = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide, emissive: 0x6b5a3a })); o.scale.setScalar(1.5); o.position.set(-.2, -.13, .06); const G = new THREE.Group(); G.add(o); return G;
  }
  function glass() {                                                       // the page's own spyglass model where it has one, else a small brass tube
    const list = typeof MODELS !== 'undefined' && MODELS.SURVEY_LIST, it = list && window.__TEX && window.__TEX.survey_atlas && list.find(x => x.key === 'spyglass'); if (it) { const o = it.make(), G = new THREE.Group(); G.add(o); return G; }
    const p = [], c = [], G = new THREE.Group(), ring = (y0, y1, r0, r1, h0, h1) => { for (let i = 0; i < 7; i++) { const a = i / 7 * TAU, b = (i + 1) / 7 * TAU, k = new THREE.Color(i % 2 ? h0 : h1), v = [[Math.cos(a) * r0, y0, Math.sin(a) * r0], [Math.cos(b) * r0, y0, Math.sin(b) * r0], [Math.cos(b) * r1, y1, Math.sin(b) * r1], [Math.cos(a) * r1, y1, Math.sin(a) * r1]]; for (const j of [0, 2, 1, 0, 3, 2]) { p.push(...v[j]); c.push(k.r, k.g, k.b); } } };
    ring(-.26, -.1, .035, .035, 0xe0aa22, 0xb8861a); ring(-.1, .12, .05, .05, 0x2fa08b, 0x217867); ring(.12, .36, .06, .07, 0xe0aa22, 0xb8861a); ring(.36, .4, .085, .085, 0xf2c84a, 0xc79320); ring(.4, .401, .085, .001, 0x9fd8e8, 0x7cc0d6); ring(-.28, -.26, .001, .045, 0x8a6416, 0xb8861a);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.computeVertexNormals(); G.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true }))); return G;
  }
  const PROPS = { map: mapSheet, glass };
  // which prop shows, how far out of the satchel it is (0..1), and how it lies in the paw (its turn is set against his body, so it faces his eyes)
  function props(u, s, name, k, X) {
    for (const n in s.props) if (n !== name || k <= .01) s.props[n].visible = false;
    if (!name || k <= .01) { if (u.held) u.held.visible = true; return; }
    let o = s.props[name]; if (!o) { o = s.props[name] = PROPS[name](); u.J.handR.add(o); let sh = false; u.J.body.traverse(c => { if (c.isMesh && c.castShadow) sh = true; }); o.traverse(c => { if (c.isMesh) c.castShadow = c.receiveShadow = sh; }); }
    o.visible = true; if (u.held) u.held.visible = false; o.scale.setScalar(k);
    q1.multiplyQuaternions(s.q.armR, s.q.elbowR).invert(); o.quaternion.copy(q1).multiply(q2.setFromEuler(name === 'map' ? eu.set(-.5, PI + .25, 0, 'YXZ') : eu.set(mix(.35, 1.15, st(.72, .95, u.actT)), 0, 0, 'YXZ')));
  }

  /* ---------- what he pays attention to: foes and folk near him, a drop at his toes ---------- */
  function notice(m, s, W, dt) {
    if ((s.lookT -= dt) > 0) return; s.lookT = .15; const p = m.position; let best = 7, kind = 0; s.near = 0;
    for (const f of W.foes || []) { const o = f.m; if (!o.visible || f.poof !== undefined) continue; const d = Math.hypot(o.position.x - p.x, o.position.z - p.z); if (d < best && Math.abs(o.position.y - p.y) < 3) { best = d; kind = 1; s.lx = o.position.x; s.lz = o.position.z; s.ly = o.position.y + .6; } }
    if (kind && best < 5.5) s.near = 1;
    if (!kind) { best = 5; for (const n of W.npcs || []) { const o = n.m, d = Math.hypot(o.position.x - p.x, o.position.z - p.z); if (d < best && Math.abs(o.position.y - p.y) < 3) { best = d; kind = 2; s.lx = o.position.x; s.lz = o.position.z; s.ly = o.position.y + 1.6; } } }
    s.lw = kind ? 1 : 0;
    // a drop of more than a metre right at his toes, when he stands still: which way is it?
    s.ex = s.ez = 0; if (s.k < .1 && !s.air && W.surfAt) { let n = 0; for (let i = 0; i < 8; i++) { const a = i / 8 * TAU, x = Math.sin(a), z = Math.cos(a), h = W.surfAt(p.x + x * .42, p.z + z * .42); if (h !== null && h < p.y - 1) { s.ex += x; s.ez += z; n++; } } if (n > 4) s.ex = s.ez = 0; }
  }

  /* ---------- every frame ---------- */
  function anim(m, t, moving, dt) {
    const u = m.userData, s = u.mo ||= init(u), J = u.J, W = u.W, X = s.T, S = s.X; dt = cl(dt || 0, 0, .05); s.clk += dt; const clk = s.clk;
    if (u.bindPose) { for (const n of NAMES) { J[n].quaternion.identity(); s.pq[n].identity(); } J.head.position.copy(J.head.userData.rest); u.rig.position.set(0, 0, 0); u.rig.quaternion.identity(); u.rig.scale.set(1, 1, 1); face(m, u, s, dt, 'neutral'); soften(u, s, 0); s.first = true; return; }
    /* what is happening to him */
    if (u.act && !u.freeze) u.actT += dt;
    const blockEnd = u.act && ACTS[u.act].loop; if (blockEnd && !u[blockEnd] && u.actT > .1) u.act = null;
    if (u.act === 'victory' && u.steer && u.actT > .4) u.act = null;                                     // you steer: he puts the sword down and goes
    if (u.act && u.actT >= ACTS[u.act].dur) u.act = null;
    if (!u.act && u.blocking) play(m, 'block');
    const A = u.act && u.act !== 'jump' ? ACTS[u.act] : null, at = u.actT;
    let v = u.speed !== undefined ? u.speed : moving ? 3.6 : 0; if (moving && v < 1.4) v = 1.4;           // pushing against a wall he still walks
    if (!moving && u.loop === 'run') v = 8.2; else if (!moving && u.loop === 'walk') v = 3.6; else if (!moving) v = 0;
    const air = W ? !!W.air : u.act === 'jump' && at < .68, vy = W ? W.vy || 0 : air ? 13 * Math.cos(PI * cl((at - .08) / .6)) : 0, dash = !!(W && W.dashT > 0 && !A), pop = W && W.pop && W.pop.why === 'water' && !W.pop.moved;
    /* how he is really moving: speeding up, turning */
    if (s.ry === null || s.first) { s.ry = m.rotation.y; s.speed = v; }
    const h = dt || 1 / 60, om = cl(wrap(m.rotation.y - s.ry) / h, -14, 14), acc = cl((v - s.speed) / h, -70, 70); s.ry = m.rotation.y; s.om += (om - s.om) * Math.min(1, dt * 12);
    if (s.speed > 6 && v < 5 && !u.steer && !air && s.skid > .5 && !u.act) s.skid = 0; s.skid += dt; if (v > s.speed || air || u.act) s.skid = Math.max(s.skid, .3);
    s.speed = v;
    /* touching down: the harder he lands, the deeper the dip */
    if (s.air && !air) { const f = cl(-s.vy / 20); s.land = f; s.landT = 0; s.sv[12] -= 1 + 2.6 * f; s.sv[2] += 2.6 * f; u.onLand?.(-s.vy); }
    if (!s.air && air && vy > 5) s.sv[12] += 2.4;
    s.air = air; s.vy = vy; s.landT += dt; if (s.landT > .26) s.land = 0;
    if (W) notice(m, s, W, dt);

    /* ---- the base: standing, walking, running ---- */
    X.set(P_STAND); s.k += (st(.2, 1.6, v) - s.k) * Math.min(1, dt * 18); s.r += (st(4, 7.6, v) - s.r) * Math.min(1, dt * 11); const k = s.k, r = s.r;
    if (k < .995) {                                                                                      // breathing, the weight going from one boot to the other, the tail idly swinging
      const br = Math.sin(clk * 2.1), sway = Math.sin(clk * .62) * .75 + Math.sin(clk * .27 + 1) * .25;
      X[27] = .034 * sway; X[28] = -.012 - .006 * br; X[2] = .035 * sway; X[0] = .012 * br; X[1] = .05 * sway; X[3] = .02 * Math.sin(clk * 2.1 - .7); X[5] = -.05 * sway; X[4] = -.04 * sway + .06 * Math.sin(clk * .41); X[33] = .008 * br;
      X[10] += .012 * br; X[19] += .012 * br; X[13] += .02 * br; X[6] = .04 * br; X[7] = .22 * Math.sin(clk * 1.5) + .06 * Math.sin(clk * 3.7); X[35] = .03 * br;
      if (s.near && !u.act) { X[28] -= .035; X[23] -= .1; X[26] += .08; X[0] += .08; X[10] += .1; X[11] += .12; X[13] += .12; X[34] -= .2; }   // a foe is close: knees bent, sword up
    }
    if (v > 0) { const ph0 = s.ph; s.ph = frac(s.ph + v * dt / stride(v)); if (!air && !A && !dash && (s.ph < ph0 || (ph0 < .5 && s.ph >= .5))) { u.steps = ++s.steps; u.onStep?.(s.ph < .5 ? 'L' : 'R', v); } }
    else if (k < .05) s.ph = .04;                                                                         // the next step starts with the free side coming through
    if (k > .004) gait(s, X, Math.max(v, 1.2), k, r);
    /* ---- special states of the base ---- */
    let key = 'go';
    if (pop) { key = 'splash'; X.set(P_SPLASH); X[10] += .1 * Math.sin(clk * 22); X[19] -= .1 * Math.sin(clk * 22); X[23] += .1 * Math.sin(clk * 18); X[26] -= .1 * Math.sin(clk * 18); }
    else if (W && W.climb) { const c = W.climb, y = W.py - c.of.y0; key = 'climb'; X.set(P_CLIMB); s.idle = 0; s.fid = null;
      const a = rungs(X, 18, y, .25, 1.6), b = rungs(X, 9, y, .75, 1.6); rungs(X, 21, y, .5, .5); rungs(X, 24, y, 0, .5); const w = Math.cos(TAU * (y / .9 + .25)); X[2] = .06 * w; X[1] = .07 * w; X[27] = -.03 * w; X[7] = .25 * Math.sin(clk * 2.2); X[28] += c.dir ? .02 * Math.sin(TAU * y / .45) : .008 * Math.sin(clk * 2.1); X[34] -= .1 * (a + b);
      if (c.dir < 0) { X[3] = .3; X[4] = .55; }                                                            // on the way down he looks over his shoulder
      if (c.k === 'top') { const q = cl(c.t / .46); lay(X, P_HAUL, st(0, .4, q)); const up = c.of.y1 - W.py; X[10] = X[19] = Math.max(.72, Math.min(1.35, up + .1)); lay(X, P_STAND, st(.72, 1, q)); } }
    else if (dash) { key = air ? 'dashA' : 'dash'; X.set(air ? P_DASHAIR : P_DASH); }
    else if (air) { key = 'air'; const up = st(1.5, 11, vy), dn = st(0, 13, -vy); X.set(P_TOP); lay(X, P_RISE, up); lay(X, P_FALL, dn); X[33] += .05 * st(4, 14, Math.abs(vy)); if (dn > .3) { X[10] += .05 * Math.sin(clk * 17) * dn; X[19] += .05 * Math.sin(clk * 17 + 1.4) * dn; }
      if (W && W.flip !== undefined) { const f = cl(W.flip / .5); lay(X, P_TUCK, st(0, .22, f) * (1 - st(.68, 1, f))); X[30] = f * f * (3 - 2 * f) * TAU; key = 'flip'; } }
    else {
      const still = !A && v === 0 && !u.steer && !u.blocking; s.idle = still && !s.near ? s.idle + dt : 0; if (!still) s.fid = null;
      if (Math.abs(s.ex) + Math.abs(s.ez) > .5 && still) s.edge += dt; else s.edge = 0;
      if (s.edge > .05 && s.edge < 2.2) {                                                                 // toes over the edge: he wobbles, arms going round, then steadies himself
        key = 'edge'; const e = 1 - st(1.3, 2.2, s.edge), w = clk * 9, y = m.rotation.y, c = Math.cos(y), n = Math.sin(y), L = Math.hypot(s.ex, s.ez), ax = (s.ex * c - s.ez * n) / L, az = (s.ex * n + s.ez * c) / L; lay(X, P_TEETER, e);
        X[0] += e * az * (.12 + .16 * Math.sin(w * .55)); X[2] -= e * ax * (.12 + .16 * Math.sin(w * .55)); X[10] += e * .16 * Math.sin(w); X[11] += e * .2 * Math.cos(w); X[19] += e * .16 * Math.sin(w + 2.2); X[20] += e * .2 * Math.cos(w + 2.2); X[25] += e * .05 * Math.sin(w * .8); s.idle = 0; s.fid = null; }
      else if (s.idle > SIT_WAIT) {                                                                       // left alone for a minute he sits down; later he nods off
        key = 'sit'; s.sat = s.idle - SIT_WAIT; X.set(P_SIT); const br = Math.sin(clk * 1.6), nap = st(16, 22, s.sat); X[0] += .02 * br + .1 * nap; X[33] = .01 * br; X[3] += nap * (.34 + .05 * br); X[4] = (1 - nap) * .45 * Math.sin(clk * .5) * st(1, 3, s.sat); X[5] = nap * .12; X[34] = -.5 * nap; X[7] += .16 * Math.sin(clk * (1.6 - nap)); X[25] += (1 - nap) * .05 * Math.max(0, Math.sin(clk * 5)) * st(.2, .8, Math.sin(clk * .7)); s.fid = null; }
      else if (s.idle > s.next && !s.fid) { let i; do i = Math.floor(Math.random() * IDLE_NAMES.length); while (i === s.fidLast); s.fidLast = i; s.fid = IDLE_NAMES[i]; s.fidT = 0; s.n++; }
      if (s.fid && key === 'go') { const F = IDLES[s.fid]; s.fidT += dt; if (s.fidT >= F.dur) { s.fid = null; s.next = s.idle + 3.5 + Math.random() * 4; s.n++; }
        else { key = 'idle' + s.n; readCurves(F.c, s.fidT, X); const e = st(.3, .45, s.fidT) * (1 - st(F.dur - .5, F.dur - .35, s.fidT));
          if (F.itch) { const w = Math.sin(clk * 30) * e; X[19] += .035 * w; X[18] += .02 * w; X[5] += .02 * w; X[35] += .1 * w; X[25] += e * .05 * Math.max(0, Math.sin(clk * 24)); }
          if (F.tap) { const w = Math.max(0, Math.sin(s.fidT * 14)) * e; X[25] += .06 * w; X[3] += .02 * w; } } }
      if (s.skid < .3 && !A) lay(X, P_SKID, st(0, .05, s.skid) * (1 - st(.12, .3, s.skid)));
    }
    /* ---- the move on top ---- */
    if (A) {
      // on the move his legs keep running under a throw, a guard or the end of a swing; in the air they keep the jump
      const legs = (air && !A.air) || (!air && !A.ball && u.act !== 'hurt' && u.act !== 'dashatk' && v > 1.3 && (A.loop || u.act === 'throw' || at > (A.cut ? A.cut[1] : .3)));
      key = 'a' + s.n + (legs ? 'm' : '') + (A.ground && !air ? 'g' : ''); readCurves(A.c, at, X, legs); if (A.ground && !air) readCurves(A.g, at, X);
      if (A.ball) { const f = st(.05, .56, at); X[30] = (f * .7 + .3 * cl((at - .05) / .51)) * TAU; }
      if (A.wag) X[7] += .5 * Math.sin(at * 24) * st(.45, .6, at) * (1 - st(1, 1.15, at));
      if (u.act === 'glide') { const w = clk * 3.2; X[2] += .1 * Math.sin(w * .7); X[23] += .07 * Math.sin(w); X[26] += .07 * Math.sin(w + 1.6); X[19] += .02 * Math.sin(w * 2); X[7] += .3 * Math.sin(w); }
      if (u.act === 'block') { X[28] += .008 * Math.sin(clk * 5); X[19] += .008 * Math.sin(clk * 5); }
    }

    /* ---- from the last pose to this one: whatever he was doing melts into what he does now, so moves chain without a pop ---- */
    if (key !== s.key && !s.first && !u.freeze) {
      const was = s.key; s.key = key; for (let i = 0; i < N; i++) s.off[i] = S[i] - X[i]; for (let i = 30; i < 33; i++) s.off[i] = wrap(s.off[i]); s.bl0.set(S[12], S[13], S[14]).normalize(); s.bt = 0;
      const F = s.fid && IDLES[s.fid]; s.bT = A ? (was[0] === 'a' && was.replace(/[mg]+$/, '') === key.replace(/[mg]+$/, '') ? .12 : A.blend) : key === 'sit' ? .7 : was === 'sit' ? .28 : F ? F.blend : was.startsWith('idle') && v === 0 ? .3 : key === 'air' || key === 'flip' ? .1 : key.startsWith('dash') ? .07 : key === 'edge' ? .16 : was[0] === 'a' ? .17 : .13;
      s.bT = Math.max(s.bT, Math.abs(s.off[30]) / 16, Math.abs(s.off[31]) / 16, Math.abs(s.off[1]) / 14); }
    if (s.first || u.freeze) { s.key = key; s.bt = 1; s.bT = .001; }
    s.bt += dt; const w = cl(1 - s.bt / s.bT), e = w * w * (3 - 2 * w);
    for (let i = 0; i < N; i++) S[i] = X[i] + s.off[i] * e;
    if (e > 0) { s.bl1.set(X[12], X[13], X[14]).normalize(); arc(s.bl0, s.bl1, 1 - e); S[12] = s.bl1.x; S[13] = s.bl1.y; S[14] = s.bl1.z; }

    /* ---- follow-through, on top of everything ---- */
    const Y = s.Y ||= new Float32Array(N); Y.set(S); const act3 = !!(A && (A.ball || A.tr.root)), g = act3 || key === 'flip' ? .25 : 1;
    const lean = spring(s, 13, air ? 0 : cl(acc * .0065, -.24, .22), 150, 20, dt), bank = spring(s, 14, air ? 0 : cl(s.om * v * .0042, -.3, .3), 120, 17, dt);
    if (!act3) { Y[0] += lean; Y[2] -= bank; Y[3] -= lean * .5; Y[5] += bank * .45; }
    // his head leads: toward the way he is steered, else toward a foe or a friend close by
    let ly = 0, lp = 0; if (u.steer && u.sx !== undefined) ly = cl(wrap(Math.atan2(u.sx, u.sz) - m.rotation.y), -.7, .7) * .8; else if (s.lw && !s.fid && key !== 'sit' && key !== 'edge') { const dx = s.lx - m.position.x, dz = s.lz - m.position.z, a = wrap(Math.atan2(dx, dz) - m.rotation.y); if (Math.abs(a) < 1.9) { ly = cl(a, -.9, .9) * .8; lp = cl(-(s.ly - m.position.y - 1.9) / Math.max(1.2, Math.hypot(dx, dz)), -.35, .35); } }
    if (A || air) { ly *= .3; lp *= .3; } Y[4] += spring(s, 15, ly, 90, 18, dt); Y[3] += spring(s, 16, lp, 60, 15, dt);
    // a landing: hips down, arms out, head nods after
    if (s.land > 0 && !air) { const q = s.land * Math.sin(PI * Math.pow(cl(s.landT / .24), .55)) * (A ? .4 : 1); Y[28] -= .17 * q; Y[0] += .22 * q; Y[9] -= .1 * q; Y[10] += .08 * q; Y[18] += .1 * q; Y[19] += .1 * q; if (k < .5) { Y[21] -= .05 * q; Y[24] += .05 * q; } }
    const vf = cl(vy, -20, 14), jig = (v > .1 && !air ? Math.sin(TAU * 2 * s.ph) * mix(.35, 1, r) : 0);
    Y[6] += spring(s, 0, (-vf * .03 - lean * 1.4 + jig * .05) * g, 95, 9, dt); Y[7] += spring(s, 1, cl(-s.om * .075, -.7, .7) * g, 80, 8, dt);
    Y[3] += spring(s, 2, 0, 170, 15, dt) * .5; Y[5] += spring(s, 3, cl(-s.om * .012, -.12, .12) * g, 90, 11, dt);
    const sq = cl(Y[33] + spring(s, 12, 0, 300, 19, dt), -.24, .2);
    /* ---- joints ---- */
    solve(s, Y, s.q); const lim = u.freeze || s.first ? 9 : .56 * Math.max(.5, h * 60), cut = A && A.cut && at >= A.cut[0] - .02 && at <= A.cut[1] + .02;
    for (const n of NAMES) { const q = s.q[n], p = s.pq[n], a = p.angleTo(q); if (a > lim && !(cut && (n === 'armL' || n === 'elbowL' || n === 'handL'))) q.copy(q3.copy(p).slerp(q, lim / a)); p.copy(q); J[n].quaternion.copy(q); }
    const C = 1 / Math.sqrt(1 + sq), rq = u.rig.quaternion.setFromEuler(eu.set(Y[30], Y[31], Y[32], 'YXZ')); u.rig.scale.set(C, 1 + sq, C);
    a1.set(0, BELLY, 0).applyQuaternion(rq); u.rig.position.set(-a1.x + Y[27], BELLY - a1.y + Y[28], -a1.z + Y[29]); if (!W && u.act === 'jump') u.rig.position.y += .9 * Math.sin(PI * cl((at - .08) / .6));
    { const p = J.head.position, q = J.head.userData.rest, k3 = cl(Y[38]); p.set(q.x, q.y - .3 * k3, q.z + .1 * k3); }                // curled up, his chin sinks into the scarf
    // the ball of a roll rests on the ground whichever way up he is
    { const on = A && A.ball || (!air && Math.abs(wrap(Y[30])) > .25); s.fit += ((on ? 1 : 0) - s.fit) * Math.min(1, dt * (on ? 22 : 12)); } if (s.fit > .02) { let low = 9; const q = J.head.quaternion; u.rig.updateMatrix(); J.body.updateMatrix(); J.head.updateMatrix(); m4.multiplyMatrices(u.rig.matrix, J.body.matrix); for (const p of BALL_B) low = Math.min(low, a1.copy(p).applyMatrix4(m4).y); m4.multiply(J.head.matrix); for (const p of BALL_H) low = Math.min(low, a1.copy(p).applyMatrix4(m4).y); for (const [S2] of LEGS) { const L = J['leg' + S2], K = J['knee' + S2]; L.updateMatrix(); K.updateMatrix(); m4.multiplyMatrices(u.rig.matrix, L.matrix).multiply(K.matrix); for (const p of BALL_F) low = Math.min(low, a1.copy(p).applyMatrix4(m4).y); } const to = -low * s.fit, by = 13 * h; s.lift = cl(to, s.lift - by, s.lift + by); u.rig.position.y += s.lift; } else s.lift = 0;
    /* ---- the soft parts, what is in his paw, his face ---- */
    s.earP = Y[34]; s.earR = Y[35]; s.g = g; s.acc = lean; s.jig = jig; s.vf = vf; soften(u, s, dt, v, key);
    const F = s.fid && IDLES[s.fid], PR = A && A.prop ? [A.prop, st(.1, .25, at) * (1 - st(A.dur - .14, A.dur - .02, at))] : F && F.prop ? [F.prop, st(F.from, F.from + .3, s.fidT) * (1 - st(F.to - .25, F.to, s.fidT))] : null; props(u, s, PR && PR[0], PR ? PR[1] : 0, Y);
    let f = 'neutral'; const low = W && W.hearts <= 1;
    if (A) f = A.face; else if (key === 'climb') f = 'determined'; else if (pop || key === 'flip') f = pop ? 'surprised' : 'happy'; else if (W && W.ouch > .75) f = 'hurt'; else if (u.moodT > 0) f = u.mood; else if (key === 'edge') f = s.edge < 1.4 ? 'worried' : 'neutral'; else if (key === 'sit' && s.sat > 18) f = 'blink'; else if (F && F.face) f = F.face; else if (air && vy < -17) f = 'surprised'; else if (low) f = 'worried'; else if (s.near) f = 'determined'; else if (u.act === 'jump') f = 'happy';
    if (u.moodT > 0) u.moodT -= dt; s.first = false; face(m, u, s, dt, f);
  }
  const BALL_B = [[0, .3, -.3], [0, 0, -.27], [0, -.12, -.12], [-.32, .5, -.1], [.32, .5, -.1]].map(p => new V3(...p)), BALL_H = [[0, .72, -.1], [0, .45, -.5], [0, .15, -.45], [-.42, .55, -.35], [.42, .55, -.35], [0, .5, .35], [0, .2, .56]].map(p => new V3(...p)), BALL_F = [[0, -.43, .3], [0, -.43, -.17], [0, -.1, .1]].map(p => new V3(...p));
  // turns direction a toward b by k (0..1) the short way round, into b
  function arc(a, b, k) { const d = cl(a.dot(b), -1, 1), an = Math.acos(d); if (an < 1e-3) return; if (an > 3.1) a.x -= .05; const s = Math.sin(Math.acos(cl(a.dot(b), -1, 1))) || 1e-3, p = Math.sin((1 - k) * an) / s, q = Math.sin(k * an) / s; b.set(a.x * p + b.x * q, a.y * p + b.y * q, a.z * p + b.z * q).normalize(); }

  /* ears, hair tuft, scarf end, satchel: springs pushed by how he moves */
  function soften(u, s, dt, v = 0, key = '') {
    const H = u.mats && u.mats.head.userData.u, B = u.mats && u.mats.body.userData.u; if (!H) return;
    if (!dt && u.bindPose) { for (const M of [H, B]) { M.uSoftA.value.set(0, 0, 0, 0); M.uSoftB.value.set(0, 0, 0, 0); } return; }
    // now and then one ear flicks
    s.flick = (s.flick ?? 3) - dt; if (s.flick < -.22) { s.flick = 2 + Math.random() * 5; s.flickL = Math.random() < .5; } const fl = s.flick < 0 && v < 1 ? Math.sin(s.flick * -28) * .28 : 0;
    const g = s.g ?? 1, push = -.028 * v - (s.acc || 0) * .9, fall = -(s.vf || 0) * .018, j = (s.jig || 0);
    const p = cl((s.earP || 0) + spring(s, 4, (push * .7 - fall * .4 + j * .06) * g, 130, 9, dt), -2.2, .3), r = cl((s.earR || 0) + spring(s, 5, (fall * .4 + j * .03) * g, 110, 8, dt), -.25, .28);
    H.uSoftA.value.set(p + (s.flickL ? fl : 0), r + (s.flickL ? fl * .4 : 0), p + (s.flickL ? 0 : fl), -r - (s.flickL ? 0 : fl * .4));
    H.uSoftB.value.set(cl(spring(s, 6, (push * .6 - fall * .9 + j * .09) * g, 120, 7, dt), -.7, .5), cl(spring(s, 7, cl(-s.om * .03, -.25, .25) * g, 100, 7, dt), -.35, .35), 0, 0);
    B.uSoftA.value.set(cl(spring(s, 8, cl(-s.om * .012 + j * .02, -.1, .1), 90, 7, dt), -.12, .12), cl(spring(s, 9, .012 * v * .6 + j * .018 + fall * .06, 90, 7, dt), -.02, .1), 0, 0);
    B.uSoftB.value.set(cl(spring(s, 10, cl(-s.om * .008, -.05, .05) + j * .012, 110, 8, dt), -.05, .05), cl(spring(s, 11, j * .014 - (s.acc || 0) * .08, 110, 8, dt), -.03, .05), cl(spring(s, 17, fall * .12 - Math.abs(j) * .02, 140, 9, dt), -.05, .08), 0);
  }
  function face(m, u, s, dt, f) {
    u.blinkT -= dt; if (u.blinkT < 0) u.blinkT = Math.random() < .18 ? .3 : 2.2 + Math.random() * 2.6;   // sometimes twice in a row
    if (f === 'neutral' && u.blinkT < .12) f = 'blink'; u.face = u.forceFace || f;
  }
  return { play, anim, DUR, ACTS, IDLES };
})();
