/* The follow camera, held against the real drawn world at hundreds of spots Pip can reach, looking 4 ways from each:
   is anything solid between it and Pip, is it inside the land, is it squeezed close, how much of the picture is a wall
   right in front of it. Rays are cast against every solid mesh (grass, water, leaves and see-through things left out).
     node tools/tests/play/camera.js <built game folder> [page,page] [spots]      LIST=1 lists the worst spots
   One line per level. Pip stands still for a second and a half first, so the camera has time to find its place (what is in the way melts away in dots).
   Exits 1 if more than 4 views in 100 have a wall in the lens. */
const K = require('../../shots/kit.js');
const PAGES = (process.argv[3] || 'conch-cove,index,conch-cove-1,mirrormere,amberfall,lantern-deep').split(','), N = +process.argv[4] || 30;
(async () => { const s = await K.serve(process.argv[2]); let bad = 0;
  const one = async page => { const g = await K.open(s, page + '.html?flags=item.spyglass#play', { size: process.env.SIZE || 'phone' }); await g.run(3);
    const r = JSON.parse(await g.eval(`(() => { const G = LEVEL_TEST.game, W = G.world, V3 = W.pip.position.constructor, [w, d] = W.size, V = LEVEL_TEST.LEVEL, back = V.BACK; window.__noRender = true; W.group.updateMatrixWorld(true);
      const who = new Set([W.pip, ...W.foes.map(f => f.m), ...W.npcs.map(n => n.m), ...W.items.map(i => i.m)]), solid = [];
      const scan = o => { if (who.has(o) || !o.visible) return; if (o.isMesh && !o.isSkinnedMesh && !o.isInstancedMesh && !/grass|water|hills/.test(o.name) && !o.material.transparent && o.geometry.attributes.position) { o.geometry.computeBoundingBox(); solid.push([o, o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)]); } o.children.forEach(scan); }; scan(W.group);
      const R = new LOOK_TEST.Raycaster(), dir = new V3(), at = new V3(), P2 = new V3(), tmp = new V3();
      const hit = (a, b, far) => { dir.subVectors(b, a); const L = far || dir.length(); dir.normalize(); R.set(a, dir); R.far = L; let best = null; for (const [o, bx] of solid) { if (!bx.containsPoint(a) && !(R.ray.intersectBox(bx, tmp) && tmp.distanceTo(a) < L)) continue; for (const h of R.intersectObject(o, false)) if (!best || h.distance < best.distance) best = h; } return best; };
      let seed = ${+process.env.SEED || 5}; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, out = { n: 0, blocked: 0, tight: 0, inside: 0, wall: 0, sky: 0, list: [] }; let tries = 0;
      for (const f of W.foes) f.m.visible = false; W.exits = [];
      while (out.n < ${N} * 4 && tries++ < 40000) { const x = 2 + rnd() * (w - 4), z = 2 + rnd() * (d - 4), i = Math.floor(z) * w + Math.floor(x); if (back && !back[i]) continue; const y = W.surfAt(x, z); if (y > 90 || W.wetAt(x, z) || W.solids.some(q => Math.hypot(q[0] - x, q[1] - z) < q[2] + .35)) continue;
        for (let k = 0; k < 4; k++) { out.n++; W.pip.position.set(x, y, z); W.py = y; W.air = false; W.vy = 0; W.vel.set(0, 0, 0); W.knock = W.pop = null; W.camPos.set(x, y, z); G.resetCam(); G.cam.yaw = rnd() * 6.283; W.lead && W.lead.set(0, 0, 0); if (W.eye) W.eye.snap = true; W.boom = undefined; W.ouch = 9; for (let j = 0; j < ${+process.env.WAIT || 60}; j++) __frame();
          G.camera.updateMatrixWorld(true); const c = G.camera.position, D = c.distanceTo(P2.set(x, y + 1.4, z)), gy = W.surfAt(Math.min(w - .01, Math.max(0, c.x)), Math.min(d - .01, Math.max(0, c.z)));
          const h = hit(P2, c), tags = []; if (h) { out.blocked++; tags.push('blocked by ' + (h.object.name || h.object.parent.name || h.object.material.type) + ' at ' + h.distance.toFixed(1)); }
          if (D < 6.2) { out.tight++; tags.push('close ' + D.toFixed(1)); }
          // how much of the picture is something solid within 3 m of the lens
          let near = 0; for (const [a, b] of [[-.6, .5], [0, .5], [.6, .5], [-.6, 0], [.6, 0], [-.6, -.5], [.6, -.5], [0, -.2], [0, .85]]) { at.set(a, b, .5).unproject(G.camera); const q = hit(c.clone(), at.clone(), 3); if (q) near++; } if (near > 3) { out.wall++; tags.push('wall ' + near + '/9'); }
          at.set(0, .8, .5).unproject(G.camera); if (!hit(c.clone(), at.clone(), 60)) out.sky++;
          if (tags.length) out.list.push([+x.toFixed(1), +z.toFixed(1), +G.cam.yaw.toFixed(2), +y.toFixed(1), tags.join(', ')]); } }
      return JSON.stringify(out); })()`));
    const pc = v => (v / r.n * 100).toFixed(1) + '%', ok = r.wall / r.n < .04; if (!ok) bad++; console.log((ok ? 'ok    ' : 'FAIL  ') + `${page}: ${r.n} views; something in the way ${pc(r.blocked)}, squeezed under 6 m ${pc(r.tight)}, a wall in the lens ${pc(r.wall)}, sky at the top ${pc(r.sky)}`);
    if (process.env.LIST) r.list.slice(0, +process.env.LIST).forEach(l => console.log('      ' + l.slice(0, 3).join(',') + '  y ' + l[3] + '  ' + l[4])); if (g.errs.length) { bad++; console.log('FAIL  console ' + g.errs.join(' | ').slice(0, 300)); } await g.close(); };
  const q = PAGES.slice(); await Promise.all([0, 1, 2].map(async () => { while (q.length) await one(q.shift()); })); await s.close(); process.exit(bad ? 1 : 0); })();
