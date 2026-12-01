# Frozen frames of each charm's motion from a 3/4 camera: acorn idle (crack pulse low / high), throw (three moments, seen side-on so the
# flame trail streams out behind it like the throw drawing), hit flash; feather idle (ribbons orbiting, two moments), gust (three moments),
# ribbons hidden, hit flash.  -> charms_moves.png
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/charms/'
# tab, label, pose, flash, yaw, pitch, dist, ribbons
FR = [('emberAcorn', 'idle: cracks dim', "{t:1.8}", 0, .5, .2, 2.6, 1), ('emberAcorn', 'idle: cracks bright', "{t:.6}", 0, .5, .2, 2.6, 1),
      ('emberAcorn', 'throw: 0.15 s', "{t:0,act:'throw',at:.15,spin:.8}", 0, -1.5708, .12, 3.4, 1), ('emberAcorn', 'throw: 0.45 s', "{t:0,act:'throw',at:.45,spin:2.6}", 0, -1.5708, .12, 3.4, 1),
      ('emberAcorn', 'throw: 0.8 s', "{t:0,act:'throw',at:.8,spin:4.4}", 0, -1.5708, .12, 3.4, 1), ('emberAcorn', 'hit flash', "{t:.6}", 1, .5, .2, 2.6, 1),
      ('galeFeather', 'idle: ribbons orbit', "{t:.4,orbit:.3}", 0, .5, .15, 3.6, 1), ('galeFeather', 'idle: later', "{t:2.2,orbit:2.1}", 0, .5, .15, 3.6, 1),
      ('galeFeather', 'gust: 0.1 s', "{t:0,act:'gust',at:.1,orbit:.6}", 0, .5, .15, 3.6, 1), ('galeFeather', 'gust: 0.35 s', "{t:0,act:'gust',at:.35,orbit:1.4}", 0, .5, .15, 3.6, 1),
      ('galeFeather', 'gust: 0.7 s', "{t:0,act:'gust',at:.7,orbit:2.6}", 0, .5, .15, 3.6, 1), ('galeFeather', 'ribbons hidden', "{t:.4,orbit:.3}", 0, .5, .15, 3.6, 0),
      ('galeFeather', 'hit flash', "{t:.4,orbit:.3}", 1, .5, .15, 3.6, 1)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        tiles = []; cur = None
        for tab, name, pose, fl, yaw, pitch, dist, rb in FR:
            if tab != cur:
                await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(600); cur = tab
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};const it=d.cur().userData.item;o.target.set(0,it.position.y,0);it.userData.pose={pose};it.userData.setFlash({fl});if(it.userData.ribbons)it.userData.ribbons.visible={'true' if rb else 'false'};}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .12), w, int(h * .88))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 170, 20), fill=(255, 255, 255)); d.text((6, 4), name, fill=(0, 0, 0)); tiles.append(im)
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 7, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles[:6]): S.paste(t, (i * W_, 0))
        for i, t in enumerate(tiles[6:]): S.paste(t, (i * W_, H_))
        S.save(ME + 'charms_moves.png')
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e])
        await b.close()
asyncio.run(main())
