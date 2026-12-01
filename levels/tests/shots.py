"""Screenshots of the Conch Cove page. Usage: python3 shots.py name:size:what ...
size: phone (412x915 touch) or laptop (1280x720) or concept (1672x941)
what: postcard | top | at=x,z (Pip placed there, today's camera) | lift=x,z,y"""
import asyncio, sys, json
from playwright.async_api import async_playwright
SIZES = {'phone': (412, 915, True), 'laptop': (1280, 720, False), 'concept': (1672, 941, False)}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for job in sys.argv[1:]:
            name, size, what = job.split(':')
            w, h, touch = SIZES[size]
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, has_touch=touch, is_mobile=touch)
            pg = await ctx.new_page(); logs = []
            pg.on('console', lambda m: logs.append(m.type + ': ' + m.text)); pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
            hash = '#' + what if what in ('postcard', 'top') else ''
            await pg.goto('http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + __import__('os').environ.get('PAGE', 'index.html') + hash, timeout=120000)
            await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
            if what.startswith('at=') or what.startswith('lift='):
                v = [float(t) for t in what.split('=')[1].split(',')]
                await pg.evaluate(f"""(() => {{ const W = COVE_TEST.game.world; W.intro = 1; W.pip.position.set({v[0]}, 0, {v[1]});
                  if ({len(v)} > 2) {{ COVE_TEST.COVE.lift.y = {v[2] if len(v) > 2 else 0}; COVE_TEST.COVE.lift.state = 'top'; }}
                  W.py = COVE_TEST.COVE.surfCell({v[0]}, {v[1]}); W.pip.position.y = W.py; W.camPos.copy(W.pip.position); W.pip.rotation.y = Math.PI; }})()""")
            else:
                await pg.evaluate("COVE_TEST.game.world.intro = 1")
            await pg.wait_for_timeout(9000)
            await pg.screenshot(path=__import__('os').environ.get('OUTDIR', '/tmp/pip-level/shots') + f'/{name}.png')
            st = await pg.evaluate('COVE_TEST.stats')
            print(name, size, what, json.dumps(st), '|', ' '.join(l for l in logs if 'GPU stall' not in l)[:600])
            await ctx.close()
        await b.close()
asyncio.run(main())
