"""Loads the page and prints any errors (for when it doesn't start).  levels/tests/run.sh conch-cove-1 errors.py"""
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(); out = []
        await pg.add_init_script("window.addEventListener('unhandledrejection', e => console.error('REJECTION ' + (e.reason && (e.reason.stack || e.reason))));")
        pg.on('pageerror', lambda e: out.append('PAGEERROR ' + str(e) + '\n' + (e.stack or '')[:600]))
        pg.on('console', lambda m: out.append('console.' + m.type + ' ' + m.text[:300]) if m.type in ('error', 'warning', 'log', 'info', 'debug') else None)
        await pg.goto('http://localhost:' + os.environ.get('PORT', '8765') + '/' + os.environ.get('PAGE', 'index.html'), timeout=120000)
        await pg.wait_for_timeout(int(os.environ.get("WAIT", "20000")))
        print('\n'.join(out[:40]) or 'no errors'); print('started:', await pg.evaluate('!!(window.COVE_TEST && COVE_TEST.game.world)'), await pg.evaluate('[typeof window.COVE_TEST, document.title, document.body.innerText.slice(0, 200)]'))
        await b.close()
asyncio.run(main())
