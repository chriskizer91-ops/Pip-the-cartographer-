# Game model (top row, rendered in the browser, bind pose) vs the turnaround (bottom row), same scale, at the sheet's five angles plus
# the curled ball; prints outline overlap (IoU) per view against the full drawing (thorns included). usage: cmp.py out.png
import asyncio, sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1]; FOV, DIST, TY = 12, 18, .75
VW = [(k, G.ALLV[k]) for k in ('front', 'q1', 'side', 'q3', 'back')] + [('ball', G.ALLV['ball'])]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p)
        await pg.evaluate("__dbg.setMode('hog')"); await pg.wait_for_timeout(500)
        await pg.click('#resBtn')
        await pg.evaluate(f"""(()=>{{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
          d.scene.background.set(0xe3b88c); d.camera.fov={FOV}; d.camera.updateProjectionMatrix();}})()""")
        shots = []
        for name, vw in VW:
            ty = TY if name != 'ball' else float(G.BALL_C[1]); pose = "{rest:true,c:1,spin:0}" if name == 'ball' else "{rest:true,c:0}"
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;d.cur().userData.pose={pose};const o=d.orbit;o.yaw={vw['yaw']};o.pitch=0;o.dist={DIST};o.target.set(0,{ty},0);}})()")
            await pg.wait_for_timeout(500)
            f = V.ME + 'out/c_' + name + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(200)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3b88c)")
            shots.append(f)
        tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', errs, '|', tri)
        await b.close()
    rgb, fg, _ = V.sheet(); ref = Image.fromarray(rgb); CW, CH = 380, 400
    S = Image.new('RGB', (CW * 6, CH * 2), (255, 255, 255)); res = {}
    for i, (name, vw) in enumerate(VW):
        im = Image.open(shots[i]).convert('RGB'); mm = Image.open(shots[i].replace('.png', '_m.png')).convert('RGB')
        ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); ky = V.S * vw['k'] / ppu; kx = ky * vw['sx']
        size = (round(im.width * kx), round(im.height * ky)); im = im.resize(size, Image.LANCZOS); mm = mm.resize(size, Image.NEAREST)
        cx, cy = im.width // 2, im.height // 2; box = (cx - CW // 2, cy - CH // 2, cx + CW // 2, cy + CH // 2)
        ty = TY if name != 'ball' else float(G.BALL_C[1])
        u0, v0, _ = G.project(np.array([[0, ty, 0]], np.float32), vw); rx, ry = int(round(float(u0[0]))), int(round(float(v0[0])))
        rbox = (rx - CW // 2, ry - CH // 2, rx + CW // 2, ry + CH // 2)
        S.paste(im.crop(box), (i * CW, 0)); S.paste(ref.crop(rbox), (i * CW, CH))
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        refm = V.ball_mask(fg) if name == 'ball' else V.view_mask(fg, i)
        if name == 'ball': refm[793:] = False          # the ball's contact shadow
        rm = np.zeros((CH, CW), bool); y0, x0 = rbox[1], rbox[0]; sub = refm[max(0, y0):y0 + CH, max(0, x0):x0 + CW]
        rm[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]] = sub
        if name == 'ball': mod[ry - y0 + int(.62 * V.S):] &= rm[ry - y0 + int(.62 * V.S):]
        iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[name] = round(float(iou), 3)
        print(f'{name:6s} outline overlap (IoU) {iou:.3f}')
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
