import asyncio, json
from playwright.async_api import async_playwright
OUT = 'shots/d'

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        ctx = await b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR ' + str(e)))
        await pg.goto('http://localhost:8765/builder.html'); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()")
        S = lambda x, z: pg.evaluate(f"(() => {{ const r = document.getElementById('map').getBoundingClientRect(); const s = __builder.toS({x},{z}); return [s[0]+r.left, s[1]+r.top]; }})()")
        async def drag(pts, steps=8):
            a = await S(*pts[0]); await pg.mouse.move(*a); await pg.mouse.down()
            for q in pts[1:]:
                c = await S(*q); await pg.mouse.move(*c, steps=steps)
            await pg.mouse.up()
        async def tap(x, z): a = await S(x, z); await pg.mouse.click(*a)
        R = lambda js: pg.evaluate(js)
        # --- Ground: cobblestone floor with Fill box
        await pg.click('[data-paint=c]')
        for _ in range(3): await pg.click('#brushBtn')            # 1 -> 3 -> 5 -> Fill box
        await drag([(8.5, 6.5), (40.5, 40.5)], 10)
        await pg.screenshot(path=OUT + '01_floor.png')
        # --- Walls: one Box room drag for the outside, free drawing for the inside
        await pg.click('[data-tool=walls]'); await pg.click('[data-land=walls]'); await pg.click('[data-wall="#"]'); await pg.click('#wallShape')   # Box room
        await drag([(8.5, 6.5), (40.5, 40.5)], 10)
        await drag([(30.5, 6.5), (40.5, 16.5)], 6)                # the secret room in the corner
        await pg.click('#wallShape')                              # back to Draw
        await drag([(9.5, 23.5), (21.5, 23.5)], 10); await drag([(26.5, 23.5), (39.5, 23.5)], 10)   # a dividing wall with a doorway
        await pg.click('[data-wall="x"]'); await tap(30.5, 11.5)  # one cracked wall hides the secret room
        await pg.click('[data-wall="-"]'); await drag([(12.5, 33.5), (18.5, 33.5)], 6)   # a low wall
        await pg.screenshot(path=OUT + '02_walls.png')
        print('walls:', await R("__builder.room.walls.join('').split('').filter(c=>c!=='.').length"), 'squares,', await R("__builder.room.walls.join('').split('').filter(c=>c==='x').length"), 'cracked')
        # --- Place: treasure, traps, a Thornbug, Pip
        await pg.click('[data-tool=place]')
        await pg.click('[data-cat=treasure]'); await pg.click('[data-place=chest]'); await tap(35.5, 11.5)
        await pg.click('[data-place=coin]'); await drag([(14, 37.5), (20, 37.5), (21, 30)], 8)
        await pg.click('[data-place=star_compass]'); await tap(11, 38)
        await pg.click('[data-place=gale_feather]'); await tap(36.5, 20)
        await pg.click('[data-cat=traps]'); await drag([(22.5, 26.5), (25.5, 26.5)], 6); await drag([(22.5, 27.5), (25.5, 27.5)], 6)
        await pg.click('[data-cat=creatures]'); await pg.click('[data-place=thornbug]'); await tap(18, 14)
        await pg.click('[data-place=start]'); await tap(24, 37.5)
        await pg.click('[data-cat=nature]'); await pg.click('[data-place=pine]'); await drag([(3, 45), (3, 4), (45, 3), (45, 45)], 16)
        # --- Move: make the chest hold the Ember Acorn, hide the Star Compass
        await pg.click('[data-tool=move]')
        await tap(35.5, 11.5)
        for _ in range(1): await pg.click('#holdBtn')
        print('chest holds:', await R("__builder.room.chests[0].holds"))
        await pg.screenshot(path=OUT + '03_chest.png')
        await tap(11, 38); await pg.click('#hideBtn')
        print('star compass hidden:', await R("__builder.room.items.find(i=>i.k==='star_compass').hidden"))
        await pg.screenshot(path=OUT + '04_built.png')
        await pg.click('[data-tool=place]'); await pg.click('[data-cat=treasure]'); await pg.wait_for_timeout(200)
        await pg.screenshot(path=OUT + '05_treasure_tray.png')
        await pg.click('[data-tool=walls]'); await pg.click('[data-land=walls]'); await pg.wait_for_timeout(200); await pg.screenshot(path=OUT + '06_walls_tray.png')
        est = json.loads(await R("JSON.stringify(__builder.estimate())")); print('estimate', est)
        counts = await R("(() => { const r = __builder.room; return { coins: r.items.filter(i=>i.k==='coin').length, items: r.items.length, spikes: r.traps.length, trees: r.props.length, chests: r.chests.length }; })()")
        print('counts', counts)
        open('dungeon.room.json', 'w').write(await R("__builder.ROOM.toText(__builder.room)"))
        # ================= PLAY =================
        await pg.click('#playBtn'); await pg.wait_for_timeout(3000)
        await pg.screenshot(path=OUT + '10_play_start.png')
        W = "__builder.game.world"
        put = lambda x, z, face=None: R(f"(() => {{ const w = {W}; w.pip.position.set({x}, 0, {z}); w.camPos.copy(w.pip.position); w.target = null; {'' if face is None else f'w.pip.rotation.y = {face};'} }})()")
        # 1. walk straight into the dividing wall: Pip stops at its face (wall squares z 23..24)
        await put(14, 27)
        await R(f"{W}.target = new {W}.pip.position.constructor(14, 0, 18)")
        await pg.wait_for_timeout(2500)
        print('walked north into the wall, Pip stopped at z =', await R(f"+{W}.pip.position.z.toFixed(2)"), '(wall face is at 24)')
        # 2. Pip just north of the wall: the wall between him and the camera goes see-through
        await put(15, 21.5, 3.14); await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + '11_cutaway.png')
        # 3. spikes: stand on one and wait for it to come up
        await put(23, 27, 3.14); h0 = await R(f"{W}.hearts")
        await pg.wait_for_timeout(3300)
        print('spikes: hearts', h0, '->', await R(f"{W}.hearts"))
        await pg.screenshot(path=OUT + '12_spikes.png')
        # 4. coins and the hidden Star Compass
        await R(f"{W}.target = null"); await put(14, 37.5); await pg.wait_for_timeout(900); await put(14, 37.5)
        await R(f"{W}.target = new {W}.pip.position.constructor(20.5, 0, 37.5)"); await pg.wait_for_timeout(2200)
        print('coins after walking the trail:', await R(f"{W}.coins"))
        vis0 = await R(f"{W}.items.find(i=>i.k==='star_compass').m.visible"); await put(13, 38); await pg.wait_for_timeout(500)
        vis1 = await R(f"{W}.items.find(i=>i.k==='star_compass').m.visible")
        await pg.screenshot(path=OUT + '13_hidden.png')
        await R(f"{W}.target = new {W}.pip.position.constructor(11, 0, 38)"); await pg.wait_for_timeout(1200)
        print('Star Compass: visible from afar', vis0, '| visible up close', vis1, '| found', await R(f"{W}.found"))
        # 5. the cracked wall: three swings, then walk in and open the chest
        await put(28.9, 12, 1.5708); await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + '14_cracked.png')
        for i in range(3):
            await R(f"{W}.pip.rotation.y = 1.5708"); await pg.click('#atkBtn'); await pg.wait_for_timeout(800)
            print('  swing', i + 1, 'wall hits:', await R(f"{W}.cracks[0].hits"))
        await pg.wait_for_timeout(600)
        print('cracked wall square is now:', repr(await R(f"{W}.walls[11][30]")))
        await pg.screenshot(path=OUT + '15_broken.png')
        await R(f"{W}.target = new {W}.pip.position.constructor(34.2, 0, 11.6)"); await pg.wait_for_timeout(2600)
        print('Pip walked through the gap to x =', await R(f"+{W}.pip.position.x.toFixed(2)"))
        await R(f"(() => {{ const w = {W}, c = w.chests[0].m.position, p = w.pip.position; w.pip.rotation.y = Math.atan2(c.x - p.x, c.z - p.z); }})()")
        await pg.click('#atkBtn'); await pg.wait_for_timeout(1400)
        print('chest opened:', await R(f"{W}.chests[0].opened"), '| found:', await R(f"{W}.found"), '| coins', await R(f"{W}.coins"))
        await pg.screenshot(path=OUT + '16_chest.png')
        print('play:', (await pg.inner_text('#ptri')).replace('\n', ' '), '| hud:', (await pg.inner_text('#hud')).replace('\n', ' '))
        print('\n'.join(logs) or 'no page errors')
        await b.close()
asyncio.run(main())
