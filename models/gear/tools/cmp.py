# model (top, live test page) vs the sheets (bottom), each column at its sheet's own scale; prints outline overlap (IoU) per view.
# Sword: front, 3/4, side of blade_a_clover_guard.png. Compass: open and closed drawings of star_compass_a.png.  usage: cmp.py out.png
import asyncio, sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import page, views as V
from playwright.async_api import async_playwright
from PIL import Image
import numpy as np
from scipy import ndimage as ndi
OUT = sys.argv[1]; D = V.D
bf = json.load(open(D + 'out/blade_fit.json')); cf = json.load(open(D + 'out/compass_fit.json'))['a']
FOV, DIST = 6, 24.
SW_LIFT, CP_LIFT = .62, .5
SW_MID = (.72 - .204) / 2
VIEWS = [  # name, gear index, yaw, pitch, target y, sheet, sheet centre (u, v) of the target, sheet px/unit, js setup, crop w, h (sheet px)
    ('sword front', 0, 0., 0., SW_LIFT + SW_MID, 'blade', (V.B_FX, V.B_V0 - SW_MID * V.B_S), V.B_S, '', 300, 760, 0),
    ('sword 3/4', 0, -bf['yaw'], 0., SW_LIFT + SW_MID, 'blade', (bf['cx'], V.B_V0 - SW_MID * V.B_S), V.B_S, '', 300, 760, 0),
    ('sword side', 0, math.pi / 2, 0., SW_LIFT + SW_MID, 'blade', (V.B_SX, V.B_V0 - SW_MID * V.B_S), V.B_S, '', 300, 760, 0),
    ('compass open', 1, 0., cf['open']['pitch'], CP_LIFT, 'ca', (cf['open']['cx'], cf['open']['cy']), cf['open']['S'], 'u.glowOverride=.6;u.lidOverride=%f;' % cf['open']['theta'], 640, 1000, -170),
    ('compass closed', 1, 0., cf['closed']['pitch'], CP_LIFT, 'ca', (cf['closed']['cx'], cf['closed']['cy']), cf['closed']['S'], 'u.lidOverride=0;u.glowOverride=0;', 640, 1000, -170)]
async def main():
    async with async_playwright() as p:
        page.URL = 'http://gear.local/models/gear/test.html?m=gear&g=0'
        b, pg, errs = await page.open_page(p, 900, 950, 2)
        await pg.click('#resBtn')     # full resolution
        shots = []; tri = {}
        for name, gi, yaw, pitch, ty, sheet, c, S, js, cw, ch, oy in VIEWS:
            await pg.evaluate(f"""(()=>{{const d=__dbg; d.gear({gi}); d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; document.getElementById('ref').hidden=true;
              d.scene.fog=null; d.scene.background.set(0xe3bf95); d.camera.fov={FOV}; d.camera.updateProjectionMatrix();
              const h=d.cur(); h.userData.still=true; const m=h.userData.item; m.rotation.y=0; m.position.y={SW_LIFT if gi == 0 else CP_LIFT}; const u=m.userData; u.needleOverride=0; {js}
              const o=d.orbit; o.yaw={yaw}; o.pitch={pitch}; o.dist={DIST}; o.target.set(0,{ty},0);}})()""")
            await pg.wait_for_timeout(700)
            f = D + f'out/c_{len(shots)}.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(300)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); shots.append(f)
            tri[gi] = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tri)
        await b.close()
    cols = []; res = {}
    sheets = {'blade': V.blade_sheet(), 'ca': V.compass_sheet('a')}
    for (name, gi, yaw, pitch, ty, sheet, (cu, cv), S, js, cw, ch, oy), f in zip(VIEWS, shots):
        rgb, fg, _ = sheets[sheet]; ref = Image.fromarray(rgb)
        im = Image.open(f).convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); k = S / ppu
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); cx, cy = im.width / 2, im.height / 2
        box = tuple(int(round(x)) for x in (cx - cw / 2, cy + oy - ch / 2, cx + cw / 2, cy + oy + ch / 2)); top = im.crop(box)
        rbox = tuple(int(round(x)) for x in (cu - cw / 2, cv + oy - ch / 2, cu + cw / 2, cv + oy + ch / 2)); bot = ref.crop(rbox)
        mm = Image.open(f.replace('.png', '_m.png')).convert('RGB'); mm = mm.resize((round(mm.width * k), round(mm.height * k)), Image.NEAREST)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        rm = np.zeros((ch, cw), bool); x0, y0 = rbox[0], rbox[1]; sub = fg[max(0, y0):y0 + ch, max(0, x0):x0 + cw]; rm[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]] = sub
        lab, n = ndi.label(rm)
        if n > 1: rm = lab == (1 + int(np.argmax(ndi.sum(rm, lab, range(1, n + 1)))))
        iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[name] = round(float(iou), 3); print(f'{name:15s} outline overlap (IoU) {iou:.3f}')
        col = Image.new('RGB', (cw, ch * 2), (255, 255, 255)); col.paste(top, (0, 0)); col.paste(bot, (0, ch))
        if ch != 760: col = col.resize((round(cw * 760 / ch), 1520), Image.LANCZOS)
        cols.append(col)
    W = sum(c.width for c in cols); Sx = Image.new('RGB', (W, 1520), (255, 255, 255)); x = 0
    for c in cols: Sx.paste(c, (x, 0)); x += c.width
    Sx.save(OUT); json.dump(res, open(D + 'out/cmp_iou.json', 'w'))
asyncio.run(main())
