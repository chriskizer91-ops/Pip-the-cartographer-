# Frozen frames of each move from a 3/4 front camera, plus one Clover Hill scene shot with Pip walking up to the bramblehog (it charges).
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/bramblehog/'
FRAMES = [('idle', "{walk:0,blend:0,c:0}", 0), ('trot A', "{walk:.5,blend:1,c:0}", 0), ('trot B', "{walk:.5+Math.PI,blend:1,c:0}", 0),
          ('telegraph (crouch, paw)', "{c:0,act:'telegraph',at:.25}", 0), ('telegraph (shiver)', "{c:0,act:'telegraph',at:.58}", 0), ('curl 0.1 s', "{c:.3}", 0),
          ('curl 0.2 s', "{c:.6}", 0), ('curl 0.3 s', "{c:.85}", 0), ('ball', "{c:1,spin:0}", 0), ('roll (spun 1/4 turn)', "{c:1,spin:1.57}", 0),
          ('uncurl half way', "{c:.5}", 0), ('hurt', "{c:0,act:'hurt',at:.07}", 0), ('hurt as a ball', "{c:1,spin:.4,act:'hurt',at:.07}", 0), ('hit flash', "{c:0,rest:true}", 1)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 412, 915, 1)
        await pg.evaluate("__dbg.setMode('hog')"); await pg.wait_for_timeout(600)
        tiles = []
        for name, pose, fl in FRAMES:
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw=.75;o.pitch=.3;o.dist=6.4;o.target.set(0,.7,0);const u=d.cur().userData;u.pose={pose};u.setFlash({fl});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((0, int(h * .2), w, int(h * .8))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 22), fill=(255, 255, 255)); d.text((6, 5), name, fill=(0, 0, 0)); tiles.append(im)
        await pg.evaluate("__dbg.cur().userData.pose=null; __dbg.cur().userData.setFlash(0)")
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 7, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % 7) * W_, (i // 7) * H_))
        S.save(ME + 'bramblehog_moves.png')
        # live state machine check: curl -> roll -> uncurl in real time
        st = await pg.evaluate("""(async()=>{const u=__dbg.cur().userData, out=[]; u.play('roll'); const t0=performance.now();
          await new Promise(r=>setTimeout(r,500)); out.push(u.state+' c='+u.c.toFixed(2)+' spin='+u.spin.toFixed(2));
          u.play('uncurl'); await new Promise(r=>setTimeout(r,600)); out.push(u.state+' c='+u.c.toFixed(2)); return out;})()""")
        print('state machine:', st)
        await pg.evaluate("__dbg.setMode('scene')"); await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const W=__dbg.world(); W.pip.position.set(2.5,0,-1.5); W.target=null;})()"); await pg.wait_for_timeout(1250)
        await pg.locator('#view').screenshot(path=ME + 'bramblehog_scene.png')
        print('scene AI:', await pg.evaluate("(()=>{const W=__dbg.world(); return W.hogAI+' '+W.hog.userData.state;})()"))
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '| scene:', await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
