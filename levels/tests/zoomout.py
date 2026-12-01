import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        ctx = await b.new_context(viewport={'width': 412, 'height': 915}, has_touch=True, is_mobile=True); pg = await ctx.new_page()
        await pg.goto('http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + sys.argv[1], timeout=120000)
        await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000, polling=500)
        await pg.evaluate("(() => { const W = COVE_TEST.game.world; W.intro = 1; const [x, z] = [" + sys.argv[2] + "]; W.pip.position.set(x, 0, z); W.py = COVE_TEST.LEVEL.surfCell(x, z); W.pip.position.y = W.py; W.camPos.copy(W.pip.position); COVE_TEST.game.zoom(10); COVE_TEST.game.orbit(0, " + sys.argv[3] + "); })()")
        await pg.wait_for_timeout(10000)
        await pg.screenshot(path=__import__('os').environ.get('OUTDIR', '/tmp/pip-level/shots') + '/' + sys.argv[4]); print(await pg.evaluate('COVE_TEST.stats'))
        await b.close()
asyncio.run(main())
