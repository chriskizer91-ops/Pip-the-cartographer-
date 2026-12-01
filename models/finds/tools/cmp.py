# Game models (rendered in the browser) vs the drawings at the drawings' own camera angles, same scale: each model shot sits above its
# drawing. Outline overlap (IoU) per view against the drawn outline (green-screen shot with the light effects hidden). The chest is shown
# closed, half open and open (with its light burst in the colour shot); the pedestal with the Ember Acorn on its item spot (hidden for the
# outline); the sparkle ring is pure light (no outline score). usage: cmp.py out.png
import asyncio, sys, os, json, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else V.ME + 'finds_cmp.png'
rgb, M, C, bg = V.masks(); cams = json.load(open(V.ME + 'out/cams_game.json')); rig = json.load(open(V.ME + 'out/rig.json'))
pal = json.load(open(V.ME + 'out/palettes.json'))
ring_cam = dict(th=cams['boulder']['th'], ph=np.radians(pal['ringPitch']), s=pal['ring']['outer'] / .5, u0=pal['ring']['cx'], v0=pal['ring']['cy'] + .01 * pal['ring']['outer'] / .5)
# tab, label, camera, target y, crop w,h, ref mask (None = no score), colour pose js, outline pose js
VW = [('treasureChest', 'chest closed', cams['chest'], .38, 420, 330, M['chest'], "{ang:0,light:0,t:0}", "{ang:0,light:0,t:0}"),
      ('treasureChest', 'chest half open', cams['chestMid'], .45, 420, 360, M['chestMid'], f"{{ang:{cams['chestMid']['ang']},light:0,t:0}}", f"{{ang:{cams['chestMid']['ang']},light:0,t:0}}"),
      ('treasureChest', 'chest open (burst)', cams['chestOpen'], .55, 440, 440, M['chestOpen'], f"{{ang:{cams['chestOpen']['ang']},light:1.1,t:0}}", f"{{ang:{cams['chestOpen']['ang']},light:0,t:0}}"),
      ('pedestal', 'pedestal', cams['ped'], .62, 380, 470, M['ped'], "{t:0,spin:-.4}", "{t:0,spin:0}"),
      ('sparkleRing', 'sparkle ring', ring_cam, .3, 400, 320, None, "{t:0,still:true}", None),
      ('crackedBoulder', 'boulder', cams['boulder'], .6, 470, 390, M['boulder'], "{t:0,still:true}", "{t:0,still:true}")]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 950, 2)
        await pg.click('#resBtn')
        shots = []; tris = {}
        for tab, name, cam, ty, cw, ch, ref, pose, mpose in VW:
            await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(500)
            tris[tab] = await pg.evaluate("document.getElementById('tri').textContent")
            await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
              d.scene.background.set(0xe3b88c); d.camera.fov=12; d.camera.updateProjectionMatrix();})()""")
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const it=d.cur();it.userData.pose={pose};const o=d.orbit;o.yaw={cam['th']};o.pitch={cam['ph']};o.dist=9;o.target.set(0,{ty},0);if(it.userData.acorn)it.userData.acorn.visible=true;}})()")
            await pg.wait_for_timeout(450)
            f = V.ME + 'out/c_' + name.split(' (')[0].replace(' ', '_') + '.png'; await pg.locator('#view').screenshot(path=f)
            if mpose:
                await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.background.set(0x00ff00);const it=d.cur();it.userData.pose={mpose};if(it.userData.acorn)it.userData.acorn.visible=false;it.traverse(o=>{{if(o.isMesh&&o.material.blending===2)o.userData._v=o.visible,o.visible=false;}});}})()")
                await pg.wait_for_timeout(300)
                await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png'))
                await pg.evaluate("(()=>{const d=__dbg;d.scene.background.set(0xe3b88c);d.cur().traverse(o=>{if(o.isMesh&&o.userData._v!==undefined){o.visible=o.userData._v;delete o.userData._v;}});})()")
            shots.append(f)
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tris)
        await b.close()
    cols = []; res = {}
    for i, (tab, name, cam, ty, CW, CH, ref, pose, mpose) in enumerate(VW):
        im = Image.open(shots[i]).convert('RGB'); ppu = im.height / (2 * 9 * np.tan(np.radians(6)))
        size = (round(im.width * cam['s'] / ppu), round(im.height * cam['s'] / ppu)); im = im.resize(size, Image.LANCZOS)
        cx, cy = im.width / 2, im.height / 2; bx, by = int(cx - CW / 2), int(cy - CH / 2); box = (bx, by, bx + CW, by + CH)
        prj = V.make_proj(cam); u, v, _ = prj(np.array([[0, ty, 0.]])); c = (float(u[0]), float(v[0]))
        x0, y0 = int(round(c[0] - CW / 2)), int(round(c[1] - CH / 2)); best = (0, 0, 0)
        if ref is not None:
            mm = Image.open(shots[i].replace('.png', '_m.png')).convert('RGB').resize(size, Image.NEAREST)
            a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
            rm = np.zeros((CH, CW), bool); ys0, xs0 = max(0, y0), max(0, x0); sg = ref[ys0:y0 + CH, xs0:x0 + CW]; rm[ys0 - y0:ys0 - y0 + sg.shape[0], xs0 - x0:xs0 - x0 + sg.shape[1]] = sg
            for dx in range(-6, 7, 2):
                for dy in range(-6, 7, 2):
                    q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
                    if iou > best[0]: best = (iou, dx, dy)
            res[name] = round(float(best[0]), 3)
        shot = Image.fromarray(np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0))
        art = Image.new('RGB', (CW, CH), (227, 184, 140)); art.paste(Image.fromarray(rgb).crop((max(0, x0), max(0, y0), x0 + CW, y0 + CH)), (max(0, -x0), max(0, -y0)))
        col = Image.new('RGB', (CW, CH * 2 + 26), (255, 255, 255)); col.paste(shot, (0, 26)); col.paste(art, (0, CH + 26))
        ImageDraw.Draw(col).text((6, 7), f'{name}: outline overlap {best[0]:.3f}' if ref is not None else f'{name}: light only (no outline score)', fill=(0, 0, 0))
        cols.append(col); print(f'{name:20s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}' if ref is not None else f'{name:20s} (light only)')
    rows = [cols[:3], cols[3:]]
    W_ = max(sum(c.width for c in r) for r in rows); H_ = sum(max(c.height for c in r) for r in rows)
    S = Image.new('RGB', (W_, H_), (255, 255, 255)); y = 0
    for r in rows:
        x = 0
        for c in r: S.paste(c, (x, y)); x += c.width
        y += max(c.height for c in r)
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
