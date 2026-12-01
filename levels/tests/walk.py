"""Walks Pip along COVE.ROUTE with the game's own walking code and measures the game-clock time.
The page clock is faked (exactly 1/60 s per frame) and drawing is switched off while walking, so the
time is what a player holding the stick would take, however slow this test machine is."""
import asyncio, json
from playwright.async_api import async_playwright
FAKE = """(() => { let t = 0, on = false; const q = []; window.requestAnimationFrame = cb => { q.push(cb); if (!on) { on = true; setTimeout(run, 0); } return q.length; };
  function run() { on = false; t += 1000 / 60; const cbs = q.splice(0); for (const cb of cbs) cb(t); }
  window.__clock = () => t / 1000; })();"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915})
        pg.on('console', lambda m: print(m.text, flush=True))
        await pg.add_init_script(FAKE)
        await pg.goto('http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + __import__('os').environ.get('PAGE', 'index.html'), timeout=120000)
        print('loaded', flush=True); await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000, polling=500); print('ready', flush=True)
        res = await pg.evaluate("""async () => {
          window.__noRender = true; const g = COVE_TEST.game, W = g.world, R = COVE_TEST.COVE.ROUTE; W.intro = 1;
          const V = W.pip.position.constructor, wait = ms => new Promise(r => setTimeout(r, ms)), log = [];
          const t0 = __clock(); let liftT = 0;
          for (let j = 1; j < R.length; j++) {
            const w = R[j];
            if (w === 'lift') { const a = __clock(); let n=0; while (COVE_TEST.COVE.lift.state !== 'top') { if(++n>3000){log.push(['LIFTFAIL',COVE_TEST.COVE.lift,W.pip.position.x,W.pip.position.z,W.py]);return {log,stuck:true};} W.target = null; await wait(2); } liftT = __clock() - a; log.push(['lift', +liftT.toFixed(1), +W.py.toFixed(1)]); continue; }
            const goal = new V(w[0], 0, w[1]); let best = 1e9, stuck = 0, a = __clock();
            while (true) { W.target = goal.clone(); await wait(2); const d = Math.hypot(W.pip.position.x - w[0], W.pip.position.z - w[1]);
              if (d < .5) break; if (d < best - .05) { best = d; stuck = 0; } else if (++stuck > 400) { log.push(['STUCK', w, +W.pip.position.x.toFixed(1), +W.pip.position.z.toFixed(1), +W.py.toFixed(1)]); return { log, stuck: true }; } }
            log.push([w, +(__clock() - a).toFixed(1), +W.py.toFixed(1)]); console.log('WP '+JSON.stringify(log[log.length-1]));
          }
          return { log, total: +(__clock() - t0).toFixed(1), lift: +liftT.toFixed(1) };
        }""")
        for l in res['log']: print(l)
        print('TOTAL', res.get('total'), 's  (lift ride', res.get('lift'), 's)')
        await b.close()
asyncio.run(main())
