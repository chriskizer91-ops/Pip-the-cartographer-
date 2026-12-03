"""Sound: every file decodes, the bed and music start, and each game moment plays its sound (shared/sound.js).
   levels/tests/run.sh conch-cove-1 sound.py
Runs the level at a hand-stepped 60 frames a second with sound allowed to start without a tap (the test presses
nothing real), then walks, jumps, swings, grabs a coin, opens a chest, fights and squashes a Thornbug, and stands
by the waterfall turning the camera, reading the player's own log (SOUND.api) after each."""
import asyncio, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tlib
from tlib import *
tlib.ARGS = tlib.ARGS + ['--autoplay-policy=no-user-gesture-required']
JS_START = r"""async () => { const S = COVE_TEST.SOUND; if (!S || !S.on) return { error: 'no sound on this page' };
  dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); const A = S.api;
  for (let i = 0; i < 240; i++) { const s = A.state(); if (s.decoded + 0 >= s.files && !s.pending) break; await new Promise(r => setTimeout(r, 250)); }
  T.run(30); await new Promise(r => setTimeout(r, 600)); T.run(30);
  return A.state(); }"""
JS_MOVES = r"""() => { const g = T.g, W = T.W, A = COVE_TEST.SOUND.api, out = {};
  const since = n => A.log.slice(n).map(e => e.ev), mark = () => A.log.length, cnt = (l, e) => l.filter(x => x === e).length;
  // what the ground is made of, over the whole level (one sample per square)
  const surf = {}; for (let z = 0; z < W.size[1]; z += 2) for (let x = 0; x < W.size[0]; x += 2) { const s = W.groundAt(x + .5, z + .5); surf[s] = (surf[s] || 0) + 2 * 2; }
  out.groundSquares = surf;
  // footsteps: a two-second walk and run in several places, which surface each step played
  const walkAt = (name, x, z, face, push) => { T.place(x, z, face); T.run(5); const n = mark(); g.setStick(0, push); T.run(120); g.setStick(0, 0); T.run(10);
    const st = A.log.slice(n).filter(e => e.ev === 'step'); out['steps_' + name] = { steps: st.length, on: [...new Set(st.map(e => e.s))], start: W.groundAt(x, z) }; };
  if (W.id === 'conch-cove-1') { walkAt('beach', 60.5, 236, 0, .5); walkAt('highlands', 48, 100, Math.PI, 1); walkAt('stoneBridge', 103, 152, Math.PI / 2, .5); walkAt('plankBridge', 96, 64, Math.PI / 2, .5); }
  else walkAt('fromStart', W.start.x, W.start.z, W.pip.rotation.y, .5);   // another level: a walk from where Pip starts
  // jump and land (a real fall), and the swing
  T.place(W.start.x, W.start.z); T.run(5); let n = mark(); g.jump(); T.run(90, i => i > 2 && !W.air); out.jump = since(n).filter(e => ['jump', 'land'].includes(e));
  n = mark(); g.attack(); T.run(40); out.swing = since(n).filter(e => e === 'swing');
  n = mark(); g.roll(); T.run(50); out.roll = since(n).filter(e => e === 'roll');
  // a coin
  const coin = W.items.find(it => it.k === 'coin' && !it.got && it.m.visible); if (coin) { T.place(coin.m.position.x, coin.m.position.z + 2.5); T.run(3); n = mark(); W.pip.position.set(coin.m.position.x, 0, coin.m.position.z); W.py = W.surfAt(coin.m.position.x, coin.m.position.z); T.run(4); out.coin = since(n).filter(e => e === 'coin'); }
  // a chest: face it and swing
  const ch = W.chests.find(c => c.m.visible && !c.opened); if (ch) { const cx = ch.m.position.x, cz = ch.m.position.z; T.place(cx, cz + 1.5, Math.PI); T.run(3); n = mark(); g.attack(); T.run(60); out.chest = since(n).filter(e => ['swing', 'chest_open', 'find_small', 'find_big', 'coin'].includes(e)); }
  // a Thornbug: it spots Pip, three swings beat it
  const bugs = W.foes.filter(f => /thornbug/.test(f.k) && f.m.visible);
  if (bugs[0]) { const f = bugs[0], p = f.m.position; T.place(p.x, p.z + 9, Math.PI); T.run(5); n = mark(); W.pip.position.set(p.x, 0, p.z + 4); W.py = W.surfAt(p.x, p.z + 4); T.run(30);
    for (let k = 0; k < 3; k++) { W.pip.position.set(f.m.position.x, 0, f.m.position.z + 1.6); W.py = W.surfAt(f.m.position.x, f.m.position.z + 1.6); W.pip.rotation.y = Math.PI; T.run(2); g.attack(); T.run(45); }
    out.fight = since(n).filter(e => ['foe_alert', 'swing', 'sword_hit', 'foe_poof', 'clink'].includes(e)); }
  // squash: come down onto another Thornbug's back
  if (bugs[1]) { const f = bugs[1], p = f.m.position.clone(); T.place(p.x + 3, p.z); T.run(3); n = mark();
    W.pip.position.set(p.x, 0, p.z); W.air = true; W.py = p.y + 2.2; W.vy = -3; W.takeY = W.py; T.run(40);
    out.squash = since(n).filter(e => ['squash', 'foe_poof', 'land', 'clink'].includes(e)); }
  return out; }"""
JS_SPOT = r"""() => { const g = T.g, W = T.W, A = COVE_TEST.SOUND.api, out = {};
  // stand 14 m in front of the waterfall, then turn the camera round: the falls stay loud and swing from side to side
  if (!W.sounds.length) return { note: 'this level has no placed sounds yet' };
  const s = W.sounds[0], spot = () => { const st = A.state().spots[0]; return { playing: st[1], gain: st[2], metres: st[3], pan: st[4] }; };
  T.place(s.x + 6, s.z + 13, Math.PI);
  for (const [name, yaw] of [['cameraSouth', 0], ['cameraEast', Math.PI / 2], ['cameraNorth', Math.PI], ['cameraWest', -Math.PI / 2]]) { g.cam.yaw = yaw; T.run(45); out[name] = spot(); }
  // and far away it is silent
  let far = null; for (let z = 2; z < W.size[1] && !far; z += 6) for (let x = 2; x < W.size[0]; x += 6) if (Math.hypot(x - s.x, z - s.z) > (s.max || 20) + 10 && !W.wetAt(x, z)) { far = [x, z]; break; }
  if (far) { T.place(far[0], far[1], 0); T.run(90); out.farAway = spot(); }
  out.state = A.state(); return out; }"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p)
        st = await pg.evaluate(JS_START)
        print('start', json.dumps(st))
        mv = await pg.evaluate(JS_MOVES)
        for k, v in mv.items(): print(k, json.dumps(v))
        sp = await pg.evaluate(JS_SPOT)
        for k, v in sp.items(): print(k, json.dumps(v))
        # the music button: a tap goes one step up
        lv0 = await pg.evaluate('COVE_TEST.SOUND.level()'); await pg.evaluate("document.getElementById('musBtn').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
        print('musicButton', json.dumps({'before': lv0, 'after': await pg.evaluate('COVE_TEST.SOUND.level()'), 'label': await pg.evaluate("document.getElementById('musBtn').textContent")}))
        await pg.evaluate("COVE_TEST.SOUND.setLevel(2)")
        print('counts', json.dumps(await pg.evaluate('COVE_TEST.SOUND.api.counts')))
        print('soundErrors', json.dumps(await pg.evaluate('COVE_TEST.SOUND.api.errors')))
        print('pageErrors', json.dumps([e for e in errs if '404' not in e][:8]))
        await b.close()
asyncio.run(main())
