// The Sunken Belfry (H3 sheet), two states from one make function: makeSunkenBelfry({ state: 'whole' | 'sunk' }) -> THREE.Group.
// Base y = 0, faces +z (the door and the round window), 1 unit = 1 m, the tower's base centred on the origin. Both states are the same
// tower (same plinth, shaft, ledge, door and window), so the whole one can be shown upside down as the lake's reflection.
//  whole: 12 m to the finial; pieces whole (still body), bell (bronze bell, clapper and hanger on a pivot at rig.bell: it stirs in the
//         wind and play('ring') swings it hard, dying away over 3 s), wplant (vines, hibiscus, grass: double-sided, sway).
//         The round window glows warm (atlas alpha). No floor.
//  sunk:  the belfry broken down to ragged stone courses, no roof and no bell, the tower turned and leaning over (rig.leanDeg) and
//         lifted so its lowest corner rests on y = 0 (the lake bed); four rocks stand round it. The lake is NOT part of the model:
//         put the water surface at y = rig.water of the model (userData.water). Pieces sunk, splant.
// userData.pose (proof frames): { t, still, act, at }.
const mereBelfryActs = { ring: 3.2 };
function makeSunkenBelfry(opt = {}) {
  mereInit();
  const state = opt.state === 'sunk' ? 'sunk' : 'whole', whole = state === 'whole';
  const R = mereRig('belfry'), root = new THREE.Group();
  const mat = makeMereMat({ glow: whole ? .75 : 0, tint: [.55, .32, .04] });
  const pmat = makeMereMat({ side: THREE.DoubleSide, sway: .06 });
  root.add(mereMesh('belfry.' + state, mat));
  root.add(mereMesh('belfry.' + (whole ? 'wplant' : 'splant'), pmat));
  const parts = {};
  if (whole) { parts.bell = merePivot('belfry.bell', mat, R.bell); root.add(parts.bell); }
  const mine = whole ? ['whole', 'bell', 'wplant'] : ['sunk', 'splant'];
  const names = mereNames('belfry').filter(n => mine.includes(n.split('.')[1]));
  root.userData = {
    tris: mereTris(names), pieces: names.length, parts, state, mat, pmat, water: whole ? 0 : R.water,
    anim: mereBelfryAnim,
    play(name) { if (name === 'ring' && root.userData.state === 'whole') mereStart(root, name); }
  };
  mereCommon(root, [mat, pmat]);
  mereBelfryAnim(root, 0, false, 0);
  return root;
}
function mereBelfryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still);
  u.pmat.userData.u.uTime.value = still ? 0 : tt; u.pmat.userData.u.uSway.value = still ? 0 : .06;
  if (u.state !== 'whole') return;
  u.mat.userData.u.uGlow.value = still ? .75 : .7 + .05 * Math.sin(tt * 1.3) + .02 * Math.sin(tt * 4.1 + 1);
  // the bell: stirs a little in the wind; 'ring' swings it side to side (about the axle, along z), dying away
  let a = still ? 0 : .03 * Math.sin(tt * 1.1) + .012 * Math.sin(tt * 2.7 + 1);
  const A = mereAct(root, dt, mereBelfryActs);
  if (A && A.name === 'ring') { const s = A.at, k = Math.min(1, s / .25); a += .42 * k * Math.exp(-s * .85) * Math.sin(s * 4.4); }
  u.parts.bell.rotation.z = a;
}
