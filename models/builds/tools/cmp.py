# Game models (rendered in the browser) vs the drawings at the drawings' own fitted camera angles, same scale: each model shot sits
# above its drawing. Outline overlap (IoU) against the drawn outline (green-screen shot with the additive flames hidden). The fence is
# shown at the drawn post spacing (its game default spreads the posts to 1.6, the rails stretch); the torch is scored below the flames
# (picture y >= 836, the brazier rim) since the flames are light; the windmill's sails are set to the turn closest to the drawn X. The game
# windmill is 4x its fitted size: its camera is moved 4x further and its px per unit divided by 4, so it lines up with the drawing.
# usage: cmp.py out.png
import asyncio, sys, os, json, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V, page as PG
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else V.ME + 'builds_cmp.png'
rgb, M, bg = V.masks(); cams = json.load(open(V.ME + 'out/cams.json')); rig = json.load(open(V.ME + 'out/rig.json'))
yy = np.arange(rgb.shape[0])[:, None]; tref = M['torch'] & (yy >= 836)
R = rig['mill']; dang = float(np.mean(np.array(R['drawnAng']) - np.array(R['gameAng'])))
span = rig['fence']['span']
# index in BUILDS_LIST, label, camera key, target y, crop w,h, ref mask, pose js, row cut (picture y below which the score counts)
MS = json.loads(json.load(open(V.ME + 'builds.tex.json'))['builds_rig'])['mill']['scale']   # the game windmill is MS x its fitted size
DIST = {'mill': 100 * MS}
CAM = {k: dict(c, s=c['s'] / MS) if k == 'mill' else c for k, c in cams.items()}   # px per game unit
VW = [(0, 'fence', 'fence', .6, 320, 240, M['fence'], f"{{span:{span}}}", None),
      (1, 'signpost', 'sign', .85, 250, 300, M['sign'], "{}", None),
      (2, 'bounce mushroom', 'mush', .55, 320, 280, M['mush'], "{}", None),
      (3, 'torch', 'torch', 1.0, 200, 500, tref, "{t:0,still:true}", 836),
      (4, 'windmill', 'mill', 3.0 * MS, 430, 570, M['mill'], f"{{t:0,still:true,sail:{-dang}}}", None)]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 520, 950, 2)
        await pg.click('#resBtn'); shots = []; tris = {}
        for i, name, ck, ty, cw, ch, ref, pose, cut in VW:
            cam = CAM[ck]
            await pg.evaluate(f"(()=>{{const d=__dbg; d.MODELS.group9.pick={i}; d.setMode('group9');}})()"); await pg.wait_for_timeout(500)
            tris[name] = await pg.evaluate("document.getElementById('tri').textContent")
            await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; d.scene.fog=null;
              d.scene.background.set(0xe3b88c); d.camera.fov=4; d.camera.far=3000; d.camera.updateProjectionMatrix();})()""")
            await pg.evaluate(f"""(()=>{{const d=__dbg;d.scene.fog=null;const it=d.cur().children[0];it.position.set(0,0,0);const P={pose};it.userData.pose=P;
              if(P.span)it.userData.setSpan(P.span);const o=d.orbit;o.yaw={cam['th']};o.pitch={cam['ph']};o.dist={DIST.get(ck, 36)};o.target.set(0,{ty},0);}})()""")
            await pg.wait_for_timeout(450)
            f = V.ME + 'out/c_' + name.replace(' ', '_') + '.png'; await pg.locator('#view').screenshot(path=f)
            await pg.evaluate("(()=>{const d=__dbg;d.scene.background.set(0x00ff00);d.cur().traverse(o=>{if(o.isMesh&&o.material.blending===2)o.userData._v=o.visible,o.visible=false;});})()")
            await pg.wait_for_timeout(300); await pg.locator('#view').screenshot(path=f.replace('.png', '_m.png'))
            await pg.evaluate("(()=>{const d=__dbg;d.scene.background.set(0xe3b88c);d.cur().traverse(o=>{if(o.isMesh&&o.userData._v!==undefined){o.visible=o.userData._v;delete o.userData._v;}});})()")
            shots.append(f)
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e], '|', tris)
        await b.close()
    cols = []; res = {}
    for k, (i, name, ck, ty, CW, CH, ref, pose, cut) in enumerate(VW):
        cam = CAM[ck]; im = Image.open(shots[k]).convert('RGB'); ppu = im.height / (2 * DIST.get(ck, 36) * np.tan(np.radians(2)))
        size = (round(im.width * cam['s'] / ppu), round(im.height * cam['s'] / ppu)); im = im.resize(size, Image.LANCZOS)
        cx, cy = im.width / 2, im.height / 2; bx, by = int(cx - CW / 2), int(cy - CH / 2); box = (bx, by, bx + CW, by + CH)
        prj = V.make_proj(cam); u, v, _ = prj(np.array([[0, ty, 0.]])); c = (float(u[0]), float(v[0]))
        x0, y0 = int(round(c[0] - CW / 2)), int(round(c[1] - CH / 2)); best = (0, 0, 0)
        mm = Image.open(shots[k].replace('.png', '_m.png')).convert('RGB').resize(size, Image.NEAREST)
        a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
        rm = np.zeros((CH, CW), bool); ys0, xs0 = max(0, y0), max(0, x0); sg = ref[ys0:y0 + CH, xs0:x0 + CW]; rm[ys0 - y0:ys0 - y0 + sg.shape[0], xs0 - x0:xs0 - x0 + sg.shape[1]] = sg
        for dx in range(-6, 7, 2):
            for dy in range(-6, 7, 2):
                q = np.roll(np.roll(mod, dx, 1), dy, 0)
                if cut: q = q.copy(); q[:max(0, cut - y0)] = False
                iou = (q & rm).sum() / max(1, (q | rm).sum())
                if iou > best[0]: best = (iou, dx, dy)
        res[name] = round(float(best[0]), 3)
        shot = Image.fromarray(np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0))
        art = Image.new('RGB', (CW, CH), (227, 184, 140)); art.paste(Image.fromarray(rgb).crop((max(0, x0), max(0, y0), x0 + CW, y0 + CH)), (max(0, -x0), max(0, -y0)))
        col = Image.new('RGB', (CW, CH * 2 + 26), (255, 255, 255)); col.paste(shot, (0, 26)); col.paste(art, (0, CH + 26))
        ImageDraw.Draw(col).text((6, 7), f'{name}: overlap {best[0]:.3f}', fill=(0, 0, 0))
        cols.append(col); print(f'{name:16s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}')
    W_ = sum(c.width for c in cols); H_ = max(c.height for c in cols); S = Image.new('RGB', (W_, H_), (255, 255, 255)); x = 0
    for c in cols: S.paste(c, (x, 0)); x += c.width
    S.save(OUT); json.dump(res, open(V.ME + 'out/iou_game.json', 'w'))
asyncio.run(main())
