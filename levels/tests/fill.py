"""Conch Cove Extended's fill, proved with the game's own code (frames by hand, 1/60 s each), from a fresh journey.
    levels/tests/run.sh conch-cove-1 fill.py      (PAGE='index.html?flags=item.spyglass' for the pins)"""
import asyncio, json, os
from tlib import async_playwright, open_page
JS = """(() => {
  const g = T.g, W = T.W, C = COVE_TEST.LEVEL, J = COVE_TEST.J, V = W.pip.position.constructor, out = {}, said = [], toast = document.getElementById('toast');
  const step = (n, fn) => T.run(n, i => { const tx = toast.textContent; if (tx && said[said.length - 1] !== tx) said.push(tx); return fn ? fn(i) : false; });
  const r2 = v => Math.round(v * 100) / 100, P = () => W.pip.position;
  const face = (x, z) => Math.atan2(x - P().x, z - P().z);
  const swing = (x, z) => { W.pip.rotation.y = face(x, z); g.attack(); step(30); };
  const walkTo = (x, z, n = 600) => { W.target = new V(x, 0, z); const k = step(n, () => Math.hypot(P().x - x, P().z - z) < .5); W.target = null; step(10); return k < n; };
  out.counts = { coins: W.items.filter(i => i.k === 'coin').length, chests: W.chests.length, hidden: W.chests.filter(c => c.hidden).length, boulders: W.cracks.length,
    signs: W.signs.map(s => s.text), pins: W.zones.length, snapclaws: W.foes.filter(f => f.k === 'snapclaw').length, thornbugs: W.foes.filter(f => f.k === 'thornbug2').length, npcs: W.npcs.map(n => n.id), journey: J.all() };
  // every Snapclaw has a real block stack beside it
  out.crabNextToBlock = W.foes.filter(f => f.k === 'snapclaw').map(f => { let best = 99; for (const [x, z] of C.STACKS) best = Math.min(best, Math.hypot(x - f.home.x, z - f.home.z)); return r2(best); });
  // ---- a boulder secret: the chest can't be reached until the boulder breaks
  out.boulders = C.ALCOVES.map(([x0, z0, x1, z1, fl, bx, bz, cx, cz], i) => {
    const k = W.cracks[i], ch = W.chests[i], dir = Math.atan2(bx - cx, bz - cz), sx = bx + Math.sin(dir) * 2.2, sz = bz + Math.cos(dir) * 2.2;
    T.place(sx, sz, 0); const before = walkTo(cx, cz, 300), dBefore = r2(Math.hypot(P().x - cx, P().z - cz));
    T.place(sx, sz, 0); const c0 = W.coins; for (let h = 0; h < 3; h++) swing(bx, bz); step(120);
    const after = walkTo(cx + Math.sin(dir) * 1.3, cz + Math.cos(dir) * 1.3, 400); swing(cx, cz); step(30);
    return { reachedBefore: before, distBefore: dBefore, broken: !k.m.parent || k.crumble !== undefined, reachedAfter: after, opened: ch.opened, coinsGot: W.coins - c0 };
  });
  // ---- the chain: crank, then the posts low, middle, high, then the horn
  const odo = W.npcs.find(n => n.id === 'odo'); out.odoBefore = J.linesFor(odo).lines[0];
  const sl = C.SLUICE; T.place(sl.x + 1.2, sl.z - 1.8, 0); swing(sl.x + .26, sl.z - .8); step(10);
  out.crank = { running: J.has('cove.millRunning'), wheel: C.built.F && W.cull.length >= 0 ? (() => { let s = null; W.group.traverse(o => { if (o.userData && o.userData.wheelSpeed !== undefined) s = o.userData.wheelSpeed; }); return s; })() : null, said: said[said.length - 1] };
  out.odoAfter = J.linesFor(odo).lines[0];
  const posts = C.CONCHS.map(([x, z]) => [x + 1.15, z]), blow = i => { const [x, z] = posts[i]; T.place(x - 1.1, z + .8, 0); swing(x, z); step(20); };
  blow(1); out.wrongOrder = { open: J.has('cove.clamOpen'), said: said[said.length - 1] };
  blow(0); blow(1); blow(2); step(140);
  out.posts = { open: J.has('cove.clamOpen'), said: said.slice(-4) };
  const horn = W.items.find(i => i.k === 'conch_horn'); out.hornShows = horn.m.visible;
  T.place(C.CLAM.x - 3, C.CLAM.z, 0); walkTo(horn.m.position.x, horn.m.position.z, 300); step(30);
  out.horn = { got: J.has('item.conch_horn'), said: said[said.length - 1] }; out.odoLast = J.linesFor(odo).lines[0];
  // ---- the loft: up the gangway from the terrace to the teacher's rolled map
  T.place(139.5, 122.5, 0); const up = walkTo(139.4, 133, 600);
  out.loft = { walkedUp: up, y: r2(W.py), clue: J.has('clue.cove'), said: said.filter(s => /rolled map/.test(s)).length > 0 };
  // ---- the hidden chest on Hermit's Strand shows when Pip comes close
  const hid = W.chests.find(c => c.hidden); T.place(hid.m.position.x - 6, hid.m.position.z - 3, 0); const v0 = hid.m.visible; walkTo(hid.m.position.x - 1.8, hid.m.position.z - 1, 300);
  out.hidden = { before: v0, after: hid.m.visible };
  // ---- the pins and the X (needs the spyglass: the address sets it)
  out.pins = C.PINS.map(([x, z]) => { T.place(x - 2.5, z, 0); walkTo(x, z, 200); step(20); return J.get('pins.cove'); });
  const dig = W.hits.find(h => h.r === 1.6 && Math.hypot(h.x - C.DIG[0], h.z - C.DIG[1]) < .1);
  step(5); out.xShows = !dig.off;
  T.place(C.DIG[0] - 1.6, C.DIG[1], 0); swing(C.DIG[0], C.DIG[1]); step(20);
  out.fragment = { got: J.has('fragment.cove'), said: said[said.length - 1] };
  out.end = J.all();
  return out; })()"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p, phone=False)
        print(json.dumps(await pg.evaluate(JS), indent=1)); print('errors:', errs[:5]); await b.close()
asyncio.run(main())
