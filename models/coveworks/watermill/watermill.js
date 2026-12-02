// Watermill (H1 sheet). makeWatermill() -> THREE.Group; base y = 0, faces +z (the porch and front door), the waterwheel on the +x side,
// centred on its footprint, 1 unit = 1 m (8.3 m to the ridge, 10.2 m to the rooster's comb).
// Pieces: body (house, roofs, chimney, porch, deck, railings, windows, ivy, balcony, flume frame), wheel (turns on its axle along x:
// userData.wheelSpeed rad/s, default 0.6, the front of the wheel goes down under the falling water), door (hinged on its right edge,
// play('open') / play('close'), it stays open or shut), vane (the rooster and arrow, wanders slowly about its spindle), water (
// sheets: the fall from the flume, the fall under the wheel, the foam; userData.setWater(false) hides it). The lit windows and the porch
// lantern glow (atlas alpha). userData.floor = the balcony on the ridge Pip can stand on: { y, w, d, x, z } (x, z = its centre).
// userData.pose (proof frames): { t, still, act, at, wheel (angle), door (0 shut .. 1 open), vane (angle), water (bool) }.
const coveworksWatermillActs = { open: .9, close: .9 };
const coveworksWatermillEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeWatermill() {
  coveworksInit();
  const R = coveworksRig('watermill'), root = new THREE.Group();
  const mat = makeCoveworksMat({ glow: .6, tint: [.45, .25, .02] }), vmat = makeCoveworksMat({ side: THREE.DoubleSide });
  // the water sheets keep the drawn blue and white foam: the baked material, both faces, a little glow (an additive light washed them out
  // to white on the sand-coloured ground); the level shows or hides them with userData.setWater(on)
  const wmat = makeCoveworksMat({ side: THREE.DoubleSide, glow: .35, tint: [.05, .12, .2], lit: .2 });
  root.add(coveworksMesh('watermill.body', mat));
  const wheel = coveworksPivot('watermill.wheel', mat, R.wheel); root.add(wheel);
  const door = coveworksPivot('watermill.door', mat, R.door); root.add(door);
  const vane = coveworksPivot('watermill.vane', vmat, R.vane); root.add(vane);
  const water = coveworksMesh('watermill.water', wmat); root.add(water);
  const names = coveworksNames('watermill');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: { wheel, door, vane }, water, mat,
    wheelSpeed: .6, wheelAng: 0, door: 0, doorFrom: 0, doorTo: 0,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z },
    anim: coveworksWatermillAnim,
    play(name) {
      const u = root.userData; if (!coveworksWatermillActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; coveworksStart(root, name);
    },
    setWater(on) { water.visible = !!on; }
  };
  coveworksCommon(root, [mat, vmat, wmat]);
  coveworksWatermillAnim(root, 0, false, 0);
  return root;
}
function coveworksWatermillAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), still = !!(Q && Q.still), P = u.parts;
  // wheel: turns steadily (a frozen frame can set its angle)
  if (Q && Q.wheel !== undefined) u.wheelAng = Q.wheel; else if (Q) u.wheelAng = still ? 0 : tt * u.wheelSpeed; else u.wheelAng += (dt || 0) * u.wheelSpeed;
  P.wheel.rotation.x = u.wheelAng;
  // door: one-shots ease it open (outward, onto the porch) or shut; it keeps its last state
  const A = coveworksAct(root, dt, coveworksWatermillActs);
  if (A) {
    const s = coveworksWatermillEase(A.at / coveworksWatermillActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  P.door.rotation.y = u.door * 1.45;
  // the rooster wanders slowly with the wind
  P.vane.rotation.y = Q && Q.vane !== undefined ? Q.vane : (still ? 0 : .9 * Math.sin(tt * .11) + .3 * Math.sin(tt * .37 + 1.3));
  if (Q && Q.water !== undefined) u.water.visible = !!Q.water;
  // lamp-light flicker of the lit windows and lantern
  u.mat.userData.u.uGlow.value = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
}
