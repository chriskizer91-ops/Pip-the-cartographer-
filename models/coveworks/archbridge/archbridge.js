// Stone arch footbridge (K2 sheet, top row middle). makeArchBridge() -> THREE.Group; base y = 0, 1 unit = 1 m, centred on its
// footprint. The span runs along z (8 m end to end): the stepped stone landing is the +z end, the deck curves up to the crown (2.5 m)
// over a 5.8 m wide stone arch and down to the right end (-z) with its stone pillar and grassy ledge; the drawn arch face is +x.
// Pieces: body (arch ring of whole voussoir stones, spandrels, landing, end blocks, timber posts and rails), grass (tufts that sway
// in the wind). userData.floor = the walking surface along the span: { profile: [[z, y], ...] (landing top, then the deck curve),
// w (clear width between the railing posts), x (deck centre) }. No one-shots. userData.pose: { t, still } freezes the grass.
function makeArchBridge() {
  coveworksInit();
  const R = coveworksRig('archbridge'), root = new THREE.Group();
  const mat = makeCoveworksMat({}), gmat = makeCoveworksMat({ sway: .05, swayFreq: .8 });
  root.add(coveworksMesh('archbridge.body', mat));
  root.add(coveworksMesh('archbridge.grass', gmat));
  const names = coveworksNames('archbridge');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: {}, gmat,
    floor: { profile: R.floor.profile.map(p => p.slice()), w: R.floor.w, x: R.floor.x },
    anim: coveworksArchBridgeAnim,
    play(name) { }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksArchBridgeAnim(root, 0, false, 0);
  return root;
}
function coveworksArchBridgeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still);
  u.gmat.userData.u.uTime.value = coveworksT(root, t);
  u.gmat.userData.u.uSway.value = still ? 0 : .05;
}
