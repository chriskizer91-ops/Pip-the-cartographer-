import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import page as PG
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        for k, yaw, act in (('treasureChest', .5, None), ('treasureChest', .5, 'open'), ('pedestal', .5, None), ('sparkleRing', .5, None), ('crackedBoulder', .5, None), ('crackedBoulder', .5, 'break')):
            await pg.evaluate(f"document.querySelector('#tabs [data-m={k}]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch=.3;}})()")
            if act: await pg.evaluate(f"__dbg.cur().userData.play('{act}')"); await pg.wait_for_timeout(700 if act == 'open' else 500)
            await pg.wait_for_timeout(300)
            await pg.locator('#view').screenshot(path=f'/home/claude/work/models/finds/out/smoke_{k}_{act}.png')
            print(k, act, await pg.evaluate("document.getElementById('tri').textContent"))
        print('errors', errs[:5]); await b.close()
asyncio.run(main())
