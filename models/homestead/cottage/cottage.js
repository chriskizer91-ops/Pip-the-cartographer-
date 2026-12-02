// Pip's map cottage (H2 sheet). makeMapCottage() -> THREE.Group; base y = 0, faces +z (the round teal door and the big map window),
// the round stone house centred on the origin (wall radius 3.5 m), 1 unit = 1 m; the scroll rack stands front-left, the laundry post
// on the +x side, the leaning chimney at the back right.
// Pieces: body (walls, thatch, chimney, arches, the room with the map table behind the window, lanterns, rack, post, rope, rocks),
// door (hinged on its left edge, opens outward: play('open') / play('close'), it stays open or shut), glass (the big window's pane:
// a faint warm additive glow, the map table shows through it), plants (ferns, hibiscus, ivy and
// the teal cloth: double-sided, they sway in the wind). The thatch tufts and the rope sway lightly too. The lantern glass and the lamp
// inside glow fully, the room seen through the big window glows warm (atlas alpha), with a gentle lamp flicker.
// userData.pose (proof frames): { t, still, act, at, door (0 shut .. 1 open) }.
const homesteadCottageActs = { open: .9, close: .9 };
const homesteadCottageEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeMapCottage() {
  homesteadInit();
  const R = homesteadRig('cottage'), root = new THREE.Group();
  const mat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02], sway: .08 });
  const dmat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02] });
  const pmat = makeHomesteadMat({ side: THREE.DoubleSide, sway: .1 });
  root.add(homesteadMesh('cottage.body', mat));
  root.add(homesteadMesh('cottage.plants', pmat));
  const gmat = makeHomesteadFxMat(1); const glass = homesteadMesh('cottage.glass', gmat); glass.renderOrder = 2; root.add(glass);
  const door = homesteadPivot('cottage.door', dmat, R.door); root.add(door);
  const names = homesteadNames('cottage');
  root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { door }, mat, dmat, pmat, gmat,
    door: 0, doorFrom: 0, doorTo: 0,
    anim: homesteadCottageAnim,
    play(name) {
      const u = root.userData; if (!homesteadCottageActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; homesteadStart(root, name);
    }
  };
  homesteadCommon(root, [mat, dmat, pmat], [gmat]);
  homesteadCottageAnim(root, 0, false, 0);
  return root;
}
function homesteadCottageAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still), R = homesteadRig('cottage');
  // wind: ferns, flowers, ivy, cloth (plants) and the thatch tufts and rope (body) sway; a frozen still frame stops them
  const wt = still ? 0 : tt; u.mat.userData.u.uTime.value = wt; u.pmat.userData.u.uTime.value = wt;
  u.mat.userData.u.uSway.value = still ? 0 : .08; u.pmat.userData.u.uSway.value = still ? 0 : .1;
  // door: one-shots ease it open (outward) or shut; it keeps its last state
  const A = homesteadAct(root, dt, homesteadCottageActs);
  if (A) {
    const s = homesteadCottageEase(A.at / homesteadCottageActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  u.parts.door.rotation.y = u.door * R.doorOpen;
  // lamp-light flicker of the lanterns and the lit room
  const g = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
  u.mat.userData.u.uGlow.value = g; u.dmat.userData.u.uGlow.value = g; u.gmat.userData.u.uAmt.value = g / .6;
}
