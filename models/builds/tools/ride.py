# Proof for Windmill Rise: the game's own Pip (makePip from src/app.js, on the builds test page) standing on sail 0's board at three
# sail turns (pointing down, at the rising right-hand side, pointing up) and on the cap balcony. Pip's feet go where the level would put
# them: the highest point of the board in the world at that turn (the board's top face down / up, its top edge at the side), the
# balcony floor y. -> windmill_ride.png
import asyncio, sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/builds/'
a0 = -math.pi / 4      # sail 0's angle on the hub (gameAng[0])
SH = [('sail pointing down (board ~1.0 m above the balcony)', a0 + math.pi, 'board'), ('sail at the rising side (board on edge)', a0 - math.pi / 2, 'board'),
      ('sail pointing up (near the cap)', a0, 'board'), ('on the cap balcony', a0 + .3, 'balc')]
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 600, 760, 1)
        await pg.evaluate("(()=>{const d=__dbg; d.MODELS.group9.pick=4; d.setMode('group9');})()"); await pg.wait_for_timeout(800)
        tiles = []; info = []
        for label, s, where in SH:
            r = await pg.evaluate("""([s, where]) => { const d = __dbg, T = d.THREE, g = d.cur(), it = g.children[0]; it.position.set(0, 0, 0);
              it.userData.pose = { t: 0, still: true, sail: s }; it.userData.anim(it, 0, false, 0); it.updateMatrixWorld(true);
              let pip = g.userData.pip; if (!pip) { pip = d.makePip(); g.add(pip); g.userData.pip = pip; }
              d.animPip(pip, 0, false, 0); let at, extra = {};
              if (where === 'board') { const B = it.userData.boards[0]; const ys = [B.y2, B.y], xs = [-B.w / 2, B.w / 2], zs = [B.z - B.d / 2, B.z + B.d / 2];
                let top = -1e9, cx = 0, cz = 0; for (const y of ys) for (const x of xs) for (const z of zs) { const q = B.part.localToWorld(new T.Vector3(x, y, z)); top = Math.max(top, q.y); cx += q.x / 8; cz += q.z / 8; }
                at = [cx, top, cz]; extra = { w: B.w, d: B.d }; }
              else { const F = it.userData.floor, a = .75, rr = (F.r + F.rIn) / 2; at = [rr * Math.sin(a), F.y, rr * Math.cos(a)]; extra = F; }
              pip.position.set(...at); pip.rotation.y = where === 'balc' ? .75 : 0; return { at, extra }; }""", [s, where])
            info.append(r)
            at = r['at']; await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw=.6;o.pitch=.22;o.dist=10.5;o.target.set({at[0]*.5},{at[1]+.6},{at[2]*.5});}})()"); await pg.wait_for_timeout(400)
            f = ME + 'out/ride.png'; await pg.locator('#view').screenshot(path=f); im = Image.open(f).convert('RGB')
            await pg.evaluate("(()=>{__dbg.cur().userData.pip.visible=false;})()"); await pg.wait_for_timeout(300)
            await pg.locator('#view').screenshot(path=f); im2 = Image.open(f).convert('RGB')
            await pg.evaluate("(()=>{__dbg.cur().userData.pip.visible=true;})()"); tiles.append((im, im2, label, r))
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e]); await b.close()
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    except Exception: font = ImageFont.load_default()
    W, H = tiles[0][0].size; top = 92; S = Image.new('RGB', (W * len(tiles), H * 2 + top), (255, 248, 238)); d = ImageDraw.Draw(S)
    for i, (im, im2, label, r) in enumerate(tiles):
        S.paste(im, (i * W, top)); S.paste(im2, (i * W, top + H)); at = r['at']
        d.text((i * W + 8, 6), label, fill=(59, 32, 22), font=font); d.text((i * W + 8, 26), "Pip's feet at height %.2f m" % at[1], fill=(59, 32, 22), font=font)
        d.text((i * W + 8, top + H + 6), 'same shot without Pip', fill=(255, 255, 255), font=font)
    d.text((8, 50), 'Game Pip (2.7 m tall, from src/app.js) on the windmill (5.5 m to the finial). Board 0.78 m wide x 0.90 m deep x 5 cm thick.', fill=(59, 32, 22), font=font)
    d.text((8, 70), 'Balcony deck at 1.88 m up, walkable ring 1.39 to 2.10 m from the tower middle, rail 0.34 m high. Feet = the highest point of the board at that turn.', fill=(59, 32, 22), font=font)
    S.save(ME + 'windmill_ride.png'); print(json.dumps(info))
asyncio.run(main())
