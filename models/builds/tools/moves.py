# Frozen frames of each build's motion and of its hidden sides, from the viewer's 3/4 camera on its ground:
# fence (game span, front and back), signpost back, mushroom bounce (seven moments), torch flicker (four moments), windmill sails
# turning (three moments), its back, the balcony and sail boards from above and its side (the sails sweep clear of the balcony rail). -> builds_moves.png
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/builds/'
# (pick, yaw, pitch, dist, target y), label, pose js
FE = (0, .5, .3, 5.2, .6); FB = (0, 3.6, .3, 5.2, .6); SG = (1, 3.4, .25, 4.6, .85); MU = (2, .5, .3, 3.6, .55); TO = (3, .6, .2, 4.4, 1.0)
WM = (4, .4, .15, 58, 11.0); WB = (4, 3.5, .15, 58, 11.0)   # the windmill is 22 m tall
FR = [(FE, 'fence (game span 1.6)', "{}"), (FB, 'fence back', "{}"), (SG, 'signpost back', "{}"),
      (MU, 'mushroom rest', "{act:'bounce',at:-1}"), (MU, 'bounce 0.04 s', "{act:'bounce',at:.04}"), (MU, 'bounce 0.08 s', "{act:'bounce',at:.08}"),
      (MU, 'bounce 0.15 s', "{act:'bounce',at:.15}"), (MU, 'bounce 0.22 s', "{act:'bounce',at:.22}"), (MU, 'bounce 0.32 s', "{act:'bounce',at:.32}"),
      (MU, 'bounce 0.45 s', "{act:'bounce',at:.45}"),
      (TO, 'torch t 0.00', "{t:0}"), (TO, 'torch t 0.12', "{t:.12}"), (TO, 'torch t 0.24', "{t:.24}"), (TO, 'torch t 0.36', "{t:.36}"),
      (WM, 'sails 0.0 rad (boards level)', "{t:0,sail:0}"), (WM, 'sails 0.4 rad', "{t:0,sail:.4}"), (WM, 'sails 0.8 rad', "{t:0,sail:.8}"), (WB, 'windmill back', "{t:0,sail:.3}"),
      ((4, .9, .55, 60, 10.4), 'balcony + boards from above', "{t:0,sail:.3}"), ((4, 1.6, .1, 60, 12.0), 'side: boards in front of sails', "{t:0,sail:0}")]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        tiles = []; cur = None
        for (pick, yaw, pitch, dist, ty), name, pose in FR:
            if pick != cur:
                await pg.evaluate(f"(()=>{{const d=__dbg; d.MODELS.group9.pick={pick}; d.setMode('group9');}})()"); await pg.wait_for_timeout(600); cur = pick
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);const it=d.cur().children[0];it.position.set(0,0,0);it.userData.pose={pose};if({pick}===4){{d.scene.fog=null;d.camera.far=3000;d.camera.updateProjectionMatrix();}}}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .12), w, int(h * .88))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 170, 20), fill=(255, 255, 255)); d.text((6, 4), name, fill=(0, 0, 0)); tiles.append(im)
        W_, H_ = tiles[0].size; per = 6; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, (i // per) * H_))
        S.save(ME + 'builds_moves.png')
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e])
        await b.close()
asyncio.run(main())
