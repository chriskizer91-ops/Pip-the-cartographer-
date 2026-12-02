// Leaning palm (K1 tropical plant kit, top row middle): a 6 m palm whose seven-sided ringed trunk rises from a flared foot and bends
// about 4.8 m out toward +x, nine saw-toothed fronds (seven as drawn, two more at the back) and three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('leaningpalm').crown, so the game can hide or drop them).
// The trunk keeps one flat face on top of its bend: userData.line = { a, b, w, pts } runs along the middle of that face, from just
// above the foot (a) to the last ring before the coconuts (b); w = the flat face's width; pts = the bend itself (8 points, a .. b),
// so Pip can follow the curve rather than the straight chord a -> b (which runs inside the trunk). Model frame, before any rotation.
// Moves: the fronds sway in the wind (the material's opt.sway, phase from the palm's world position so a grove never sways in step);
// the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.foot = { r } (flared foot), userData.canopy = { c, y, r }, userData.crown.
function makeLeaningPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('leaningpalm'), sw = PALMS_LEANINGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('leaningpalm.palm', mat), nuts = palmsPivot('leaningpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('leaningpalm'), L = R.line;
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    line: { a: L.a.slice(), b: L.b.slice(), w: L.w, pts: L.pts.map(p => p.slice()) },
    anim: palmsLeaningPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsLeaningPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_LEANINGPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsLeaningPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}
