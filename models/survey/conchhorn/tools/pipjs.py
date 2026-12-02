# Test-only JS for the proof pictures (never shipped): the game's own Pip (makePip, animPip and the Clover Blade code copied verbatim
# from src/app.js lines 6-328 and 1264-1380, read at build time) + wrappers:
#   conchView(a, b, g)  - the conch horn turned so a drawn view's camera (fit.json: yaw a, pitch b, roll g) looks straight down -z
#   conchPip(o)         - the game's Pip with the horn at his mouth (on his head joint), the sword taken away, arms posed by o.joints
import os
W = '/home/claude/work/'; D = W + 'models/survey/conchhorn/'
L = open(W + 'src/app.js').read().split('\n')
code = '\n'.join(L[5:328]) + '\n' + '\n'.join(L[1263:1380])
code += r'''
function conchView(a, b, g) {
  const inner = makeConchHorn(), grp = new THREE.Group(); grp.add(inner);
  const D = new THREE.Vector3(Math.cos(a) * Math.cos(b), Math.sin(b), Math.sin(a) * Math.cos(b));
  let R = new THREE.Vector3(0, 1, 0).cross(D).normalize(), U = D.clone().cross(R);
  const R2 = R.clone().multiplyScalar(Math.cos(g)).addScaledVector(U, Math.sin(g)), U2 = U.clone().multiplyScalar(Math.cos(g)).addScaledVector(R, -Math.sin(g));
  const M = new THREE.Matrix4().set(R2.x, R2.y, R2.z, 0, U2.x, U2.y, U2.z, 0, D.x, D.y, D.z, 0, 0, 0, 0, 1);
  inner.applyMatrix4(M);
  grp.userData = { tris: inner.userData.tris, pieces: inner.userData.pieces, parts: inner.userData.parts,
    play: n => inner.userData.play(n),
    anim: (r, t, m, dt) => { inner.userData.pose = r.userData.pose; inner.userData.anim(inner, t, m, dt); } };
  return grp;
}
function conchPip(o) {
  const pip = makePip(), J = pip.userData.J; J.handL.remove(J.sword);
  const horn = makeConchHorn(); horn.rotation.set(...o.rot); horn.position.set(...o.pos); J.head.add(horn);
  pip.userData.forceFace = o.face || 'happy';
  pip.userData.anim = (m, t, mv, dt) => { animPip(m, 0, false, 0); for (const j in o.joints) J[j].rotation.set(...o.joints[j]);
    J.head.rotation.set(0, 0, 0); horn.userData.pose = o.hornPose || { t: 0, still: true }; horn.userData.anim(horn, 0, false, 0); };
  pip.userData.tris += horn.userData.tris - J.sword.userData.tris; return pip;
}
'''
open(D + 'out/piptest.js', 'w').write(code); print('piptest.js', len(code))
