# Game model (top row, rendered in the browser from the test page, bind pose) vs the sheet (bottom row), same scale, at the sheet's two
# camera angles; prints outline overlap (IoU) per view against the drawing. usage: cmp.py out.png
import asyncio, sys, os, json, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1]; FOV, DIST, TY = 9, 64, 4.0
VW = [('q', G.views('body')[0]), ('side', G.views('body')[2])]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 1100, 1150, 1)
        await pg.evaluate("__dbg.setMode('root')"); await pg.wait_for_timeout(600)
        await pg.click('#resBtn')
        await pg.evaluate(f"""(()=>{{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
          d.scene.background.set(0xe3b88c); d.camera.fov={FOV}; d.camera.far=500; d.camera.updateProjectionMatrix();}})()""")
        shots = []
        for name, vw in VW:
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;d.cur().userData.pose={{rest:true}};const o=d.orbit;o.yaw={vw['yaw']};o.pitch={vw['pitch']};o.dist={DIST};o.target.set(0,{TY},0);}})()")
            await pg.wait_for_timeout(600)
            f = V.ME + 'out/c_' + name + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3b88c)")
            shots.append(f)
        tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', errs, '|', tri)
        await b.close()
    rgb, fg, _ = V.sheet(); ref = Image.fromarray(rgb); CW, CH = 980, 880
    S = Image.new('RGB', (CW * 2, CH * 2), (255, 255, 255)); res = {}
    for i, (name, vw) in enumerate(VW):
        im = Image.open(shots[i]).convert('RGB'); mm = Image.open(shots[i].replace('.png', '_m.png')).convert('RGB')
        ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); k = V.S / ppu
        size = (round(im.width * k), round(im.height * k)); im = im.resize(size, Image.LANCZOS); mm = mm.resize(size, Image.NEAREST)
        cx, cy = im.width // 2, im.height // 2; box = (cx - CW // 2, cy - CH // 2, cx + CW // 2, cy + CH // 2)
        u0, v0, _ = G.project(np.array([[0, TY, 0]], np.float32), vw); rx, ry = int(round(float(u0[0]))), int(round(float(v0[0])))
        rbox = (rx - CW // 2, ry - CH // 2, rx + CW // 2, ry + CH // 2)
        S.paste(im.crop(box), (i * CW, 0)); S.paste(ref.crop(rbox), (i * CW, CH))
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        refm = fg & V.region(name, fg.shape)
        rm = np.zeros((CH, CW), bool); y0, x0 = rbox[1], rbox[0]; sub = refm[max(0, y0):y0 + CH, max(0, x0):x0 + CW]
        rm[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]] = sub
        cut = np.zeros_like(rm); cut[:, :] = True
        if name == 'q': cut[:, (V.SPLIT - x0):] = False          # the other drawing starts here
        else: cut[:, :max(0, V.SPLIT - x0)] = False
        mod &= cut; rm &= cut
        iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[name] = round(float(iou), 3)
        print(f'{name:5s} outline overlap (IoU) {iou:.3f}')
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
