import asyncio, sys, json
from playwright.async_api import async_playwright
# args: mode yaw pitch dist ty out [walk]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':412,'height':915})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn'); await pg.evaluate('window.__tz=0.25')
        for spec in sys.argv[1:]:
            m,yaw,pitch,dist,ty,out=spec.split(',')
            await pg.evaluate(f"document.querySelector('#tabs [data-m={m}]').click()")
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.y={ty};o.target.z=(window.__tz||0);}})()")
            await pg.wait_for_timeout(1200)
            await pg.locator('#view').screenshot(path=out)
        print(errs)
        await b.close()
asyncio.run(main())
