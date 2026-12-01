# Frozen frames of each find's motion from a 3/4 camera on the viewer's ground: chest open (six moments) and close, pedestal item bob
# and spin (with the Ember Acorn on the item spot), sparkle ring idle + collect, boulder idle + break (five moments). -> finds_moves.png
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/finds/'
# tab, label, pose, flash, yaw, pitch, dist, target y
C = ('treasureChest', .5, .3, 4.2, .55); PD = ('pedestal', .5, .2, 4.4, .7); RG = ('sparkleRing', .5, .45, 4.4, .3); BO = ('crackedBoulder', .5, .25, 5.4, .6)
FR = [(C, 'chest closed', "{ang:0,light:0,t:0}", 0), (C, 'open: 0.15 s', "{act:'open',at:.15,t:0}", 0), (C, 'open: 0.3 s', "{act:'open',at:.3,t:0}", 0),
      (C, 'open: 0.45 s', "{act:'open',at:.45,t:0}", 0), (C, 'open: 0.6 s', "{act:'open',at:.6,t:0}", 0), (C, 'open: 1.0 s', "{act:'open',at:1.0,t:0}", 0),
      (C, 'open, settled', "{act:'open',at:2.4,t:.7}", 0), (C, 'close: 0.25 s', "{act:'close',at:.25,t:0}", 0),
      (PD, 'item bob: low', "{t:-.75,spin:0}", 0), (PD, 'item bob: high', "{t:.75,spin:1.2}", 0), (PD, 'hit flash', "{t:0,spin:2.4}", 1),
      (RG, 'ring idle', "{t:0}", 0), (RG, 'collect: 0.15 s', "{t:0,act:'collect',at:.15}", 0), (RG, 'collect: 0.35 s', "{t:0,act:'collect',at:.35}", 0),
      (RG, 'collect: 0.6 s', "{t:0,act:'collect',at:.6}", 0),
      (BO, 'boulder idle', "{t:0}", 0), (BO, 'break: 0.12 s', "{t:0,act:'break',at:.12}", 0), (BO, 'break: 0.3 s', "{t:0,act:'break',at:.3}", 0),
      (BO, 'break: 0.55 s', "{t:0,act:'break',at:.55}", 0), (BO, 'break: 0.9 s', "{t:0,act:'break',at:.9}", 0), (BO, 'break: done', "{t:0,act:'break',at:1.34}", 0)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        tiles = []; cur = None
        for (tab, yaw, pitch, dist, ty), name, pose, fl in FR:
            if tab != cur:
                await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(600); cur = tab
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);const it=d.cur();it.userData.pose={pose};it.userData.setFlash({fl});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .2), w, int(h * .8))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 150, 20), fill=(255, 255, 255)); d.text((6, 4), name, fill=(0, 0, 0)); tiles.append(im)
        W_, H_ = tiles[0].size; per = 7; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, (i // per) * H_))
        S.save(ME + 'finds_moves.png')
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e])
        await b.close()
asyncio.run(main())
