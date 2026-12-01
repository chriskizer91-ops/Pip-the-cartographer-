# model (top, live page, bind pose) vs the turnaround (bottom), same scale, at the five sheet angles; prints outline overlap (IoU) per view.
# usage: cmp.py out.png
import asyncio, sys, json, math
from playwright.async_api import async_playwright
from PIL import Image
import numpy as np
sys.path.insert(0, '/home/claude/work/models/mosslug/tools'); import views as V
from scipy import ndimage as ndi
OUT = sys.argv[1]; D = V.D
fits = json.load(open(D + 'out/paint.json'))['fits']
YAWS = [0, fits['1'][0], math.pi / 2, fits['3'][0], fits['4'][0]]; REFX = [V.FCX, fits['1'][1], V.SCZ, fits['3'][1], fits['4'][1]]
FOV, DIST, TY = 12, 18, 1.2
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 900, 'height': 950}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('http://localhost:8765/models/mosslug/test.html?m=mosslug'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        await pg.evaluate(f"""(()=>{{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; document.getElementById('ref').hidden=true;
          d.scene.background.set(0xe3bf95); d.camera.fov={FOV}; d.camera.updateProjectionMatrix(); d.cur().userData.bindPose=true;}})()""")
        shots = []
        for yaw in YAWS:
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const o=d.orbit;o.yaw={yaw};o.pitch=0.0;o.dist={DIST};o.target.set(0,{TY},0);}})()")
            await pg.wait_for_timeout(600)
            f = D + f'out/c_{yaw:.2f}.png'; await pg.locator('#view').screenshot(path=f); shots.append(f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3bf95)")
        tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', errs, '|', tri)
        await b.close()
    rgb, fg, _ = V.sheet('a'); ref = Image.fromarray(rgb); names = ['front', '3/4 front', 'side', '3/4 back', 'back']   # (PIL pads crops outside the sheet with black)
    CW, CH = 520, 500; S = Image.new('RGB', (CW * 5, CH * 2), (255, 255, 255)); res = {}
    cy_ref = V.GY - TY * V.S
    for i, f in enumerate(shots):
        im = Image.open(f).convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2)))
        k = V.S / ppu; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        cx, cy = im.width // 2, im.height // 2
        box = (cx - CW // 2, cy - CH // 2, cx + CW // 2, cy + CH // 2); S.paste(im.crop(box), (i * CW, 0))
        rx, ry = int(round(REFX[i])), int(round(cy_ref)); rbox = (rx - CW // 2, ry - CH // 2, rx + CW // 2, ry + CH // 2)
        S.paste(ref.crop(rbox), (i * CW, CH))
        mm = Image.open(f.replace('.png', '_m.png')).convert('RGB'); mm = mm.resize((round(mm.width * k), round(mm.height * k)), Image.NEAREST)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        rm = np.zeros((CH, CW), bool); y0, x0 = rbox[1], rbox[0]; sub = fg[max(0, y0):y0 + CH, max(0, x0):x0 + CW]; rm[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]] = sub
        lab, n = ndi.label(rm)
        if n > 1: rm = lab == (1 + int(np.argmax(ndi.sum(rm, lab, range(1, n + 1)))))
        iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[names[i]] = round(float(iou), 3)
        print(f'{names[i]:10s} outline overlap (IoU) {iou:.3f}')
    S.save(OUT); json.dump(res, open(D + 'out/cmp_iou.json', 'w'))
asyncio.run(main())
