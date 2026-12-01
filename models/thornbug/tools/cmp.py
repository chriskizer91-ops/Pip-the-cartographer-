# Game model (top row, rendered in the browser) vs the turnaround (bottom row) at the sheet's four angles, same scale; outline IoU per view.
# usage: cmp.py out.png
import asyncio, sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1]
TY = .95
# name, yaw, pitch, art centre (u, v) of model point (0, TY, 0), art px per unit (x, y on screen), search shift
VW = [('front', 0, 0, (V.F_CX, V.F_G - TY * V.SF), (V.SF, V.SF), 6),
      ('3/4 front', .62, 0, (V.Q_CX, V.Q_G - TY * V.SF), (V.SF, V.SF), 30),
      ('side', np.pi / 2, 0, (V.S_CZ, V.S_G - TY * V.SS), (V.SS, V.SS), 6),
      None]   # top: filled in below (the top view's x and z scales differ)
import json
P = json.load(open(V.ME + 'out/profiles.json')); ZB0, ZF0 = min(P['side']['zb']), max(P['side']['zf']); XW0 = max(P['front']['xw'])
TZS = (V.T_V1 - V.T_V0) / (ZF0 - ZB0); VW[3] = ('top', 0, 1.553, (V.T_CX, V.T_V0 + (0 - ZB0) * TZS), (V.T_HW / XW0, TZS), 6)
CW, CH = 640, 500
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p)
        await pg.click('#resBtn')
        await pg.evaluate("document.querySelector('#tabs [data-m=bug2]').click()"); await pg.wait_for_timeout(600)
        await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
          d.scene.background.set(0xe3b88c); d.camera.fov=12; d.camera.updateProjectionMatrix(); d.cur().userData.pose={walk:0,blend:0,rest:true};})()""")
        shots = []
        for name, yaw, pitch, c, s, sh in VW:
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const o=d.orbit;o.yaw={yaw};o.pitch={pitch};o.dist=18;o.target.set(0,{TY},0);}})()")
            await pg.wait_for_timeout(500)
            f = V.ME + 'out/c_' + name.replace('/', '').replace(' ', '')[:5] + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(200)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3b88c)")
            shots.append(f)
        tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', errs, '|', tri)
        await b.close()
    rgb, fg, _, _ = V.sheet(); ref = Image.fromarray(rgb)
    S = Image.new('RGB', (CW * 4, CH * 2), (255, 255, 255)); res = {}
    for i, (name, yaw, pitch, c, s, sh) in enumerate(VW):
        im = Image.open(shots[i]).convert('RGB'); mm = Image.open(shots[i].replace('.png', '_m.png')).convert('RGB')
        ppu = im.height / (2 * 18 * np.tan(np.radians(6)))
        size = (round(im.width * s[0] / ppu), round(im.height * s[1] / ppu))
        im = im.resize(size, Image.LANCZOS); mm = mm.resize(size, Image.NEAREST)
        cx, cy = im.width / 2, im.height / 2
        bx, by = int(cx - CW / 2), int(cy - CH / 2); box = (bx, by, bx + CW, by + CH)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        x0, y0 = int(c[0] - CW / 2), int(c[1] - CH / 2)
        rm = np.zeros((CH, CW), bool); ys0, xs0 = max(0, y0), max(0, x0); seg = fg[ys0:y0 + CH, xs0:x0 + CW]; rm[ys0 - y0:ys0 - y0 + seg.shape[0], xs0 - x0:xs0 - x0 + seg.shape[1]] = seg
        lab, n = ndi.label(rm)
        if n > 1: rm = lab == (1 + int(np.argmax(ndi.sum(rm, lab, range(1, n + 1)))))
        best = (0, 0, 0)
        for dx in range(-sh, sh + 1, 2):
            for dy in range(-sh, sh + 1, 2):
                q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
                if iou > best[0]: best = (iou, dx, dy)
        res[name] = round(float(best[0]), 3)
        shifted = Image.fromarray(np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0))
        S.paste(shifted, (i * CW, 0)); S.paste(ref.crop((x0, y0, x0 + CW, y0 + CH)), (i * CW, CH))
        print(f'{name:10s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}')
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
