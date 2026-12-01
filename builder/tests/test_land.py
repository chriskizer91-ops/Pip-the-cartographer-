import asyncio, json
from playwright.async_api import async_playwright
OUT = 'shots/l'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        ctx = await b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.goto('http://localhost:8765/builder.html'); await pg.wait_for_timeout(1500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(2500)
        R = lambda js: pg.evaluate(js)
        S = lambda x, z: R(f"(() => {{ const q = document.getElementById('map').getBoundingClientRect(), s = __builder.toS({x},{z}); return [s[0]+q.left, s[1]+q.top]; }})()")
        async def tap(x, z): a = await S(x, z); await pg.mouse.click(*a); await pg.wait_for_timeout(120)
        async def drag(pts, steps=8):
            a = await S(*pts[0]); await pg.mouse.move(*a); await pg.mouse.down()
            for q in pts[1:]: c = await S(*q); await pg.mouse.move(*c, steps=steps)
            await pg.mouse.up(); await pg.wait_for_timeout(80)
        # --- Land: a plateau two steps high, and a tall mesa four steps high
        await pg.click('[data-tool=walls]'); await pg.click('[data-land=hills]'); await pg.click('[data-hill=up]')
        for _ in range(2): await pg.click('#hillBrush')          # 3 -> 5 -> whole box
        for _ in range(2): await drag([(6.5, 6.5), (20.5, 18.5)], 6)
        for _ in range(4): await drag([(30.5, 6.5), (41.5, 15.5)], 6)
        print('levels: plateau', await R("__builder.ROOM.levelAt(__builder.room, 10, 10)"), '| mesa', await R("__builder.ROOM.levelAt(__builder.room, 35, 10)"))
        # --- Ground: a pond and a plank bridge, a dirt road
        await pg.click('[data-tool=paint]'); await pg.click('[data-paint=w]')
        for _ in range(3): await pg.click('#brushBtn')            # fill box
        await drag([(8.5, 26.5), (40.5, 33.5)], 6)
        await pg.click('[data-paint=p]'); await drag([(23.5, 26.5), (25.5, 33.5)], 6)
        await pg.click('[data-paint=d]'); await drag([(23.5, 34.5), (25.5, 47.5)], 6); await drag([(23.5, 19.5), (25.5, 25.5)], 6)
        # --- Things
        await pg.click('[data-tool=place]'); await pg.click('[data-cat=things]')
        await pg.click('[data-place=windmill]'); await tap(13, 11)
        await pg.click('[data-place=fence]'); await drag([(27, 37), (37, 37), (37, 44)], 14)
        await pg.click('[data-place=torch]'); await tap(22.5, 25.5); await tap(26.5, 25.5)
        await pg.click('[data-place=sign]'); await tap(22.5, 36)
        await pg.click('[data-cat=nature]'); await pg.click('[data-place=mushroom]'); await tap(35.5, 17.2)
        await pg.click('[data-place=bush]'); await drag([(4, 40), (18, 44)], 10)
        await pg.click('[data-place=rock]'); await tap(40, 22); await tap(43, 40)
        await pg.click('[data-place=pine]'); await drag([(44, 4), (44, 24)], 10)
        await pg.click('[data-cat=creatures]'); await pg.click('[data-place=start]'); await tap(24.5, 42)
        # write on the sign
        await pg.click('[data-tool=move]'); await tap(22.5, 36); await pg.click('#writeBtn'); await pg.fill('#signText', 'Windmill Hill, over the bridge'); await pg.click('#signDone')
        print('sign:', await R("JSON.stringify(__builder.room.props.find(p => p.k === 'sign'))"))
        print('fences:', await R("__builder.room.props.filter(p => p.k === 'fence').map(p => p.rot).join(',')"))
        await R("__builder.setTool('paint')"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=OUT + '01_ink.png')
        await pg.click('#menuBtn'); await pg.click('[data-act=style]'); await pg.wait_for_timeout(300); await pg.screenshot(path=OUT + '02_survey.png')
        await pg.click('#menuBtn'); await pg.click('[data-act=style]'); await pg.wait_for_timeout(200)
        await R("(() => { const v = __builder.view; v.s = 24; v.x = 25; v.z = 20; })()"); await pg.mouse.move(200, 300); await pg.mouse.wheel(0, 1); await pg.wait_for_timeout(300)
        await pg.screenshot(path=OUT + '03_ink_zoom.png')
        print('estimate', await R("JSON.stringify(__builder.estimate())"))
        open('land.room.json', 'w').write(await R("__builder.ROOM.toText(__builder.room)"))
        # ================= PLAY =================
        await pg.click('#playBtn'); await pg.wait_for_timeout(3500)
        await pg.screenshot(path=OUT + '10_start.png')
        W = "__builder.game.world"; V = f"{W}.pip.position.constructor"
        async def put(x, z, face=None, wait=500):
            await R(f"(() => {{ const w = {W}; w.pip.position.set({x}, 0, {z}); w.py = w.surfAt({x}, {z}); w.air = false; w.camPos.copy(w.pip.position); w.target = null; {'' if face is None else f'w.pip.rotation.y = {face};'} }})()"); await pg.wait_for_timeout(wait)
        st = lambda: R(f"(() => {{ const w = {W}; return [+w.pip.position.x.toFixed(2), +w.py.toFixed(2), +w.pip.position.z.toFixed(2)]; }})()")
        # the sign speaks
        await put(22.5, 37.5, 3.14, 900); print('near the sign, toast:', await pg.inner_text('#toast'))
        # water stops Pip; the bridge carries him
        await put(15, 36, 3.14); await R(f"{W}.target = new {V}(15, 0, 28)"); await pg.wait_for_timeout(2200); print('walking into the pond, Pip stops at', await st(), '(water starts at z 34)')
        await put(24.5, 36, 3.14); await R(f"{W}.target = new {V}(24.5, 0, 24)"); await pg.wait_for_timeout(3600); print('across the bridge to', await st())
        await pg.screenshot(path=OUT + '11_bridge.png')
        # the plateau is 2 steps: walking stops, a jump gets up
        await put(13, 21.5, 3.14); await R(f"{W}.target = new {V}(13, 0, 15)"); await pg.wait_for_timeout(1500); print('walking at the 2-step plateau:', await st(), '(edge at z 19)')
        await R(f"(() => {{ const w = {W}; w.target = new {V}(13, 0, 12); }})()"); await pg.wait_for_timeout(250); await pg.click('#jumpBtn'); await pg.wait_for_timeout(1300)
        print('after a jump:', await st())
        await pg.screenshot(path=OUT + '12_plateau.png')
        # the mesa is 4 steps: a jump is not enough, the mushroom is
        await put(39.5, 19.5, 3.14); await R(f"{W}.target = new {V}(39.5, 0, 12)"); await pg.wait_for_timeout(250); await pg.click("#jumpBtn"); await pg.wait_for_timeout(1300)
        print('jumping at the 4-step mesa:', await st())
        await put(35.5, 18.6, 3.14); await R(f"{W}.target = new {V}(35.5, 0, 12)"); await pg.wait_for_timeout(450); await pg.screenshot(path=OUT + '13_bounce.png'); await pg.wait_for_timeout(1800)
        print('after the bounce mushroom:', await st())
        await pg.screenshot(path=OUT + '14_mesa.png')
        await put(24.5, 30, 0); await pg.wait_for_timeout(800); await pg.screenshot(path=OUT + '15_pond.png')
        print('play:', (await pg.inner_text('#ptri')).replace('\n', ' '))
        print('\n'.join(logs) or 'no page errors')
        await b.close()
asyncio.run(main())
