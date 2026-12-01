# Frozen frames of each move (hover x2, flee x2, flash x2, hurt x2), plus the hit flash and the sculpted rest pose, from a 3/4 front camera,
# and one Clover Hill scene shot with Pip walking up to the glimmerwing (it flashes, then flees).
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/glimmerwing/'
FRAMES = [('hover: wings up', "{t:.078,blend:0}", 0), ('hover: wings down', "{t:.234,blend:0}", 0), ('flee: wings up', "{t:.034,blend:1}", 0), ('flee: wings down', "{t:.1,blend:1}", 0),
          ('flash: eye-spots lit', "{t:0,blend:0,act:'flash',at:.2}", 0), ('flash: fading', "{t:0,blend:0,act:'flash',at:.7}", 0),
          ('hurt: recoil', "{t:0,blend:0,act:'hurt',at:.07}", 0), ('hurt: settle', "{t:0,blend:0,act:'hurt',at:.25}", 0),
          ('hit flash', "{t:.078,blend:0}", 1), ('rest (as drawn, wings folded)', "{rest:true}", 0)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        await pg.evaluate("document.querySelector('#tabs [data-m=glim]').click()"); await pg.wait_for_timeout(600)
        tiles = []
        for name, pose, fl in FRAMES:
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw=.6;o.pitch=.22;o.dist=8.4;o.target.set(0,.95,0);const u=d.cur().userData;u.pose={pose};u.setFlash({fl});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .1), w, int(h * .9))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 210, 22), fill=(255, 255, 255)); d.text((6, 5), name, fill=(0, 0, 0)); tiles.append(im)
        await pg.evaluate("__dbg.cur().userData.pose=null; __dbg.cur().userData.setFlash(0)")
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 5, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % 5) * W_, (i // 5) * H_))
        S.save(ME + 'glimmerwing_moves.png')
        await pg.evaluate("__dbg.setMode('scene')"); await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const W=__dbg.world(); W.pip.position.set(1.6,0,-2.2); W.target=null;})()"); await pg.wait_for_timeout(450)
        await pg.locator('#view').screenshot(path=ME + 'glimmerwing_scene.png')
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '| scene:', await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
