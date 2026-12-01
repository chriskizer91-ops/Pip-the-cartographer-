// Wooden jetty (K2 cove structures kit, top-right): six thick planks laid across a 6 m deck (the fifth plank narrow, as drawn), four
// square posts lashed with two rope turns just under the deck, each post standing on a blue-grey footing stone.
// One still piece: jetty. The plank top is a flat floor Pip can walk on: userData.floor = { y, w, d } (centred on the origin,
// d along z = the jetty's length). The posts poke up through the corners (coveworksRig('jetty').posts / postTops / postHalf).
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeJetty() {
  coveworksInit();
  const R = coveworksRig('jetty'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('jetty.jetty', mat);
  root.add(body);
  const names = coveworksNames('jetty');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, posts: R.posts, postTops: R.postTops, postHalf: R.postHalf,
    anim: coveworksJettyAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksJettyAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }
