# screenshots of the gear test page. args: query out[,js] ...  (query e.g. "m=gear&g=1"; js runs before the shot)
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import page
from playwright.async_api import async_playwright
async def main():
    q = sys.argv[1]
    async with async_playwright() as p:
        page.URL = 'http://gear.local/models/gear/test.html?' + q
        b, pg, errs = await page.open_page(p, 412, 915, 1)
        await pg.click('#resBtn')
        for spec in sys.argv[2:]:
            out, *js = spec.split('|')
            if js: await pg.evaluate(js[0])
            await pg.wait_for_timeout(500)
            await pg.locator('#view').screenshot(path=out)
        print('errors', errs, await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
