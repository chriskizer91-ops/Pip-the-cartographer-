# Frozen frames of each move from a 3/4 front camera, plus a Clover Hill scene shot with Pip walking up to the rootback.
import asyncio, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/rootback/'
FRAMES = [('idle', "{walk:0,blend:0}", 0), ('walk: FL+BR lift', "{walk:Math.PI/2,blend:1}", 0), ('walk: passing', "{walk:Math.PI,blend:1}", 0),
          ('walk: FR+BL lift', "{walk:1.5*Math.PI,blend:1}", 0), ('stomp: rear up', "{act:'stomp',at:.55}", 0), ('stomp: slam', "{act:'stomp',at:.72}", 0),
          ('stomp: shake', "{act:'stomp',at:.85}", 0), ('retreat half way', "{headIn:.5}", 0), ('retreated', "{headIn:1}", 0),
          ('hurt: flinch', "{act:'hurt',at:.08}", 0), ('hurt: canopy swings back', "{act:'hurt',at:.25}", 0), ('hit flash', "{rest:true}", 1)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 640, 900, 1)
        await pg.evaluate("__dbg.setMode('root')"); await pg.wait_for_timeout(600)
        tiles = []
        for name, pose, fl in FRAMES:
            await pg.evaluate(f"(()=>{{const d=__dbg,o=d.orbit;o.yaw=.9;o.pitch=.2;o.dist=27;o.target.set(0,3.9,-.5);const u=d.cur().userData;u.pose={pose};u.setFlash({fl});}})()")
            await pg.wait_for_timeout(350); f = ME + 'out/mv.png'; await pg.locator('#view').screenshot(path=f)
            im = Image.open(f).convert('RGB'); w, h = im.size; im = im.crop((int(w * .1), int(h * .17), int(w * .9), int(h * .9))); d = ImageDraw.Draw(im); d.rectangle((0, 0, 210, 22), fill=(255, 255, 255)); d.text((6, 5), name, fill=(0, 0, 0)); tiles.append(im)
        await pg.evaluate("__dbg.cur().userData.pose=null; __dbg.cur().userData.setFlash(0)")
        W_, H_ = tiles[0].size; S = Image.new('RGB', (W_ * 6, H_ * 2), (255, 255, 255))
        for i, t in enumerate(tiles): S.paste(t, ((i % 6) * W_, (i // 6) * H_))
        S.save(ME + 'rootback_moves.png')
        st = await pg.evaluate("""(async()=>{const u=__dbg.cur().userData, out=[]; let hit=0; u.onStomp=()=>hit++; u.play('stomp');
          await new Promise(r=>setTimeout(r,1500)); out.push('stomp slams: '+hit+', act after: '+u.act);
          u.play('retreat'); await new Promise(r=>setTimeout(r,700)); out.push('retreat headIn='+u.headIn.toFixed(2));
          u.play('emerge'); await new Promise(r=>setTimeout(r,700)); out.push('emerge headIn='+u.headIn.toFixed(2)); return out;})()""")
        print('live moves:', st)
        await pg.evaluate("__dbg.setMode('scene')"); await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const W=__dbg.world(); W.pip.position.set(3.5,0,-3.5); W.target=null;})()"); await pg.wait_for_timeout(1500)
        await pg.locator('#view').screenshot(path=ME + 'rootback_scene.png')
        print('scene:', await pg.evaluate("(()=>{const W=__dbg.world(); return 'rootback at '+W.rb.position.x.toFixed(1)+','+W.rb.position.z.toFixed(1)+' act '+W.rb.userData.act;})()"))
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '| scene:', await pg.evaluate("document.getElementById('tri').textContent"))
        await b.close()
asyncio.run(main())
