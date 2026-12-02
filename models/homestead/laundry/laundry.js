// Laundry line (K3 farm kit, top row third): two square wooden posts with wider caps, leaning a little outward, standing in faceted
// stones with grass tufts; a sagging rope tied round each post under the cap (frayed ends poking out), six wooden pegs on it, and three
// cloths: a cream shirt with teal trim, a red cloth with two cream stripes and a plain white cloth. About 4 m end to end and 2.8 m tall,
// the line along x, facing +z.
// Pieces: frame (still; the grass tips sway a little) and one piece per cloth ('shirt', 'red', 'white'), each hung on a pivot at its
// pegs (homesteadRig('laundry').pivots): the cloths swing about the rope and flutter (sway 0 at the pegs, full at the hems).
// userData.setWind(k): wind strength (0 = calm, 1 = as drawn, up to 2 = gusty). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still }.
function makeLaundryLine() {
  homesteadInit();
  const R = homesteadRig('laundry');
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.2 });
  const cmat = makeHomesteadMat({ lit: .3, sway: .07, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), frame = homesteadMesh('laundry.frame', mat);
  const cloths = ['shirt', 'red', 'white'].map(n => homesteadPivot('laundry.' + n, cmat, R.pivots[n]));
  root.add(frame, ...cloths);
  const names = homesteadNames('laundry');
  root.userData = {
    parts: { frame, shirt: cloths[0], red: cloths[1], white: cloths[2] }, mat, cmat, cloths, tris: homesteadTris(names), pieces: names.length,
    size: R.length, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadLaundryAnim, play() {}
  };
  homesteadCommon(root, [mat, cmat]);
  homesteadLaundryAnim(root, 0, false, 0);
  return root;
}
function homesteadLaundryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  // each cloth swings about the rope (hem out to the back and front) with its own phase, and twists a touch
  u.cloths.forEach((c, i) => {
    const p = i * 2.1;
    c.rotation.x = w * (.10 * Math.sin(tt * 1.3 + p) + .04 * Math.sin(tt * 2.9 + p * 1.7)) - .04 * w;
    c.rotation.z = w * .025 * Math.sin(tt * .9 + p + 1);
  });
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * w;
  u.cmat.userData.u.uTime.value = tt; u.cmat.userData.u.uSway.value = .07 * w;
}
