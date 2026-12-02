# Test-only JS for the proof pictures (never shipped): surveyQuillView(a, b, g) - the Inkwell Quill turned so a drawn view's fitted camera
# (fit.json: a = turn about y, b = pitch, g = roll) looks straight down -z, for the side-by-side with the art.
D = '/home/claude/work/models/survey/quill/'
code = r'''
function surveyQuillView(a, b, g) {
  const inner = makeInkwellQuill(), grp = new THREE.Group(); grp.add(inner);
  const D1 = [Math.sin(a), 0, Math.cos(a)], R1 = [Math.cos(a), 0, -Math.sin(a)], U1 = [0, 1, 0];
  const D = D1.map((v, i) => Math.cos(b) * v + Math.sin(b) * U1[i]), U = U1.map((v, i) => Math.cos(b) * v - Math.sin(b) * D1[i]), R = R1;
  const R2 = R.map((v, i) => Math.cos(g) * v + Math.sin(g) * U[i]), U2 = U.map((v, i) => Math.cos(g) * v - Math.sin(g) * R[i]);
  const M = new THREE.Matrix4().set(R2[0], R2[1], R2[2], 0, U2[0], U2[1], U2[2], 0, D[0], D[1], D[2], 0, 0, 0, 0, 1);
  inner.applyMatrix4(M);
  grp.userData = { tris: inner.userData.tris, pieces: inner.userData.pieces, parts: inner.userData.parts,
    anim: (r, t, m, dt) => { inner.userData.pose = r.userData.pose || { t: 0, still: true }; inner.userData.anim(inner, t, m, dt); } };
  return grp;
}
'''
open(D + 'out/viewtest.js', 'w').write(code); print('viewtest.js', len(code))
