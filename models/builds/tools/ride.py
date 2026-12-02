# Proof for Windmill Rise (windmill at 4x, 22 m): the game's own Pip (makePip from src/app.js, on the builds test page) standing on
# sail 0's level board at four sail turns (pointing down, rising right-hand side, pointing up, falling left-hand side), on the cap
# balcony, and a wide shot with Pip on the ground for scale. Pip's feet go on the board top (boards[0]: its pivot's level frame) and on
# the balcony floor. Each board shot is repeated without Pip underneath it. The board's tilt in the world is measured and printed.
# -> windmill_ride.png
import asyncio, sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import page as PG
from playwright.async_api import async_playwright
ME = '/home/claude/work/models/builds/'
a0 = -math.pi / 4      # sail 0's angle on the hub (gameAng[0]); its arm points along (-sin(s - a0), cos(s - a0)) at sail turn s
SH = [('sail pointing down', a0 + math.pi, 'board'), ('sail rising (right side)', a0 - math.pi / 2, 'board'), ('sail pointing up', a0, 'board'),
      ('sail falling (left side)', a0 + math.pi / 2, 'board'), ('on the balcony', a0 + .3, 'balc'), ('Pip next to the whole windmill', a0 + .3, 'wide')]
JS = """([s, where]) => { const d = __dbg, T = d.THREE, g = d.cur(), it = g.children[0]; it.position.set(0, 0, 0);
  it.userData.pose = { t: 0, still: true, sail: s }; it.userData.anim(it, 0, false, 0); it.updateMatrixWorld(true);
  let pip = g.userData.pip; if (!pip) { pip = d.makePip(); g.add(pip); g.userData.pip = pip; } pip.visible = true;
  d.animPip(pip, 0, false, 0); let at, tilt = null, cam;
  if (where === 'board') { const B = it.userData.boards[0]; at = B.part.localToWorld(new T.Vector3(B.x, B.y, B.z)).toArray();
    const q = new T.Quaternion(); B.part.getWorldQuaternion(q); const up = new T.Vector3(0, 1, 0).applyQuaternion(q); tilt = Math.acos(Math.min(1, up.y)) * 180 / Math.PI;
    pip.rotation.y = 0; cam = { yaw: .6, pitch: .2, dist: 17, t: [at[0], at[1] + 1.6, at[2]] }; }
  else if (where === 'balc') { const F = it.userData.floor, a = .75, rr = (F.r + F.rIn) / 2; at = [rr * Math.sin(a), F.y, rr * Math.cos(a)]; pip.rotation.y = .75;
    cam = { yaw: .75, pitch: .25, dist: 20, t: [at[0] * .6, at[1] + 2, at[2] * .6] }; }
  else { at = [7, 0, 12]; pip.rotation.y = .5; cam = { yaw: .6, pitch: .1, dist: 58, t: [3, 11, 3] }; }
  pip.position.set(...at); const o = d.orbit; o.yaw = cam.yaw; o.pitch = cam.pitch; o.dist = cam.dist; o.target.set(...cam.t);
  d.camera.far = 3000; d.camera.updateProjectionMatrix(); d.scene.fog = where === 'wide' ? null : d.scene.fog; return { at, tilt }; }"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await PG.open_page(p, 560, 760, 1)
        await pg.evaluate("(()=>{const d=__dbg; d.MODELS.group9.pick=4; d.setMode('group9');})()"); await pg.wait_for_timeout(800)
        tiles = []
        for label, s, where in SH:
            r = await pg.evaluate(JS, [s, where]); await pg.wait_for_timeout(400)
            f = ME + 'out/ride.png'; await pg.locator('#view').screenshot(path=f); im = Image.open(f).convert('RGB'); im2 = None
            if where == 'board':
                await pg.evaluate("(()=>{__dbg.cur().userData.pip.visible=false;})()"); await pg.wait_for_timeout(300)
                await pg.locator('#view').screenshot(path=f); im2 = Image.open(f).convert('RGB')
            tiles.append((im, im2, label, r)); print(label, json.dumps(r))
        print('errors:', [e for e in errs if 'ERR_FAILED' not in e]); await b.close()
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    except Exception: font = ImageFont.load_default()
    W, H = tiles[0][0].size; top = 96; n = len(tiles); S = Image.new('RGB', (W * n, H * 2 + top), (255, 248, 238)); d = ImageDraw.Draw(S)
    for i, (im, im2, label, r) in enumerate(tiles):
        x = i * W; S.paste(im, (x, top)); at = r['at']
        d.text((x + 8, 6), label, fill=(59, 32, 22), font=font)
        d.text((x + 8, 26), "Pip's feet at %.1f m up" % at[1] + ('' if r['tilt'] is None else ', board tilt %.1f deg' % r['tilt']), fill=(59, 32, 22), font=font)
        if im2 is not None: S.paste(im2, (x, top + H)); d.text((x + 8, top + H + 6), 'same shot without Pip', fill=(255, 255, 255), font=font)
    d.text((8, 52), "Game Pip (2.7 m tall, from src/app.js) on the windmill made 4x larger (22 m to the finial). Each board: 2.30 m wide x 1.80 m deep, 0.5 m side rails, kept level as the sails turn.", fill=(59, 32, 22), font=font)
    d.text((8, 72), "Balcony deck 7.5 m up, walkable ring 5.5 to 8.4 m from the tower's middle, rail 1.36 m high. Board tops go from 8.1 m (sail down) to 20.3 m (sail up).", fill=(59, 32, 22), font=font)
    S.save(ME + 'windmill_ride.png')
asyncio.run(main())
