# Frozen frames of the gentle sway (trees + bush): the real sway at its two extremes, and the same two moments with the sway made 8x
# bigger so the motion can be seen (trunk fixed, canopy moves). Last row: the Clover Hill test scene planted with the new props
# (the tree in front of the camera dithers out), hit flash.  -> flora_moves.png
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/flora/'
PROPS = [('floraOak', 4.5, 'Oak'), ('floraBirch', 4.5, 'Birch'), ('floraPine', 5.0, 'Pine'), ('floraBush', 1.2, 'Flower Bush')]
# phase at the stage origin is 0: x sway ~ sin(1.15 t) -> extremes at t = 1.366 and t = 4.098
FR = [('sway: left extreme', 1.366, 1), ('sway: right extreme', 4.098, 1), ('8x sway: left', 1.366, 8), ('8x sway: right', 4.098, 8)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 360, 520, 1)
        tiles = []
        for tab, H, lab in PROPS:
            await pg.evaluate(f"__dbg.setMode('{tab}')"); await pg.wait_for_timeout(500)
            for name, t, k in FR:
                await pg.evaluate(f"""(()=>{{const d=__dbg,o=d.orbit;o.yaw=0;o.pitch=.15;o.dist={H * 2.6};o.target.set(0,{H * .5},0);const u=d.cur().userData;u.pose={{t:{t}}};
                  const s=u.mat.userData.u.uSway; s.base=s.base??s.value; s.value=s.base*{k};}})()""")
                await pg.wait_for_timeout(250); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
                im = Image.open(f).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 20), fill=(255, 255, 255)); d.text((6, 4), f'{lab} {name}', fill=(0, 0, 0)); tiles.append(im)
            await pg.evaluate("(()=>{const s=__dbg.cur().userData.mat.userData.u.uSway; s.value=s.base;})()")
        # hit flash on the oak
        await pg.evaluate("__dbg.setMode('floraOak')"); await pg.wait_for_timeout(400)
        await pg.evaluate("(()=>{const d=__dbg,o=d.orbit;o.yaw=.6;o.pitch=.3;o.dist=12;o.target.set(0,2.2,0);d.cur().userData.setFlash(1);})()"); await pg.wait_for_timeout(250)
        await pg.locator('#view').screenshot(path=ME + 'out/mv.png'); im = Image.open(ME + 'out/mv.png').convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 20), fill=(255, 255, 255)); d.text((6, 4), 'Oak: hit flash', fill=(0, 0, 0)); tiles.append(im)
        # the test scene with the new props
        await pg.set_viewport_size({'width': 720, 'height': 520})
        await pg.evaluate("__dbg.setMode('scene')"); await pg.wait_for_timeout(2500)
        await pg.locator('#view').screenshot(path=ME + 'out/mv_scene.png'); tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '| scene', tri)
        await b.close()
    W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 4, H_ * 4 + 380), (255, 255, 255))
    for i, t in enumerate(tiles[:16]): S.paste(t, ((i % 4) * W_, (i // 4) * H_))
    sc = Image.open(ME + 'out/mv_scene.png').convert('RGB'); sc.thumbnail((W_ * 4 - W_ - 10, 380)); fl = tiles[16]; fl.thumbnail((W_, 380))
    S.paste(fl, (0, H_ * 4)); S.paste(sc, (W_ + 10, H_ * 4)); d = ImageDraw.Draw(S); d.rectangle((W_ + 10, H_ * 4, W_ + 330, H_ * 4 + 18), fill=(255, 255, 255))
    d.text((W_ + 14, H_ * 4 + 3), 'Clover Hill test scene planted with the new props', fill=(0, 0, 0))
    S.save(ME + 'flora_moves.png')
asyncio.run(main())
