# quick look: python3 tools/shot.py tab yaw pitch dist ty out.png
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
async def main():
    tab, yaw, pitch, dist, ty, out = sys.argv[1:7]
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 700, 1)
        await pg.evaluate(f"__dbg.setMode('{tab}')"); await pg.wait_for_timeout(600)
        await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);}})()")
        await pg.wait_for_timeout(500); await pg.locator('#view').screenshot(path=out)
        print('errors', errs, await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
