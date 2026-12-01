"""Draws and triangles of a view with and without the creatures and folk.
    levels/tests/run.sh conch-cove-1 viewcost.py postcard      (or: at=x,z for Pip's own camera there; at=x,z,90 zoomed out to 90 m)"""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for what in sys.argv[1:]:
            pg = await b.new_page(viewport={'width': 1280, 'height': 720})
            await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/index.html' + ('#' + what if what in ('postcard', 'top') else ''), timeout=120000)
            await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
            if what.startswith('at='):
                x, z, *zoom = what[3:].split(',')
                await pg.evaluate(f"(() => {{ const W = COVE_TEST.game.world; W.pip.position.set({x}, 0, {z}); W.py = W.surfAt({x}, {z}); W.pip.position.y = W.py; W.camPos.copy(W.pip.position); }})()")
                if zoom: await pg.evaluate(f"COVE_TEST.game.cam.dist = {zoom[0]}")
            await pg.evaluate('COVE_TEST.game.world.intro = 1'); await pg.wait_for_timeout(7000)
            a = await pg.evaluate('({ ...COVE_TEST.stats })')
            await pg.evaluate('(() => { const W = COVE_TEST.game.world; for (const f of W.foes) f.m.visible = false; for (const n of W.npcs) n.m.visible = false; })()')
            await pg.wait_for_timeout(4000)
            print(what, 'with folk', json.dumps(a), '| without', json.dumps(await pg.evaluate('({ ...COVE_TEST.stats })')))
            await pg.close()
        await b.close()
asyncio.run(main())
