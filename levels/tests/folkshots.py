"""Screenshots of the cove's folk, staged with the game's own objects (works on any level that has them).
    levels/tests/run.sh conch-cove folkshots.py odo:phone crab:phone ferry:laptop bramble:laptop bugs:phone
Each scene puts Pip and the camera in place, lets the game run a few seconds, then saves $OUTDIR/<level>-folk-<scene>-<size>.png"""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
SIZES = {'phone': (412, 915, True), 'laptop': (1280, 720, False)}
SETUP = """(() => { const g = COVE_TEST.game, W = g.world, V = W.pip.position.constructor; W.intro = 1;
  const put = (x, z, face) => { W.pip.position.set(x, 0, z); W.py = W.surfAt(x, z); W.pip.position.y = W.py; W.camPos.copy(W.pip.position); W.pip.rotation.y = face; W.vel.set(0, 0, 0); W.air = false; W.lastSafe = { x, y: W.py, z }; };
  const look = (fx, fz, tx, tz, turn, dist, pitch) => { g.cam.yaw = Math.atan2(fx - tx, fz - tz) + turn; g.cam.dist = dist; g.cam.pitch = pitch; };
  const near = (x, z, y, d, a0 = 0) => { for (let k = 0; k < 16; k++) { const a = a0 + k * Math.PI / 8, px = x + Math.sin(a) * d, pz = z + Math.cos(a) * d;
    if (!W.wetAt(px, pz) && Math.abs(W.surfAt(px, pz) - y) < .6) return [px, pz]; } return [x, z + d]; };
  // a camera angle round the pair with nothing tall between it and Pip (tries a few, nearest the wanted angle first)
  const clear = (px, pz, tx, tz, dist, pitch) => { const base = Math.atan2(px - tx, pz - tz);
    for (const turn of [.6, -.6, .9, -.9, .35, -.35, 1.3, -1.3]) { const yaw = base + turn; let ok = true;
      for (let f = .15; f <= 1; f += .1) { const R = dist * f, x = px + Math.sin(yaw) * Math.cos(pitch) * R, z = pz + Math.cos(yaw) * Math.cos(pitch) * R, y = W.py + 1 + Math.sin(pitch) * R;
        if (W.surfAt(x, z) > y - 1) { ok = false; break; } }
      if (ok) { g.cam.yaw = yaw; g.cam.dist = dist; g.cam.pitch = pitch; return; } }
    look(px, pz, tx, tz, .6, dist, pitch); };
  const S = SCENE;
  if (S === 'odo' || S === 'bramble') { const n = W.npcs.find(n => n.m.userData.tris > 2400 && n.m.userData.tris < 2500) && S === 'odo' ? W.npcs[0] : W.npcs[1], m = n.m;
    const q = near(m.position.x, m.position.z, m.position.y, 2.5, n.face); put(q[0], q[1], Math.atan2(m.position.x - q[0], m.position.z - q[1]));
    clear(q[0], q[1], m.position.x, m.position.z, 9, .36); }
  if (S === 'crab') { const f = W.foes.find(f => f.k === 'snapclaw'), m = f.m; const q = near(m.position.x, m.position.z, m.position.y, 3.0, 1.2);
    put(q[0], q[1], Math.atan2(m.position.x - q[0], m.position.z - q[1])); f.cd = 99; clear(q[0], q[1], m.position.x, m.position.z, 9, .4); }
  if (S === 'bugs') { const f = W.foes.find(f => f.k === 'thornbug2'), m = f.m; const q = near(m.position.x, m.position.z, m.position.y, 5, 0);
    put(q[0], q[1], Math.atan2(m.position.x - q[0], m.position.z - q[1])); look(q[0], q[1], m.position.x, m.position.z, .6, 11, .45); }
  if (S === 'ferry') { const n = W.npcs.find(n => n.ferry), F = n.ferry, p = F.pathAB, t = .62;
    F.state = 'go'; F.path = p; F.len = 0; for (let i = 1; i < p.length; i++) F.len += p[i].distanceTo(p[i - 1]);
    let d = F.len * t, i = 0; while (d > p[i + 1].distanceTo(p[i])) { d -= p[i + 1].distanceTo(p[i]); i++; } F.seg = i; F.d = d; F.done = F.len * t;
    const dir = p[i + 1].clone().sub(p[i]).normalize(); n.m.position.set(p[i].x + dir.x * d, 0, p[i].z + dir.z * d); n.m.rotation.y = Math.atan2(dir.x, dir.z);
    F.mv.x = n.m.position.x; F.mv.z = n.m.position.z; F.mv.px = F.mv.x; F.mv.pz = F.mv.z; 
    put(F.mv.x, F.mv.z, n.m.rotation.y); g.cam.yaw = n.m.rotation.y + 2.1; g.cam.dist = 13; g.cam.pitch = .42; }
})()"""
async def main():
    lvl = os.environ.get('LEVELNAME', 'level')
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for job in sys.argv[1:]:
            scene, size = job.split(':'); w, h, touch = SIZES[size]
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, has_touch=touch, is_mobile=touch)
            pg = await ctx.new_page(); logs = []
            pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
            await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/' + os.environ.get('PAGE', 'index.html'), timeout=120000)
            await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
            await pg.wait_for_timeout(3000)
            await pg.evaluate(SETUP.replace('SCENE', json.dumps(scene)))
            await pg.wait_for_timeout(8000)
            out = os.environ.get('OUTDIR', '/tmp/pip-level/shots') + f'/{lvl}-folk-{scene}-{size}.png'
            await pg.screenshot(path=out)
            st = await pg.evaluate('COVE_TEST.stats')
            print(scene, size, json.dumps(st), ' '.join(logs)[:400])
            await ctx.close()
        await b.close()
asyncio.run(main())
