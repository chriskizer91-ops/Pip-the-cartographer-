"""Pictures of a level's placed things, with Pip standing by and the camera on a clear line.
    levels/tests/run.sh conch-cove-1 fillshots.py mill:laptop odo:phone ...      (PAGE='index.html?flags=...' for a journey state)
A scene is a name in SCENES below ([pip x, z, look-at x, z, camera distance, pitch]) or a character's id (odo, bramble,
shellback). Saves $OUTDIR/<LEVELNAME>-<scene>-<size>.png and prints the numbers."""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
SIZES = {'phone': (412, 915, True), 'laptop': (1280, 720, False)}
SCENES = {
  'mill': [124, 147, 140, 134, 22, .32], 'bridge': [98, 158, 112, 152, 18, .3], 'sluice': [62.5, 103.5, 58, 99.5, 7.5, .5],
  'posts': [127.5, 154, 131.2, 150.5, 8, .3], 'clam': [205.5, 271, 210, 274, 8, .38], 'lift': [186, 153, 192.5, 149, 18, .12],
  'boulder': [60.5, 129, 60.5, 122, 9, .35], 'chest': [208.5, 148.5, 212, 145.5, 8, .4], 'pin': [30.5, 68.5, 34, 66, 8, .38],
  'yard': [147, 127.5, 151, 131, 9, .38], 'stacks': [75, 249, 80, 243, 10, .38], 'coins': [17, 268, 24.5, 252, 12, .5],
  'zoom': [118, 158, 118, 150, 90, .95], 'loft': [139.5, 127, 139.4, 133.6, 10, .45], 'wheel': [134.5, 149.5, 140, 140.5, 13, .28], 'ferry': [166.5, 231, 166.5, 236, 10, .4], 'jetty': [90, 250, 98, 246, 11, .35], 'strand': [203.5, 266, 210, 276, 14, .4] }
SETUP = """(([x, z, tx, tz, dist, pitch, who]) => { const g = COVE_TEST.game, W = g.world; W.intro = 1;
  if (who) { const n = W.npcs.find(n => n.id === who); if (!n) return 'not here'; const m = n.m, a = n.face ?? 0;
    for (let k = 0; k < 16; k++) { const b = a + k * Math.PI / 8, px = m.position.x + Math.sin(b) * 2.6, pz = m.position.z + Math.cos(b) * 2.6; if (!W.wetAt(px, pz) && Math.abs(W.surfAt(px, pz) - m.position.y) < .6) { x = px; z = pz; break; } }
    tx = m.position.x; tz = m.position.z; dist = 9; pitch = .36; }
  W.pip.position.set(x, 0, z); W.py = W.surfAt(x, z); W.pip.position.y = W.py; W.camPos.copy(W.pip.position); W.pip.rotation.y = Math.atan2(tx - x, tz - z); W.vel.set(0, 0, 0); W.air = false; W.lastSafe = { x, y: W.py, z };
  const base = Math.atan2(x - tx, z - tz);
  for (const turn of [.5, -.5, .8, -.8, .3, -.3, 1.2, -1.2, 0]) { const yaw = base + turn; let ok = true;
    for (let f = .15; f <= 1; f += .1) { const R = dist * f, cx = x + Math.sin(yaw) * Math.cos(pitch) * R, cz = z + Math.cos(yaw) * Math.cos(pitch) * R, cy = W.py + 1 + Math.sin(pitch) * R;
      if (W.surfAt(cx, cz) > cy - 1) { ok = false; break; } }
    if (ok || turn === 0) { g.cam.yaw = yaw; g.cam.dist = dist; g.cam.pitch = pitch; break; } }
  return 'ok'; })"""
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
            await pg.wait_for_timeout(2500)
            args = SCENES[scene] + [None] if scene in SCENES else [0, 0, 0, 0, 9, .36, scene]
            r = await pg.evaluate(SETUP + '(' + json.dumps(args) + ')')
            await pg.wait_for_timeout(int(os.environ.get('WAIT', '7000')))
            out = os.environ.get('OUTDIR', '/tmp/pip-level/shots') + f'/{lvl}-{scene}-{size}.png'
            await pg.screenshot(path=out)
            print(scene, size, r, json.dumps(await pg.evaluate('COVE_TEST.stats')), ' '.join(logs)[:300])
            await ctx.close()
        await b.close()
if __name__ == "__main__": asyncio.run(main())
