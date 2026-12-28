"""The bigger jump, the Dash and the dash attack, measured with the game's own code at exactly 60 frames a second."""
import asyncio, sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from tlib import *
JS = r"""() => { const g = T.g, W = T.W, out = {}, F = 16, r2 = v => +v.toFixed(2), u = W.pip.userData;
  const flat = () => T.arena(() => F);
  function hop(second) { flat(); T.place(10, 120); g.jump(); let top = 0, did = false;
    const n = T.run(300, i => { top = Math.max(top, W.py - F); if (i > 0 && !W.air) return true; if (second && !did && W.vy <= 0) { did = true; g.jump(); } }); return [r2(top), r2(n / 60)]; }
  out.singleJump = hop(false); out.doubleJump = hop(true);
  function leap(push, two) { flat(); T.place(10, 125); g.setStick(0, push); T.run(70); const z0 = W.pip.position.z; g.jump(); let did = false;
    T.run(300, i => { if (i > 0 && !W.air) return true; if (two && !did && W.vy <= 0) { did = true; g.jump(); } }); g.setStick(0, 0); return r2(z0 - W.pip.position.z); }
  out.walkJumpLength = leap(.5); out.runJumpLength = leap(1); out.runDoubleJumpLength = leap(1, true);
  // climbing: a step of h metres just ahead
  function climb(h, two) { T.arena((x, z) => z < 118 ? F + h : F); T.place(10, 119.2); g.setStick(0, .5); g.jump(); let did = false;
    T.run(140, i => { if (two && !did && W.vy <= 0) { did = true; g.jump(); } }); g.setStick(0, 0); return W.py > F + h - .05 && W.pip.position.z < 118; }
  out.climbOneJump = { '2.5m': climb(2.5), '2.8m': climb(2.8), '3m': climb(3) };
  out.climbTwoJumps = { '4m': climb(4, true), '5m': climb(5, true), '5.5m': climb(5.5, true), '6m': climb(6, true), '8m': climb(8, true) };
  // dash on the ground, from a run, and in the air
  function dashTest(fromRun, inAir) { flat(); T.place(10, 125); if (fromRun) { g.setStick(0, 1); T.run(60); } const z0 = W.pip.position.z; let top = 0;
    if (inAir) { g.jump(); T.run(12); } const y0 = W.py; g.dash(); const zs = W.pip.position.z; let peak = 0, ymin = 99, ymax = -99;
    T.run(13, () => { peak = Math.max(peak, Math.hypot(W.vel.x, W.vel.z)); ymin = Math.min(ymin, W.py); ymax = Math.max(ymax, W.py); });
    const r = { peakSpeed: r2(peak), metresIn022s: r2(zs - W.pip.position.z) }; if (inAir) r.heightChangeDuringDash = r2(ymax - ymin);
    T.run(10); r.speedAfter = r2(Math.hypot(W.vel.x, W.vel.z)); g.setStick(0, 0); T.run(60); return r; }
  out.dashStanding = dashTest(false); out.dashFromRun = dashTest(true); out.airDash = dashTest(true, true);
  { flat(); T.place(10, 125); g.dash(); T.run(3); const ok = g.dash(); out.secondDashRightAway = W.dashCd > 0 ? 'waits ' + r2(W.dashCd) + ' s' : 'went'; T.run(60); }
  // a Thornbug in the cove, made the way the room loader makes one
  const M = COVE_TEST.MODELS, ROOMS = COVE_TEST.ROOM;
  function bug(x, z) { const m = M.makeThornbug(), mat = M.makeMat({ grain: 14, amt: .2 }); m.traverse(o => { if (o.isMesh) o.material = mat; }); m.position.set(x, W.surfAt(x, z), z); m.scale.setScalar(1.15); W.group.add(m);
    const V = W.pip.position.constructor, f = { k: 'thornbug', m, mat, home: new V(x, 0, z), patrol: [x - 5, z - 5, 10, 10], goal: new V(x, 0, z), wait: 9, vel: null, hits: 0 }; W.foes.push(f); return f; }
  T.real(); const f = bug(30, 76); let bb = 0; f.m.traverse(o => { if (o.isMesh) { o.geometry.computeBoundingBox(); bb = Math.max(bb, o.geometry.boundingBox.max.y * 1.15); } }); out.thornbugHeight = r2(bb);
  // one jump clears it: the top of a jump against the bug's height
  out.jumpClearsBugBy = r2(out.singleJump[0] - bb);
  // dash attack: run toward the bug, dash, and Attack while dashing
  T.place(30, 84); g.setStick(0, 1); T.run(20); g.dash(); T.run(2); g.attack(); const h0 = f.hits; let hitAt = null;
  T.run(30, i => { if (hitAt === null && (f.hits > h0 || f.poof !== undefined)) hitAt = i; }); g.setStick(0, 0);
  out.dashAttack = { started: W.dashId > 0, hitAfterFrames: hitAt, countedHits: f.poof !== undefined ? '2 (+1 earlier = poof)' : f.hits, knockedBackSpeed: f.vel ? r2(f.vel.length()) : 0 };
  // one plain swing, then a dash attack: three hits, it poofs
  T.run(200); f.hits = 0; f.hp = 3; f.fought = 99; f.respawn = undefined; f.poof = undefined; f.m.visible = true; f.m.scale.setScalar(1.15); f.m.position.set(30, W.surfAt(30, 76), 76);
  T.place(30, 78); g.attack(); T.run(40); const afterSwing = f.hits; T.place(30, 80.5); g.dash(); T.run(2); g.attack(); T.run(30);
  out.swingThenDashAttack = { afterSwing, poofed: f.poof !== undefined || !f.m.visible };
  return out; }"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p)
        r = await pg.evaluate(JS)
        for k, v in r.items(): print(k, json.dumps(v))
        print('page errors:', errs[:3])
        await b.close()
asyncio.run(main())
