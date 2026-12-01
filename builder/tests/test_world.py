import asyncio, json
from playwright.async_api import async_playwright
OUT = 'shots/w'

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        ctx = await b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.goto('http://localhost:8765/builder.html'); await pg.wait_for_timeout(2000)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(2500)
        R = lambda js: pg.evaluate(js)
        WS = lambda c, r: R(f"(() => {{ const q = document.getElementById('wmap').getBoundingClientRect(), s = __builder.wToS({c},{r}); return [s[0]+q.left, s[1]+q.top]; }})()")
        S = lambda x, z: R(f"(() => {{ const q = document.getElementById('map').getBoundingClientRect(), s = __builder.toS({x},{z}); return [s[0]+q.left, s[1]+q.top]; }})()")
        async def wtap(c, r): a = await WS(c, r); await pg.mouse.click(*a); await pg.wait_for_timeout(250)
        async def tap(x, z): a = await S(x, z); await pg.mouse.click(*a); await pg.wait_for_timeout(150)
        async def drag(pts, steps=8):
            a = await S(*pts[0]); await pg.mouse.move(*a); await pg.mouse.down()
            for q in pts[1:]: c = await S(*q); await pg.mouse.move(*c, steps=steps)
            await pg.mouse.up()
        # 1. the first room gets a little path and some trees so its card shows something
        await pg.click('[data-paint=d]'); await pg.click('#brushBtn'); await drag([(24, 47), (24, 24), (47, 24)], 12)
        await pg.click('[data-tool=place]'); await pg.click('[data-place=oak]'); await drag([(6, 40), (8, 8), (40, 6)], 14)
        await pg.click('#worldBtn'); await pg.wait_for_timeout(500)
        await pg.screenshot(path=OUT + '01_one_room.png')
        # 2. add rooms with the + squares
        await wtap(1.5, 0.5)
        await pg.wait_for_timeout(300); await pg.screenshot(path=OUT + '02_types.png')
        await pg.click('#typesList .tcard:nth-child(2)')        # Mirror Creek
        await wtap(0.5, 1.5); await pg.click('#typesList .tcard:nth-child(3)')   # Amber Woods, south
        await wtap(1.5, -0.5); await pg.click('#typesList .tcard:nth-child(4)')  # Glowcap Hollow, north of the creek
        await wtap(-0.5, 0.5); await pg.click('#typesList .tcard:nth-child(5)')  # Windmill Ridge, west
        info = await R("JSON.stringify({ rooms: __builder.world.rooms.map(e => [e.id, e.at, e.room.type, e.room.exits.map(x => x.side).join('')]), joins: __builder.WORLD.joins(__builder.world).map(j => j.a + '-' + j.side + '-' + j.b + ':' + j.state) })")
        print('world:', info)
        # 3. close one path by tapping the gap between Mirror Creek and Glowcap Hollow
        await wtap(1.5, 0.0)
        print('after tapping the gap:', await R("__builder.WORLD.joins(__builder.world).find(j => j.side === 's' && j.b.startsWith('mirror')).state"))
        await pg.screenshot(path=OUT + '03_world.png')
        await wtap(1.5, 0.0)
        print('tapped again:', await R("__builder.WORLD.joins(__builder.world).find(j => j.side === 's' && j.b.startsWith('mirror')).state"))
        # 4. open Mirror Creek (tap it twice) and paint water so its card changes
        await wtap(1.5, 0.5); await wtap(1.5, 0.5); await pg.wait_for_timeout(400)
        print('open room:', await R("__builder.room.name"), '| exits', await R("JSON.stringify(__builder.room.exits)"))
        await pg.screenshot(path=OUT + '04_creek_room.png')
        # paths are in Place > Paths; add one on the north edge too (Glowcap is north, so it joins)
        await pg.click('[data-tool=place]'); await pg.click('[data-cat=paths]'); await pg.click('[data-place=exit]')
        await tap(10, 1)
        print('exits now:', await R("__builder.room.exits.map(x => x.side + '@' + x.at).join(' ')"))
        await pg.screenshot(path=OUT + '05_paths.png')
        # 5. room settings: make the Glowcap room smaller
        await pg.click('#worldBtn'); await pg.wait_for_timeout(300); await wtap(1.5, -0.5); await wtap(1.5, -0.5); await pg.wait_for_timeout(300)
        await pg.click('#menuBtn'); await pg.click('[data-act=settings]'); await pg.wait_for_timeout(200)
        await pg.click('#rsSize [data-n="32"]'); await pg.wait_for_timeout(200); await pg.screenshot(path=OUT + '06_settings.png'); await pg.click('#rsDone')
        print('glowcap size:', await R("__builder.room.size"), '| its exits:', await R("JSON.stringify(__builder.room.exits)"))
        await pg.click('#worldBtn'); await pg.wait_for_timeout(500); await pg.screenshot(path=OUT + '07_world_more.png')
        # ================= PLAY across rooms =================
        await pg.click('#wplay'); await pg.wait_for_timeout(3200)
        W = "__builder.game.world"
        print('playing in:', await R(f"{W}.name"))
        # walk out of the east path of the first room
        ex = json.loads(await R(f"JSON.stringify({W}.exits.find(e => e.side === 'e'))"))
        await R(f"(() => {{ const w = {W}; w.pip.position.set(w.size[0] - 3, 0, {ex['at'] + ex['w'] / 2}); w.camPos.copy(w.pip.position); w.target = new w.pip.position.constructor(w.size[0] + 2, 0, {ex['at'] + ex['w'] / 2}); }})()")
        await pg.wait_for_timeout(900); await pg.screenshot(path=OUT + '10_travel.png')
        await pg.wait_for_timeout(1400)
        print('now in:', await R(f"{W}.name"), '| Pip at', await R(f"{W}.pip.position.toArray().map(v => +v.toFixed(1))"), '| arrived from the', 'west' if await R(f"{W}.pip.position.x") < 5 else '?')
        await pg.screenshot(path=OUT + '11_arrived.png')
        # Pip's map: two rooms mapped, the rest in fog
        await pg.click('#pmapBtn'); await pg.wait_for_timeout(500); await pg.screenshot(path=OUT + '12_pipmap.png')
        print('map note:', await pg.inner_text('#pmapNote'))
        await pg.click('#pmap')
        # 6. a dead end: the creek's east edge has no path, so make one there and walk into it
        await R(f"(() => {{ const w = {W}; w.exits.push({{ side: 'e', at: 20, w: 4 }}); w.pip.position.set(w.size[0] - 2, 0, 22); w.camPos.copy(w.pip.position); w.exitCool = 0; w.target = new w.pip.position.constructor(w.size[0] + 2, 0, 22); }})()")
        await pg.wait_for_timeout(1200)
        print('dead end: still in', await R(f"{W}.name"), '| toast:', await pg.inner_text('#toast'))
        print('\n'.join(logs) or 'no page errors')
        await b.close()
asyncio.run(main())
