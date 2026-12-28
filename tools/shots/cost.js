/* What a level's picture is made of: node tools/shots/cost.js <dist> <page> ["x,z"]
   Triangles and draws by kind of thing (in the picture, and again in the shadow pass), most first. */
const K = require('./kit.js');
(async () => { const s = await K.serve(process.argv[2]), g = await K.open(s, process.argv[3] + '#play', { size: 'phone' });
  if (process.argv[4]) { const [x, z] = process.argv[4].split(','); await g.eval(`(()=>{const W=LEVEL_TEST.game.world;W.pip.position.set(${x},0,${z});W.py=W.surfAt(${x},${z});W.camPos.copy(W.pip.position).setY(W.py);LEVEL_TEST.game.resetCam()})()`); }
  await g.run(40);
  const r = await g.eval(`(() => { const G = LEVEL_TEST.game, sc = G.scene, out = {}, cams = [['see', G.camera], ['shade', LOOK_TEST.sun.shadow.camera]];
    for (const [w, cam] of cams) { const f = new cam.projectionMatrix.constructor().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), fr = new (LOOK_TEST.Frustum)().setFromProjectionMatrix(f);
      sc.traverseVisible(o => { if (!(o.isMesh || o.isPoints)) return; if (w === 'shade' && !o.castShadow) return; if (o.frustumCulled && !o.isSkinnedMesh && !fr.intersectsObject(o)) return;
        const g = o.geometry, n = (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : g.isInstancedBufferGeometry ? g.instanceCount : 1);
        let p = o, name = o.name; while (!name && p) { name = p.name; p = p.parent; } name = name || (o.material.customProgramCacheKey ? String(o.material.customProgramCacheKey()).slice(0, 26) : o.material.type); const k = w + ' ' + name, q = out[k] ||= [0, 0]; q[0] += Math.round(n); q[1]++; }); }
    return Object.entries(out).sort((a, b) => b[1][0] - a[1][0]); })()`);
  let t = 0, d = 0; for (const [k, [n, c]] of r) { t += n; d += c; console.log(String(n).padStart(8), String(c).padStart(4), k); } console.log(String(t).padStart(8), String(d).padStart(4), 'all, counting every mesh whole'); const st = await g.eval(`(() => { const R = LEVEL_TEST.game.renderer, i = R.info; i.autoReset = false; i.reset(); R.shadowMap.needsUpdate = true; __frame(); const o = [i.render.triangles, i.render.calls]; i.autoReset = true; return o; })()`); console.log(String(st[0]).padStart(8), String(st[1]).padStart(4), 'really drawn, shadows too (some levels cut big meshes to what can be seen)'); await g.close(); await s.close(); })();
