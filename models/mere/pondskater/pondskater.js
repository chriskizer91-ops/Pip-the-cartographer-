// Pondskater, a teal water strider (foe). makePondskater() -> THREE.Group; feet on y = 0 (the level puts that on the water surface),
// faces +z, the skater's own left = +x, 1 unit = 1 m. It is 1.5 m across the feet (left to right), 1.85 m from the front pads to the
// rear pads and 0.9 m tall. Pieces: body (shell, head, crest, cream belly), eyel / eyer, and per leg (fl, fr, rl, rr) thigh, shin and a
// flat foot pad. The legs are solved every frame (two bones, a real knee): the hip rides on the body, the pad stays flat on the water.
// moving = true: skate glide (the rear pair, then the front pair push back together; the body surges and glides between pushes).
// One-shots: play('bump') (a lunge forward that snaps the beak down, 0.8 s), play('hurt') (a jolt back with squinting eyes, 0.55 s);
// setFlash(v) for the hit flash. userData.pose (proof frames): { t, still, moving, act, at, flash }.
const merePondskaterActs = { bump: .8, hurt: .55 };
const merePondskaterLegs = ['fl', 'fr', 'rl', 'rr'];
const merePondskaterTmp = { h: new THREE.Vector3(), t: new THREE.Vector3(), k: new THREE.Vector3(), d: new THREE.Vector3(), b: new THREE.Vector3(),
  q: new THREE.Quaternion() };
function makePondskater() {
  mereInit();
  const R = mereRig('pondskater'), mat = makeMereMat({ lit: .3 }), root = new THREE.Group();
  const V = a => new THREE.Vector3(a[0], a[1], a[2]);
  const body = merePivot('pondskater.body', mat, R.body); root.add(body);
  const parts = { body }, legs = [];
  for (const s of ['l', 'r']) {      // eyes ride on the body (their pivot is the ball's centre)
    const e = merePivot('pondskater.eye' + s, mat, R.eye[s]); e.position.sub(body.position); body.add(e); parts['eye' + s] = e;
  }
  for (const n of merePondskaterLegs) {
    const L = R.legs[n], H = V(L.h), K = V(L.k), F = V(L.f), T = V(L.t);
    const thigh = merePivot('pondskater.thigh' + n, mat, L.h), shin = merePivot('pondskater.shin' + n, mat, L.k), pad = merePivot('pondskater.pad' + n, mat, L.f);
    root.add(thigh, shin, pad); parts['thigh' + n] = thigh; parts['shin' + n] = shin; parts['pad' + n] = pad;
    const a1 = K.clone().sub(H), a2 = T.clone().sub(K), dHT = T.clone().sub(H);
    // the knee bends toward this side of the hip-to-pad line (as sculpted)
    const bend = a1.clone().sub(dHT.clone().multiplyScalar(a1.dot(dHT) / dHT.lengthSq())).normalize();
    legs.push({ n, H, K, F, T, l1: a1.length(), l2: a2.length(), u1: a1.normalize(), u2: a2.normalize(), bend, thigh, shin, pad,
      hip: H.clone().sub(body.position), front: n[0] === 'f', sx: n[1] === 'l' ? 1 : -1 });
  }
  const names = mereNames('pondskater');
  root.userData = { tris: mereTris(names), pieces: names.length, parts, legs, mat, blend: 0, walkT: 0, rest: body.position.clone(), m4: new THREE.Matrix4(),
    anim: merePondskaterAnim, play: name => { if (merePondskaterActs[name]) mereStart(root, name); } };
  mereCommon(root, [mat]);
  merePondskaterAnim(root, 0, false, 0);
  return root;
}
function merePondskaterAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still), P = u.parts, B = P.body, X = merePondskaterTmp;
  const A = mereAct(root, dt, merePondskaterActs), act = A ? A.name : null, at = A ? A.at : 0;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // glide cycle (1.2 s): the rear pair pushes over its first 35 %, the front pair from 50 % to 85 %; each push slides both pads of the
  // pair 0.24 m back over the water, the recovery slides them forward again; the body surges forward a little on each push
  const PER = 1.2;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) / PER; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 5); u.walkT += (dt || 0) / PER * u.blend; }
  const k = u.blend, ph = u.walkT - Math.floor(u.walkT), idle = still ? 0 : 1 - k;
  const stroke = (p0) => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? -.5 + sm(p / .35) : .5 - sm((p - .35) / .65); };   // pad offset -.5 .. .5 (fraction of the stroke)
  const push = p0 => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? Math.sin(Math.PI * p / .35) : 0; };
  const surge = (push(0) + push(.5)) * .045 * k;
  // body channels (metres, radians)
  let bz = surge + .02 * k, by = (still ? 0 : Math.sin(tt * 1.9) * .012 * idle) - (push(0) + push(.5)) * .02 * k, rx = .05 * k - (push(.5) - push(0)) * .03 * k, ry = 0, rz = 0;
  let eyeS = 1, slideF = 0, slideR = 0;
  if (act === 'bump') {           // crouch back a little, then lunge forward and stab the beak down, then settle
    const s = at / merePondskaterActs.bump;
    const wind = sm(s / .25) * (1 - sm((s - .25) / .12)), lunge = sm((s - .25) / .15) * (1 - sm((s - .6) / .4));
    bz += -.06 * wind + .26 * lunge; by += .03 * wind - .1 * lunge; rx += -.08 * wind + .32 * lunge;
    slideR = .14 * lunge; slideF = .06 * lunge;     // the pads slide along the water a little so the legs keep their reach
  } else if (act === 'hurt') {    // knocked back and up, tipped tail-down, eyes squint, then settles
    const s = at / merePondskaterActs.hurt, j = Math.sin(Math.PI * Math.min(1, s / .6)) * (1 - .4 * s);
    bz -= .1 * j; by += .06 * j; rx -= .22 * j; rz = Math.sin(s * Math.PI * 3) * .08 * (1 - s); eyeS = 1 - .35 * j; slideR = -.05 * j; slideF = -.08 * j;
  }
  if (!still) ry += Math.sin(tt * .7) * .05 * idle;
  B.position.set(u.rest.x, u.rest.y + by, u.rest.z + bz); B.rotation.set(rx, ry, rz); u.m4.makeRotationFromEuler(B.rotation);
  for (const s of ['l', 'r']) { const e = P['eye' + s]; e.scale.set(1, eyeS, 1); e.rotation.set(0, still ? 0 : Math.sin(tt * 1.1 + (s === 'l' ? 0 : 1.7)) * .25 * idle, 0); }
  for (const L of u.legs) {
    // the pad: rest spot + the glide stroke + one-shot slides, always flat on the water (y = 0)
    const off = (L.front ? stroke(.5) : stroke(0)) * .24 * k + (L.front ? slideF : slideR);
    const tw = still ? 0 : Math.sin(tt * 1.3 + (L.front ? 0 : 2) + L.sx) * .008 * idle;      // a faint idle shuffle
    X.t.set(L.T.x + tw, L.T.y, L.T.z + off);
    // the hip rides on the body
    X.h.copy(L.hip).applyMatrix4(u.m4).add(B.position);
    X.d.copy(X.t).sub(X.h); let d = X.d.length(); const reach = (L.l1 + L.l2) * .985;
    if (d > reach) { X.t.sub(X.h); X.t.y = 0; const hy = L.T.y - X.h.y; const flat = Math.sqrt(Math.max(1e-6, reach * reach - hy * hy)); X.t.setLength(flat); X.t.add(X.h); X.t.y = L.T.y; X.d.copy(X.t).sub(X.h); d = X.d.length(); }
    d = Math.max(d, Math.abs(L.l1 - L.l2) + 1e-3);
    const dir = X.d.clone().normalize(), a = (L.l1 * L.l1 - L.l2 * L.l2 + d * d) / (2 * d), hh = Math.sqrt(Math.max(0, L.l1 * L.l1 - a * a));
    X.b.copy(L.bend).sub(dir.clone().multiplyScalar(L.bend.dot(dir))).normalize();
    X.k.copy(X.h).addScaledVector(dir, a).addScaledVector(X.b, hh);
    L.thigh.position.copy(X.h); L.thigh.quaternion.setFromUnitVectors(L.u1, X.d.copy(X.k).sub(X.h).normalize());
    L.shin.position.copy(X.k); L.shin.quaternion.setFromUnitVectors(L.u2, X.d.copy(X.t).sub(X.k).normalize());
    L.pad.position.set(L.F.x + (X.t.x - L.T.x), 0, L.F.z + (X.t.z - L.T.z));
  }
}
