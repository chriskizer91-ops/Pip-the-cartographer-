# Test-only JS for the proof pictures (never shipped): the game's own Pip (makePip, animPip and the Clover Blade code copied verbatim
# from src/app.js lines 6-328 and 1264-1380, read at build time) + wrappers:
#   spyglassView(a, b, g, ext)  - the spyglass turned so a drawn view's camera (fit.json) looks straight down -z (for the side-by-side)
#   spyglassPip(o)              - the game's Pip with the spyglass in his sword paw (handL) instead of the blade, posed by o.joints
import os
W = '/home/claude/work/'; D = W + 'models/survey/spyglass/'
L = open(W + 'src/app.js').read().split('\n')
code = '\n'.join(L[5:328]) + '\n' + '\n'.join(L[1263:1380])
code += r'''
function spyglassView(a, b, g, ext) {
  const inner = makeSpyglass(), grp = new THREE.Group(); grp.add(inner);
  const D1 = [0, Math.sin(a), Math.cos(a)], R1 = [0, -Math.cos(a), Math.sin(a)], U1 = [1, 0, 0];
  let D = D1.map((v, i) => Math.cos(b) * v + Math.sin(b) * U1[i]), U = U1.map((v, i) => Math.cos(b) * v - Math.sin(b) * D1[i]), R = R1;
  const R2 = R.map((v, i) => Math.cos(g) * v + Math.sin(g) * U[i]), U2 = U.map((v, i) => Math.cos(g) * v - Math.sin(g) * R[i]);
  const M = new THREE.Matrix4().set(R2[0], R2[1], R2[2], 0, U2[0], U2[1], U2[2], 0, D[0], D[1], D[2], 0, 0, 0, 0, 1);
  inner.applyMatrix4(M);
  grp.userData = { tris: inner.userData.tris, pieces: inner.userData.pieces, parts: inner.userData.parts,
    anim: (r, t, m, dt) => { inner.userData.pose = r.userData.pose && (r.userData.pose.act || r.userData.pose.ext !== undefined) ? r.userData.pose : { t, still: true, ext: ext || 0 };
      inner.userData.anim(inner, t, m, dt); } };
  return grp;
}
function spyglassPip(o) {
  const pip = makePip(), J = pip.userData.J; J.handL.remove(J.sword);
  const glass = makeSpyglass(); glass.rotation.set(...o.rot); glass.position.set(...(o.pos || [0, 0, 0])); J.handL.add(glass);
  pip.userData.forceFace = o.face || 'happy';
  pip.userData.anim = (m, t, mv, dt) => { animPip(m, 0, false, 0); for (const j in o.joints) J[j].rotation.set(...o.joints[j]);
    if (o.yaw) m.rotation.y = o.yaw; };
  pip.userData.tris += glass.userData.tris - J.sword.userData.tris; return pip;
}
'''
open(D + 'out/piptest.js', 'w').write(code); print('piptest.js', len(code))
