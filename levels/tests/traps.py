import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 400, 'height': 300})
        await pg.goto('http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + __import__('os').environ.get('PAGE', 'index.html'), timeout=120000)
        await pg.wait_for_function('window.COVE_TEST && COVE_TEST.COVE', timeout=120000, polling=500)
        r = await pg.evaluate("(() => { const C = COVE_TEST.COVE, P = C.trapPatches(); let n = 0, s = 0; for (let i = 0; i < C.W * C.D; i++) { n += C.TRAP[i]; s += C.BACK[i]; } return { trapSquares: n, okSquares: s, patches: P.slice(0, 25) }; })()")
        print('squares that get back to the path:', r['okSquares'], '| trap squares:', r['trapSquares'])
        for t in r['patches']: print(t)
        await b.close()
asyncio.run(main())
