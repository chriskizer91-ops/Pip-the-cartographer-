// Bell buoy (K4 wetland kit, middle row, right): a 12-sided float painted in red and cream stripes with moss round its foot, two
// brass brackets on its top holding a square bent frame up to a ring, and a brass bell hanging from the ring on its link.
// y = 0 is the waterline: about 0.15 m of the float hangs below it. 2.0 m from the float's bottom to the ring's top.
// Pieces: body (float, brackets, frame, ring) and bell (link + bell + clapper, on a pivot at the ring's bottom bar, mereRig('buoy').pivot).
// Moves: the whole buoy bobs gently and rocks a little (an inner group, so the game can still place the root); the bell sways a touch
// with the rocking. play('ring') swings the bell hard front-to-back (about x, clear of the frame posts) and lets it settle.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const MERE_BUOY_ACTS = { ring: 3.2 };
function makeBellBuoy() {
  mereInit();
  const R = mereRig('buoy'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), bob = new THREE.Group(), body = mereMesh('buoy.body', mat), bell = merePivot('buoy.bell', mat, R.pivot);
  bob.add(body, bell); root.add(bob);
  const names = mereNames('buoy');
  root.userData = {
    parts: { bob, body, bell }, mat, tris: mereTris(names), pieces: names.length, below: R.below, r: R.r,
    anim: mereBuoyAnim, play(name) { if (MERE_BUOY_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereBuoyAnim(root, 0, false, 0);
  return root;
}
function mereBuoyAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_BUOY_ACTS);
  // gentle bob (about 4 cm) and rock (about 2 degrees), on slow waves that never quite repeat
  const ry = .04 * Math.sin(tt * 1.3) + .015 * Math.sin(tt * 2.1 + 1.0);
  const rx = .035 * Math.sin(tt * 1.1 + .4), rz = .03 * Math.sin(tt * .9 + 2.0);
  u.parts.bob.position.y = ry * sw; u.parts.bob.rotation.set(rx * sw, 0, rz * sw);
  // the bell lags the rocking a little
  let bx = -.6 * rx * sw + .04 * Math.sin(tt * 2.4) * sw, bz = -.4 * rz * sw;
  if (A && A.name === 'ring') {
    // a hard swing to the front (up to ~55 degrees) that dies away over three seconds, with a small shiver across
    const a = A.at, k = Math.min(1, a / .08), e = Math.exp(-a * 1.3);
    bx += .95 * k * e * Math.sin(a * 5.2 + .2);
    bz += .06 * Math.sin(a * 11) * Math.exp(-a * 2.5);
  }
  u.parts.bell.rotation.set(bx, 0, bz);
  u.mat.userData.u.uTime.value = tt;
}
