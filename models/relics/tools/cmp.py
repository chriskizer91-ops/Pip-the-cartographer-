# Game models (rendered in the browser) vs the sheets at the sheets' angles, same scale: each model shot sits above its drawing.
# Outline overlap (IoU) per view against the drawn outline. The lantern's glass is made opaque for the outline shots (the green screen
# would show through it); its third view has the ground ring on (colour shot) and is compared with the lantern of the glow drawing.
# The shield's arm loop sticks out behind it in the side view (the side drawing leaves it out). usage: cmp.py out.png
import asyncio, sys, os, json, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else V.ME + 'relics_cmp.png'
rl = V.lantern(); rs = V.shield(); GDX = V._c['gdx']; rig = json.load(open(V.ME + 'out/rig.json')); org = rig['shield']['origin']
LY = .702; LM = -.35         # lantern stands with its origin (handle top) at y .702; the camera aims at its middle (origin - .35)
SY = .55
lt = f"0,{LY + LM},0"; st = f"{-org[0]},{SY - org[1]},{-org[2]}"
lc = (V.L_CX, V.L_V0 - LM * V.LS)
# tab, label, yaw, camera distance, target, art centre of the target, art px/unit, crop w,h, sheet rgb, ref mask, ring, pitch
# (the glow drawing shows the ground circle as an ellipse about 0.2 as deep as it is wide: that view is shot from 0.18 rad above)
VW = [('glowcapLantern', 'lantern front', 0, 9, lt, lc, V.LS, 470, 700, rl[0], rl[2]['front'], False, 0),
      ('glowcapLantern', 'lantern side', np.pi / 2, 9, lt, (V.L_SZ, lc[1]), V.LS, 470, 700, rl[0], rl[2]['side'], False, 0),
      ('glowcapLantern', 'lantern glow', 0, 9, lt, (V.L_CX + GDX, lc[1]), V.LS, 700, 700, rl[0], rl[2]['glow'], True, .18),
      ('thistleShield', 'shield front', 0, 9, st, V.S_FC, V.SS, 700, 680, rs[0], rs[2]['front'], False, 0),
      ('thistleShield', 'shield side', np.pi / 2, 9, st, (V.GEO['side_u0'], V.S_FC[1]), V.SS, 420, 680, rs[0], rs[2]['side'], False, 0),
      ('thistleShield', 'shield back', np.pi, 9, st, V.S_BC, V.SS, 700, 680, rs[0], rs[2]['back'], False, 0)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 950, 2)
        await pg.click('#resBtn')
        shots = []; tris = {}
        for tab, name, yaw, dist, tgt, c, s, cw, ch, img, ref, ring, pit in VW:
            await pg.evaluate(f"document.querySelector('#tabs [data-m={tab}]').click()"); await pg.wait_for_timeout(500)
            tris[tab] = await pg.evaluate("document.getElementById('tri').textContent")
            await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
              d.scene.background.set(0xe3b88c); d.camera.fov=12; d.camera.updateProjectionMatrix();})()""")
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const it=d.cur().userData.item;it.userData.pose={{still:true}};if(it.userData.ring)it.userData.showRing({'true' if ring else 'false'});const o=d.orbit;o.yaw={yaw};o.pitch={pit};o.dist={dist};o.target.set({tgt});}})()")
            await pg.wait_for_timeout(450)
            f = V.ME + 'out/c_' + name.replace(' ', '_') + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("(()=>{const d=__dbg;d.scene.background.set(0x00ff00);const it=d.cur().userData.item;if(it.userData.ring){it.userData.showRing(false);it.userData.glassMat.opacity=1;it.userData.glassMat.userData.keep=1;}})()")
            await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3b88c)")
            shots.append(f)
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tris)
        await b.close()
    rows = [[], []]; res = {}
    for i, (tab, name, yaw, dist, tgt, c, s, CW, CH, img, ref, ring, pit) in enumerate(VW):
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
        art = Image.new('RGB', (CW, CH), (227, 184, 140)); art.paste(Image.fromarray(img).crop((max(0, x0), max(0, y0), x0 + CW, y0 + CH)), (max(0, -x0), max(0, -y0)))
        col = Image.new('RGB', (CW, CH * 2 + 26), (255, 255, 255)); col.paste(shot, (0, 26)); col.paste(art, (0, CH + 26))
        ImageDraw.Draw(col).text((6, 7), f'{name}: outline overlap {best[0]:.3f}', fill=(0, 0, 0))
        rows[0 if tab == 'glowcapLantern' else 1].append(col)
        print(f'{name:14s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}')
    W_ = max(sum(c.width for c in r) for r in rows); H_ = sum(r[0].height for r in rows)
    S = Image.new('RGB', (W_, H_), (255, 255, 255)); y = 0
    for r in rows:
        x = 0
        for c in r: S.paste(c, (x, y)); x += c.width
        y += r[0].height
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
