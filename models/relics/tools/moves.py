# Frozen frames of each relic's motion from a 3/4 camera on the viewer's ground: lantern idle pulse (dim / bright), reveal (three moments),
# ground ring on (and during a reveal), hit flash; shield idle, block (four moments), back, hit flash.  -> relics_moves.png
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/relics/'
# tab, label, pose, flash, yaw, pitch, dist, ring
FR = [('glowcapLantern', 'idle: glow low', "{t:2.15}", 0, .5, .2, 2.6, 0), ('glowcapLantern', 'idle: glow high', "{t:.7}", 0, .5, .2, 2.6, 0),
      ('glowcapLantern', 'reveal: 0.1 s', "{t:.7,act:'reveal',at:.1}", 0, .5, .2, 2.6, 0), ('glowcapLantern', 'reveal: 0.4 s', "{t:.7,act:'reveal',at:.4}", 0, .5, .2, 2.6, 0),
      ('glowcapLantern', 'reveal: 1.1 s', "{t:.7,act:'reveal',at:1.1}", 0, .5, .2, 2.6, 0), ('glowcapLantern', 'ground ring on', "{t:.7}", 0, .5, .55, 3.0, 1),
      ('glowcapLantern', 'ring + reveal 0.4 s', "{t:.7,act:'reveal',at:.4}", 0, .5, .55, 3.0, 1), ('glowcapLantern', 'hit flash', "{t:.7}", 1, .5, .2, 2.6, 0),
      ('thistleShield', 'idle', "{}", 0, .5, .15, 2.6, 0), ('thistleShield', 'block: 0.03 s', "{act:'block',at:.03}", 0, .5, .15, 2.6, 0),
      ('thistleShield', 'block: 0.08 s', "{act:'block',at:.08}", 0, .5, .15, 2.6, 0), ('thistleShield', 'block: 0.18 s', "{act:'block',at:.18}", 0, .5, .15, 2.6, 0),
      ('thistleShield', 'block: 0.32 s', "{act:'block',at:.32}", 0, .5, .15, 2.6, 0), ('thistleShield', 'back (arm loop)', "{}", 0, 3.6, .15, 2.6, 0),
      ('thistleShield', 'hit flash', "{}", 1, .5, .15, 2.6, 0)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        tiles = []; cur = None
        for tab, name, pose, fl, yaw, pitch, dist, rg in FR:
            if tab != cur:
                await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(600); cur = tab
            ty = ".36" if tab == 'glowcapLantern' else ".55"
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};const it=d.cur().userData.item;o.target.set(0,{ty},0);it.userData.pose={pose};it.userData.setFlash({fl});if(it.userData.showRing)it.userData.showRing({'true' if rg else 'false'});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .18), w, int(h * .82))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 170, 20), fill=(255, 255, 255)); d.text((6, 4), name, fill=(0, 0, 0)); tiles.append(im)
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 8, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles[:8]): S.paste(t, (i * W_, 0))
        for i, t in enumerate(tiles[8:]): S.paste(t, (i * W_, H_))
        S.save(ME + 'relics_moves.png')
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e])
        await b.close()
asyncio.run(main())
