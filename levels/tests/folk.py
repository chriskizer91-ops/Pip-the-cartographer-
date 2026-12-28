"""The cove's folk, proved with the game's own code (frames stepped by hand, 1/60 s each):
Snapclaw hides as a block, wakes when Pip comes close, shrugs off a hit from in front, takes one from behind
and pinches if Pip stands in front of it; Odo and Bramble talk; Shellback carries Pip across the lagoon
to Hermit's Strand, Pip steps off onto dry sand, and Shellback comes back to fetch him when he waits."""
import asyncio, json
from tlib import async_playwright, open_page
JS = """(() => {
  const g = T.g, W = T.W, C = COVE_TEST.LEVEL, V = W.pip.position.constructor, out = {}, said = new Set(), toast = document.getElementById('toast');
  const step = (n, fn) => T.run(n, i => { said.add(toast.textContent); return fn ? fn(i) : false; });
  const r2 = v => Math.round(v * 100) / 100;
  out.cast = { foes: W.foes.map(f => f.k).join(' '), npcs: W.npcs.length };
  // ---- Snapclaw ----
  const sc = W.foes.find(f => f.k === 'snapclaw'), m = sc.m, h = sc.home;
  // start 7 m away on the same ground (the first direction that is level, dry land)
  const near = (x, z, y, d) => { for (let k = 0; k < 16; k++) { const a = k * Math.PI / 8, px = x + Math.sin(a) * d, pz = z + Math.cos(a) * d;
    if (!W.wetAt(px, pz) && Math.abs(W.surfAt(px, pz) - y) < .8) return [px, pz]; } return [x, z + d]; };
  const s0 = near(h.x, h.z, m.position.y, 5.5); T.place(s0[0], s0[1], Math.atan2(h.x - s0[0], h.z - s0[1])); step(30); out.farAway = sc.st;
  W.target = new V(h.x, 0, h.z); step(240, () => Math.hypot(W.pip.position.x - m.position.x, W.pip.position.z - m.position.z) < 3); W.target = null; step(70); out.close = sc.st; out.closeInfo = { d: r2(Math.hypot(W.pip.position.x - m.position.x, W.pip.position.z - m.position.z)), py: r2(W.py), y: r2(m.position.y), start: s0.map(r2), home: [r2(h.x), r2(h.z)] };
  const fw = () => new V(Math.sin(m.rotation.y), 0, Math.cos(m.rotation.y));
  const stand = (k) => { const f = fw(), p = m.position.clone().addScaledVector(f, k); T.place(p.x, p.z, Math.atan2(m.position.x - p.x, m.position.z - p.z)); };
  W.hearts = 3; W.ouch = 0; sc.cd = 3; stand(1.9); g.attack(); step(30); out.frontHit = { hits: sc.hits, clink: !!W.told['guard.snapclaw'] };
  W.hearts = 3; W.ouch = 0; sc.cd = 3; stand(-1.9); g.attack(); step(30); out.backHit = { hits: sc.hits };
  sc.hits = 0; W.hearts = 3; W.ouch = 0; sc.cd = 0; sc.pinchT = undefined; stand(1.7); step(150); out.pinched = { heartsLeft: W.hearts };
  W.hearts = 3; W.ouch = 0;
  // ---- talking ----
  for (const n of W.npcs.filter(n => !n.ferry)) { const q = near(n.m.position.x, n.m.position.z, n.m.position.y, 2.2); T.place(q[0], q[1], 0); step(40); }
  out.said = [...said].filter(s => /^(Odo|Bramble)/.test(s));
  // ---- the ferry ----
  const n = W.npcs.find(n => n.ferry), F = n.ferry; let pops = 0;
  T.place(F.landA[0], F.landA[1], 0); W.target = new V(F.mv.x, 0, F.mv.z); step(400, () => { if (W.pop) pops++; return F.mv.rider && Math.hypot(W.pip.position.x - F.mv.x, W.pip.position.z - F.mv.z) < .5; }); W.target = null;
  out.boarded = { rider: F.mv.rider, deckY: r2(F.mv.y), pipY: r2(W.py) };
  let frames = step(3000, () => { if (W.pop) pops++; return F.state === 'dock' && F.at === 'b'; });
  out.crossed = { seconds: r2(frames / 60), at: F.at, onDeck: r2(Math.hypot(W.pip.position.x - F.mv.x, W.pip.position.z - F.mv.z)), pops };
  W.target = new V(F.landB[0], 0, F.landB[1]); step(400, () => { if (W.pop) pops++; return Math.hypot(W.pip.position.x - F.landB[0], W.pip.position.z - F.landB[1]) < .5; }); W.target = null; step(60);
  out.ashore = { x: r2(W.pip.position.x), z: r2(W.pip.position.z), y: r2(W.py), dry: !W.wetAt(W.pip.position.x, W.pip.position.z), trap: !!W.trapAt(W.pip.position.x, W.pip.position.z), pops };
  T.place(F.landA[0], F.landA[1], 0); frames = step(3000, () => F.state === 'dock' && F.at === 'a'); out.fetched = { seconds: r2(frames / 60), at: F.at };
  out.ferrySaid = [...said].filter(s => /^Shellback/.test(s));
  return out; })()"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p, phone=False)
        print(json.dumps(await pg.evaluate(JS), indent=1))
        print('errors:', errs[:5])
        await b.close()
asyncio.run(main())
