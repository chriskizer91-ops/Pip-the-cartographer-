# Frozen frames of each move (idle, walk x2, lunge x3, hurt x2, flash) from a 3/4 high camera, plus one Clover Hill scene shot.
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/thornbug/'
FRAMES = [('idle', "{walk:0,blend:0}", 0), ('walk A', "{walk:.8,blend:1}", 0), ('walk B', "{walk:.8+Math.PI,blend:1}", 0),
          ('lunge windup', "{walk:0,blend:0,act:'lunge',at:.16}", 0), ('lunge charge', "{walk:0,blend:0,act:'lunge',at:.3}", 0),
          ('hurt recoil', "{walk:0,blend:0,act:'hurt',at:.07}", 0), ('hurt settle', "{walk:0,blend:0,act:'hurt',at:.22}", 0), ('hit flash', "{walk:0,blend:0,rest:true}", 1)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        await pg.evaluate("document.querySelector('#tabs [data-m=bug2]').click()"); await pg.wait_for_timeout(600)
        tiles = []
        for name, pose, fl in FRAMES:
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw=.9;o.pitch=.35;o.dist=7.2;o.target.set(0,.75,.2);const u=d.cur().userData;u.pose={pose};u.setFlash({fl});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .12), w, int(h * .92))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 150, 22), fill=(255, 255, 255)); d.text((6, 5), name, fill=(0, 0, 0)); tiles.append(im)
        await pg.evaluate("__dbg.cur().userData.pose=null; __dbg.cur().userData.setFlash(0)")
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 4, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % 4) * W_, (i // 4) * H_))
        S.save(ME + 'thornbug_moves.png')
        # Clover Hill with the new bug: walk Pip next to it so it lunges
        await pg.evaluate("__dbg.setMode('scene')"); await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const W=__dbg.world(); W.pip.position.set(-2.2,0,-1.2); W.target=null;})()"); await pg.wait_for_timeout(2500)
        await pg.locator('#view').screenshot(path=ME + 'thornbug_scene.png')
        print('errors:', errs, '| scene:', await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
