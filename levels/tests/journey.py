"""The journey (shared/journey.js): flags and counts, conditions, flags from the address that are never saved,
saving on the phone that lasts through a reload, and the automatic flags (met.<id> when a character first talks,
item.<key> when a key item is given).  levels/tests/run.sh conch-cove-1 journey.py"""
import asyncio, json, os
from playwright.async_api import async_playwright
BASE = 'http://localhost:' + os.environ.get('PORT', '8765') + '/index.html'
async def page(b, q=''):
    pg = await b.new_page(viewport={'width': 1280, 'height': 720}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(BASE + q, timeout=120000); await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
    return pg, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        out = {}
        pg, errs = await page(b, '?flags=item.conch_horn,pins.rise=3')
        out['fromAddress'] = await pg.evaluate("""(() => { const J = COVE_TEST.J; return ({ horn: J.has('item.conch_horn'), pins: J.get('pins.rise'), saving: J.saving(),
          tests: [J.test('item.conch_horn'), J.test('!item.conch_horn'), J.test('pins.rise>=3'), J.test('pins.rise>3'), J.test(['item.conch_horn', '!rise.bridgeDown']), J.test('cove.millRunning')],
          when: J.linesFor({ lines: ['first'], when: [{ if: 'rise.bridgeDown', lines: ['bridge'] }, { if: 'item.conch_horn', lines: ['horn'] }] }).lines[0],
          stored: localStorage.getItem('pip.journey.v1') }); })()""")
        await pg.close()
        pg, errs2 = await page(b)
        await pg.evaluate("localStorage.removeItem('pip.journey.v1')")
        await pg.reload(); await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
        out['fresh'] = await pg.evaluate("COVE_TEST.J.all()")
        # walk up to Odo: his first line sets met.odo; a key item given sets item.<key>
        out['talk'] = await pg.evaluate("""new Promise(res => { const J = COVE_TEST.J, W = COVE_TEST.game.world, n = W.npcs.find(n => n.id === 'odo'), m = n.m;
          W.intro = 1; const x = m.position.x + Math.sin(n.face) * 2, z = m.position.z + Math.cos(n.face) * 2; W.pip.position.set(x, 0, z); W.py = W.surfAt(x, z); W.pip.position.y = W.py; W.camPos.copy(W.pip.position);
          setTimeout(() => { const t = document.getElementById('toast'); res({ met: J.has('met.odo'), toastName: t.querySelector('b')?.textContent, toastLine: t.lastChild?.textContent }); }, 5000); })""")
        await pg.evaluate("(J => { J.set('cove.millRunning'); J.add('pins.cove'); J.add('pins.cove'); })(COVE_TEST.J)")
        await pg.reload(); await pg.wait_for_function('window.COVE_TEST && COVE_TEST.game.world', timeout=120000)
        out['afterReload'] = await pg.evaluate("COVE_TEST.J.all()")
        await pg.evaluate("localStorage.removeItem('pip.journey.v1')")
        print(json.dumps(out, indent=1)); print('errors:', (errs + errs2)[:5])
        await b.close()
asyncio.run(main())
