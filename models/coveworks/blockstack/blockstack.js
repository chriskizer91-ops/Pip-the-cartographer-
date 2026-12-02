// Sandstone block stack (K2 cove structures kit, bottom row, first): three faceted sandstone blocks about 1 m across, each with a grass
// cap (flat top, a skirt, a ring of hanging faceted tufts and a few upward tufts on the rim). Two blocks stand on the ground (a left,
// b right) and the third (c) rests on both. Each block is its own still piece (root.userData.parts.a / .b / .c) so a level can reuse
// or rearrange them; userData.blocks gives each one's centre, yaw, width and top height. The tuft tips sway in the wind.
// userData.pose is accepted (frozen frames: t sets the wind clock; still = no sway).
function makeBlockStack() {
  coveworksInit();
  const R = coveworksRig('blockstack'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 });
  const root = new THREE.Group(), parts = {};
  for (const k of ['a', 'b', 'c']) { parts[k] = coveworksMesh('blockstack.' + k, mat); root.add(parts[k]); }
  const names = coveworksNames('blockstack');
  root.userData = {
    parts, mat, tris: coveworksTris(names), pieces: names.length, size: R.size, blocks: R.blocks,
    anim: coveworksBlockStackAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksBlockStackAnim(root, t, moving, dt) {
  const u = root.userData, p = u.pose, m = u.mat.userData.u;
  m.uTime.value = coveworksT(root, p && p.t !== undefined ? p.t : t); m.uSway.value = p && p.still ? 0 : .025;
}
