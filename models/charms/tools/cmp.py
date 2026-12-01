# Game models (rendered in the browser) vs the sheets (B) at the sheets' angles, same scale: each model shot sits above its drawing.
# Outline overlap (IoU) per view against the drawn outline (flame wisps outside the shell and the fire trail are not part of the acorn's
# outline; the wind ribbons are hidden for the feather's outline test but shown in the colour shots). usage: cmp.py out.png
import asyncio, sys, os, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else V.ME + 'charms_cmp.png'
TP = json.load(open(V.ME + 'out/throw_pose.json'))
ra = V.acorn(); rf = V.feather()
thr = ra[2]['throw'].copy(); thr[:, :1508] = False; thr = V.largest(thr)
gm = rf[2]['gust']; fm = rf[2]['front']
def cen(m): ys, xs = np.nonzero(m); return np.array([xs.mean(), ys.mean()])
g_off = cen(gm) - cen(fm)
# tab, label, yaw, camera distance, pose js, art centre of the model origin, art px/unit, crop w,h, sheet rgb, ref mask, float height, ribbons in colour shot
VW = [('emberAcorn', 'acorn front', 0, 9, '{still:true}', (V.A_CX, V.A_V0), V.AS, 520, 600, ra[0], ra[2]['front'], .55, False),
      ('emberAcorn', 'acorn side', np.pi / 2, 9, '{still:true}', (V.A_SZ, V.A_V0), V.AS, 520, 600, ra[0], ra[2]['side'], .55, False),
      ('emberAcorn', 'acorn throw', 0, 9, '{still:true,tumble:[%f,%f,%f]}' % (TP['rx'], TP['ry'], TP['rz']), tuple(TP['origin_px']), V.AS * TP['scale'], 640, 600, ra[0], thr, .55, False),
      ('galeFeather', 'feather front', 0, 14, '{still:true}', (V.F_CX, V.F_V0), V.FS, 640, 680, rf[0], fm, .75, True),
      ('galeFeather', 'feather side', np.pi / 2, 14, '{still:true}', (V.F_QSIDE_U, V.F_V0), V.FS, 640, 680, rf[0], rf[2]['side'], .75, True),
      ('galeFeather', 'feather gust', 0, 14, "{t:0,act:'gust',at:.3,orbit:0}", (V.F_CX + g_off[0], V.F_V0 + g_off[1]), V.FS, 900, 680, rf[0], gm, .75, True)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 950, 2)
        await pg.click('#resBtn')
        shots = []; tris = {}
        for tab, name, yaw, dist, pose, c, s, cw, ch, img, ref, fy, ribs in VW:
            await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(500)
            tris[tab] = await pg.evaluate("document.getElementById('tri').textContent")
            await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
              d.scene.background.set(0xe3b88c); d.camera.fov=12; d.camera.updateProjectionMatrix();})()""")
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const it=d.cur().userData.item;it.userData.pose={pose};if(it.userData.ribbons)it.userData.ribbons.visible={'true' if ribs else 'false'};const o=d.orbit;o.yaw={yaw};o.pitch=0;o.dist={dist};o.target.set(0,{fy},0);}})()")
            await pg.wait_for_timeout(450)
            f = V.ME + 'out/c_' + name.replace(' ', '_') + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("(()=>{const d=__dbg;d.scene.background.set(0x00ff00);const it=d.cur().userData.item;if(it.userData.ribbons)it.userData.ribbons.visible=false;})()")
            await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3b88c)")
            shots.append(f)
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tris)
        await b.close()
    rows = [[], []]; res = {}
    for i, (tab, name, yaw, dist, pose, c, s, CW, CH, img, ref, fy, ribs) in enumerate(VW):
        im = Image.open(shots[i]).convert('RGB'); mm = Image.open(shots[i].replace('.png', '_m.png')).convert('RGB')
        ppu = im.height / (2 * dist * np.tan(np.radians(6)))
        size = (round(im.width * s / ppu), round(im.height * s / ppu))
        im = im.resize(size, Image.LANCZOS); mm = mm.resize(size, Image.NEAREST)
        cx, cy = im.width / 2, im.height / 2; bx, by = int(cx - CW / 2), int(cy - CH / 2); box = (bx, by, bx + CW, by + CH)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        x0, y0 = int(round(c[0] - CW / 2)), int(round(c[1] - CH / 2))
        rm = np.zeros((CH, CW), bool); ys0, xs0 = max(0, y0), max(0, x0); sg = ref[ys0:y0 + CH, xs0:x0 + CW]; rm[ys0 - y0:ys0 - y0 + sg.shape[0], xs0 - x0:xs0 - x0 + sg.shape[1]] = sg
        best = (0, 0, 0)
        for dx in range(-8, 9, 2):
            for dy in range(-8, 9, 2):
                q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
                if iou > best[0]: best = (iou, dx, dy)
        res[name] = round(float(best[0]), 3)
        shot = Image.fromarray(np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0))
        art = Image.fromarray(img).crop((x0, y0, x0 + CW, y0 + CH))
        col = Image.new('RGB', (CW, CH * 2 + 26), (255, 255, 255)); col.paste(shot, (0, 26)); col.paste(art, (0, CH + 26))
        ImageDraw.Draw(col).text((6, 7), f'{name}: outline overlap {best[0]:.3f}', fill=(0, 0, 0))
        rows[0 if tab == 'emberAcorn' else 1].append(col)
        print(f'{name:14s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}')
    W_ = max(sum(c.width for c in r) for r in rows); H_ = sum(r[0].height for r in rows)
    S = Image.new('RGB', (W_, H_), (255, 255, 255)); y = 0
    for r in rows:
        x = 0
        for c in r: S.paste(c, (x, y)); x += c.width
        y += r[0].height
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
