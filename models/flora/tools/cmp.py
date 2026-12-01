# Game models (rendered in the browser) vs the drawings at the drawing's camera (orbit yaw 0 = front, pitch 12 degrees, near-orthographic),
# same scale: each model shot sits above its drawing. Outline overlap (IoU) against the drawn outline (best of small shifts).
# A second row shows each prop from the game's own kind of camera (three-quarter, from higher up) and from the back, where the drawing
# gives no view (painted from the same drawing seen through the object).  usage: cmp.py out.png
import asyncio, sys, os, json, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else V.ME + 'flora_cmp.png'
TABS = {'oak': 'floraOak', 'birch': 'floraBirch', 'pine': 'floraPine', 'boulder': 'floraBoulder', 'rock': 'floraRock', 'bush': 'floraBush'}
FOV = 6.0
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 700, 2)
        shots = {}; tris = {}
        for name in V.NAMES:
            cu, v0, S = V.GEO[name]; x0, y0, x1, y1 = V.OBJ[name]['box']; H = V.HEIGHT[name]
            E = max(y1 - y0, (x1 - x0) / .74) / S * 1.12; dist = E / 2 / np.tan(np.radians(FOV / 2))
            # aim at the middle of the drawing's box: its centre's model point on the axis plane
            vc = (y0 + y1) / 2; ty = (v0 - vc) / S / V.CP; uc = (x0 + x1) / 2; tx = (uc - cu) / S
            await pg.evaluate(f"__dbg.setMode('{TABS[name]}')"); await pg.wait_for_timeout(500)
            tris[name] = await pg.evaluate("document.getElementById('tri').textContent")
            await pg.evaluate(f"""(()=>{{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
              d.scene.background.set(0xe3b88c); d.camera.fov={FOV}; d.camera.updateProjectionMatrix(); d.cur().userData.pose={{t:0}};
              const o=d.orbit; o.yaw=0; o.pitch={float(V.PITCH)}; o.dist={dist}; o.target.set({tx},{ty},0);}})()""")
            await pg.wait_for_timeout(400)
            f = V.ME + 'out/c_' + name + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png'))
            extra = []
            for k, (yaw, pit) in enumerate(((.7, .62), (np.pi, float(V.PITCH)))):
                await pg.evaluate(f"""(()=>{{const d=__dbg; d.scene.background.set(0xe3b88c); d.camera.fov=30; d.camera.updateProjectionMatrix(); const o=d.orbit; o.yaw={yaw}; o.pitch={pit}; o.dist={max(H, (x1 - x0) / S) * 3.0}; o.target.set(0,{H * .46},0);}})()""")
                await pg.wait_for_timeout(300); fx = V.ME + f'out/c_{name}_x{k}.png'; await pg.locator('#view').screenshot(path=fx); extra.append(fx)
            shots[name] = (f, dist, extra)
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tris)
        await b.close()
    rgb = V.sheet()[0]; cols = []; res = {}
    for name in V.NAMES:
        f, dist, extra = shots[name]; cu, v0, S = V.GEO[name]; x0, y0, x1, y1 = V.OBJ[name]['box']; CW, CH = x1 - x0, y1 - y0
        im = Image.open(f).convert('RGB'); mm = Image.open(f.replace('.png', '_m.png')).convert('RGB')
        ppu = im.height / (2 * dist * np.tan(np.radians(FOV / 2)))
        size = (round(im.width * S / ppu), round(im.height * S / ppu)); im = im.resize(size, Image.LANCZOS); mm = mm.resize(size, Image.NEAREST)
        cx, cy = im.width / 2, im.height / 2; bx, by = int(round(cx - CW / 2)), int(round(cy - CH / 2)); box = (bx, by, bx + CW, by + CH)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        ref = V.obj(name)[1][y0:y1, x0:x1]
        best = (0, 0, 0)
        for dx in range(-8, 9, 1):
            for dy in range(-8, 9, 1):
                q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & ref).sum() / max(1, (q | ref).sum())
                if iou > best[0]: best = (iou, dx, dy)
        res[name] = dict(iou=round(float(best[0]), 3), shift=best[1:])
        shot = Image.fromarray(np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0)); art = Image.fromarray(rgb[y0:y1, x0:x1])
        ex = []
        for fx in extra:
            e = Image.open(fx).convert('RGB'); w, h = e.size; e = e.crop((int(w * .1), int(h * .05), int(w * .9), int(h * .95))); e.thumbnail((CW, CH * 1.2)); ex.append(e)
        col = Image.new('RGB', (max(CW, 10), CH * 2 + 26 + sum(e.height + 18 for e in ex)), (255, 255, 255)); col.paste(shot, (0, 26)); col.paste(art, (0, CH + 26))
        d = ImageDraw.Draw(col); d.text((4, 2), f'{name}: {tris[name]}', fill=(0, 0, 0)); d.text((4, 13), f'outline overlap {best[0]:.3f}', fill=(0, 0, 0))
        yy = CH * 2 + 26
        for e, lab in zip(ex, ('game-style 3/4 view', 'back (unseen in the art)')):
            d.text((4, yy + 3), lab, fill=(0, 0, 0)); col.paste(e, ((CW - e.width) // 2, yy + 16)); yy += e.height + 18
        cols.append(col)
        print(f'{name:8s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}')
    W_ = sum(c.width + 6 for c in cols); H_ = max(c.height for c in cols); Sx = Image.new('RGB', (W_, H_), (255, 255, 255)); x = 0
    for c in cols: Sx.paste(c, (x, 0)); x += c.width + 6
    Sx.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
