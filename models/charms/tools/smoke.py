import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import page as PG
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        for k in ('emberAcorn', 'galeFeather'):
            await pg.evaluate(f"document.querySelector('#tabs [data-m={k}]').click()"); await pg.wait_for_timeout(900)
            await pg.locator('#view').screenshot(path=f'/home/claude/work/models/charms/out/smoke_{k}.png')
            print(k, await pg.evaluate("document.getElementById('tri').textContent"))
        print('errors', errs[:5]); await b.close()
asyncio.run(main())
