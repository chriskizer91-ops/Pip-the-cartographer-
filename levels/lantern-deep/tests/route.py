"""Plays a Lantern Deep route with the game's own moves: walk to points; 'cart' (stand still, ride to where it stops);
['run'|'hop', [x, z]] (run at the point, jump at the edge, double jump at the top, keep running: the glide, with the feather).
ROUTE env picks the route. The clock is faked (1/60 s a frame), drawing off."""
import asyncio, json, os
from playwright.async_api import async_playwright
FAKE = """(() => { let t = 0, on = false; const q = []; window.requestAnimationFrame = cb => { q.push(cb); if (!on) { on = true; setTimeout(run, 0); } return q.length; };
  function run() { on = false; t += 1000 / 60; const cbs = q.splice(0); for (const cb of cbs) cb(t); }
  window.__clock = () => t / 1000; })();"""
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        pg = await b.new_page(viewport={'width': 412, 'height': 915})
        pg.on('console', lambda m: print(m.text, flush=True) if m.text.startswith('WP') or m.type=='error' else None)
        pg.on('pageerror', lambda e: print('PAGEERROR', e, flush=True))
        await pg.add_init_script(FAKE); await pg.add_init_script("window.__R = " + json.dumps(os.environ.get('ROUTE', 'ROUTE')) + "; window.__S = " + json.dumps(os.environ.get('START', '')) + "; window.__F = " + os.environ.get('FROM', '0'))
        await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/index.html' + os.environ.get('Q', ''), timeout=120000)
        await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000, polling=500)
        res = await pg.evaluate("""async () => {
          window.__noRender = true; const g = COVE_TEST.game, W = g.world, C = COVE_TEST.LEVEL, R = C[window.__R]; W.intro = 1;
          const wait = ms => new Promise(r => setTimeout(r, ms)), log = [], P = W.pip.position, V = P.constructor;
          const put = (x, z) => { P.set(x, 0, z); W.py = W.surfAt(x, z); W.air = false; W.vy = 0; W.vel.set(0, 0, 0); W.camPos.copy(P); W.lastSafe = { x, y: W.py, z }; };
          if (window.__S) { const [x, z] = JSON.parse(window.__S); put(x, z); }
          else put(R[0][0], R[0][1]);
          await wait(30);
          const stickTo = (x, z, run) => { const dx = x - P.x, dz = z - P.z, l = Math.hypot(dx, dz) || 1, wx = dx / l, wz = dz / l, c = Math.cos(g.cam.yaw), s = Math.sin(g.cam.yaw), k = run ? 1 : .5;
            g.setStick((c * wx - s * wz) * k, (-s * wx - c * wz) * k); };
          const t0 = __clock(); let pops = 0; const pop0 = W.pop;
          for (let j = window.__F || 1; j < R.length; j++) {
            const w = R[j], a = __clock();
            if (w === 'cart') { const x0 = P.x, z0 = P.z; let n = 0; W.target = null; g.setStick(0, 0);
              while (!C.CART.park || Math.hypot(P.x - x0, P.z - z0) < 20) { await wait(2); if (++n > 8000) { log.push(['CARTFAIL', C.CART.park, +P.x.toFixed(1), +P.z.toFixed(1)]); return { log, stuck: true }; } }
              log.push(['cart', C.CART.park, +(__clock() - a).toFixed(1), +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1), C.CART.log.slice(-3)]); continue; }
            if (Array.isArray(w) && typeof w[0] === 'string') {
              const [kind, [x, z]] = w, y0 = W.py; let jumped = 0, n = 0, dbl = false; W.target = null;
              { const d0 = Math.hypot(x - P.x, z - P.z), bx = P.x - (x - P.x) / d0 * 2.4, bz = P.z - (z - P.z) / d0 * 2.4;   // a run-up: back off a little first, if the ground there is level
                if (Math.abs(W.surfAt(bx, bz) - W.py) < .2 && !W.isWater(Math.floor(bx), Math.floor(bz))) { for (let k = 0; k < 200 && Math.hypot(P.x - bx, P.z - bz) > .4; k++) { W.target = new V(bx, 0, bz); await wait(2); } W.target = null; } }
              while (true) { stickTo(x, z, true); await wait(2); n++;
                const d = Math.hypot(P.x - x, P.z - z), dx = (x - P.x) / (d || 1), dz = (z - P.z) / (d || 1);
                if (!jumped && !W.air) { const la = 1.0 + Math.hypot(W.vel.x, W.vel.z) * .08, ax = P.x + dx * la, az = P.z + dz * la; if (W.isWater(Math.floor(ax), Math.floor(az)) || W.surfAt(ax, az) < W.py - 1 || W.surfAt(ax, az) > W.py + .5 || d < 2) { g.jump(); jumped = 1; } }
                else if (jumped === 1 && W.air && W.vy < 1) { g.jump(); jumped = 2; }
                else if (jumped === 2 && !W.air) break;
                if (W.pop) { log.push(['POP', w, +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1)]); g.setStick(0, 0); return { log, stuck: true }; }
                if (n > 3000) { log.push(['HOPFAIL', w, +P.x.toFixed(1), +P.z.toFixed(1)]); return { log, stuck: true }; } }
              g.setStick(0, 0); for (let k = 0; k < 20; k++) await wait(2);
              log.push([kind, [x, z], +(__clock() - a).toFixed(1), 'landed', +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1)]); console.log('WP ' + JSON.stringify(log[log.length - 1])); continue; }
            const goal = new V(w[0], 0, w[1]); let best = 1e9, stuck = 0;
            while (true) { W.target = goal.clone(); await wait(2); const d = Math.hypot(P.x - w[0], P.z - w[1]);
              if (W.pop) { log.push(['POP', w, +P.x.toFixed(1), +P.z.toFixed(1)]); return { log, stuck: true }; }
              if (d < .5) break; if (d < best - .05) { best = d; stuck = 0; } else if (++stuck > 400) { log.push(['STUCK', w, +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1)]); return { log, stuck: true }; } }
            log.push([w, +(__clock() - a).toFixed(1), +W.py.toFixed(1)]); console.log('WP ' + JSON.stringify(log[log.length - 1]));
          }
          return { log, total: +(__clock() - t0).toFixed(1) };
        }""")
        for l in res['log']: print(l)
        print('TOTAL', res.get('total'), 'STUCK' if res.get('stuck') else '')
        await b.close()
asyncio.run(main())
