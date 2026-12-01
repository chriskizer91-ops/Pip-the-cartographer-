// Seashell cluster (K1 tropical plant kit, bottom row third): a big pink-and-cream scallop standing up at the back, an orange-striped
// spiral conch lying on its side at the front left, a small pink scallop at the right and a small cream scallop at the front; the
// cluster is about 0.6 m wide, centred on the origin. One still piece: cluster. The two small scallops are open cups, so the
// material is double-sided. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.shells = [{ c: [x, y, z], r }] (big, conch, pink, cream) for simple collision.
// opts: { mat } shares one material between many clusters.
function makeShellCluster(opts = {}) {
  palmsInit();
  const R = palmsRig('shells'), mat = opts.mat || makePalmsMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), cluster = palmsMesh('shells.cluster', mat);
  root.add(cluster);
  const names = palmsNames('shells');
  root.userData = {
    parts: { cluster }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, shells: R.shells,
    anim: palmsShellClusterAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsShellClusterAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }
