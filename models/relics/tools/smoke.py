import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import page as PG
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        for k, yaw in (('glowcapLantern', .5), ('thistleShield', .5), ('thistleShield', 3.6)):
            await pg.evaluate(f"document.querySelector('#tabs [data-m={k}]').click()"); await pg.wait_for_timeout(900)
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch=.15;}})()"); await pg.wait_for_timeout(300)
            await pg.locator('#view').screenshot(path=f'/home/claude/work/models/relics/out/smoke_{k}_{yaw}.png')
            print(k, await pg.evaluate("document.getElementById('tri').textContent"))
        print('errors', errs[:5]); await b.close()
asyncio.run(main())
