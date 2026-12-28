import asyncio, json, os
from playwright.async_api import async_playwright
FAKE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.py')).read().split('FAKE = """')[1].split('"""')[0]
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        for side, name in [(.8, 'lean left'), (-.8, 'lean right')]:
            pg = await b.new_page(viewport={'width': 412, 'height': 915})
            await pg.add_init_script(FAKE)
            await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/index.html', timeout=120000)
            await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000, polling=500)
            r = await pg.evaluate("""async (side) => { window.__noRender = true; const g = COVE_TEST.game, W = g.world, P = W.pip.position, C = COVE_TEST.LEVEL, K = C.CART; W.intro = 1;
              const wait = ms => new Promise(r => setTimeout(r, ms));
              const x = K.x + side * Math.cos(K.yaw), z = K.z - side * Math.sin(K.yaw); P.set(x, 0, z); W.py = K.y; W.camPos.copy(P); W.lastSafe = { x, y: K.y, z }; W.target = null;
              const out = []; let last = null, t0 = __clock(), offAt = null;
              for (let f = 0; f < 60 * 120; f++) { await wait(2);
                if (K.park !== last) { out.push([+(__clock() - t0).toFixed(1), K.park, K.tr, +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1), K.rider]); last = K.park; }
                if (K.park === 'digby' && !offAt) { offAt = __clock(); W.target = new P.constructor(P.x + 6, 0, P.z + 4); }   // step off at Digby's
                if (K.park === 'station') break; if (W.pop) { out.push(['POP', +P.x.toFixed(1), +P.z.toFixed(1)]); break; } }
              out.push(['log', K.log]); out.push(['pip', +P.x.toFixed(1), +P.z.toFixed(1), +W.py.toFixed(1)]); return out; }""", side)
            print(name); [print(' ', l) for l in r]
            await pg.close()
        await b.close()
asyncio.run(main())
