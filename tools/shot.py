import asyncio, sys
from playwright.async_api import async_playwright
modes = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pip']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915}, device_scale_factor=1)
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.goto('http://localhost:8765/test.html')
        await pg.wait_for_timeout(2500)
        for m in modes:
            parts = m.split(':')
            await pg.evaluate(f"document.querySelector('#tabs [data-m={parts[0]}]').click()")
            for extra in parts[1:]:
                if extra == 'walk': await pg.click('#walkBtn')
                if extra == 'wire': await pg.click('#wireBtn')
                if extra == 'full': await pg.click('#resBtn')
                if extra == 'tap':
                    box = await pg.locator('#cv').bounding_box()
                    await pg.mouse.click(box['x'] + box['width'] * .7, box['y'] + box['height'] * .35)
            await pg.wait_for_timeout(2500)
            await pg.locator('#view').screenshot(path=f'/home/claude/work/s_{m.replace(":","_")}.png')
            txt = await pg.evaluate("document.getElementById('tri').textContent + ' | ' + document.getElementById('budgetLab').textContent")
            print(m, txt)
            for extra in parts[1:]:
                if extra == 'walk': await pg.click('#walkBtn')
                if extra == 'wire': await pg.click('#wireBtn')
        await pg.screenshot(path='/home/claude/work/s_page.png', full_page=True)
        print('\n'.join(logs[:20]))
        await b.close()
asyncio.run(main())
