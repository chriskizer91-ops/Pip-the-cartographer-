# frozen frames: Pip holding the Clover Blade (idle, attack, victory), the blade's glint, and the Star Compass opening / turning / closing
# -> gear_moves.png
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import page
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/gear/'
PIP = "(()=>{const d=__dbg; d.setMode('pip'); const c=d.cur(), u=c.userData; const A=u.anim; u.anim=()=>{}; u.forceFace=null;" \
      " const run=(t0,dur)=>{let t=0; while(t<dur-1e-6){const s=Math.min(1/60,dur-t); A(c,t0+t,false,s); t+=s;}};" \
      " run(0,1.2); if('%s'!=='idle') d.pipPlay(c,'%s'); run(1.2,%f); const o=d.orbit; o.yaw=%f; o.pitch=.12; o.dist=6.6; o.target.set(0,1.5,0);})()"
CMP = "(()=>{const d=__dbg; d.gear(1); const h=d.cur(); h.userData.still=true; const m=h.userData.item, u=m.userData, A=u.anim; m.rotation.y=.35; m.position.y=.5;" \
      " const run=(t0,dur)=>{let t=0; while(t<dur-1e-6){const s=Math.min(1/60,dur-t); A(m,t0+t,false,s); t+=s;}};" \
      " u.open=0; u.want=0; u.lidV=0; u.spin=0; u.spinV=0; u.needle=0; run(0,.5); %s u.freeze=true;" \
      " const o=d.orbit; o.yaw=0; o.pitch=.5; o.dist=2.3; o.target.set(0,.5,0);})()"
BLADE = "(()=>{const d=__dbg; d.gear(0); const h=d.cur(); const m=h.userData.item, u=m.userData; m.rotation.set(0,.5,0);" \
        " %s const o=d.orbit; o.yaw=0; o.pitch=.05; o.dist=2.1; o.target.set(0,.9,0);})()"
F = [('Pip idle', PIP % ('idle', 'idle', 0.5, .75)), ('Pip idle (sword side)', PIP % ('idle', 'idle', 0.5, -1.2)),
     ('attack 0.16 s (wind-up)', PIP % ('attack', 'attack', .16, -.6)), ('attack 0.30 s (swing)', PIP % ('attack', 'attack', .30, .9)),
     ('attack 0.42 s (follow)', PIP % ('attack', 'attack', .42, .4)), ('victory 0.25 s', PIP % ('victory', 'victory', .25, -.5)),
     ('victory 0.8 s', PIP % ('victory', 'victory', .8, .6)),
     ('blade edge glow', BLADE % ''), ('blade glint (play)', BLADE % "u.play('glint'); setInterval(()=>u.play('glint'),40);"),
     ('compass closed', CMP % ''), ('open 0.12 s', CMP % "u.play('open'); run(1,.12);"), ('open 0.3 s', CMP % "u.play('open'); run(1,.3);"),
     ('open 1 s', CMP % "u.play('open'); run(1,1);"), ('open 4 s, needle turned', CMP % "u.play('open'); run(1,4);"),
     ('close 0.15 s', CMP % "u.play('open'); run(1,2); u.play('close'); run(3,.15);"), ('closed again', CMP % "u.play('open'); run(1,2); u.play('close'); run(3,1.2);")]
async def main():
    async with async_playwright() as p:
        page.URL = 'http://gear.local/models/gear/test.html?m=pip'
        b, pg, errs = await page.open_page(p, 412, 915, 1)
        await pg.click('#resBtn')
        for i, (lab, js) in enumerate(F):
            await pg.evaluate(js); await pg.wait_for_timeout(450); await pg.locator('#view').screenshot(path=D + f'out/mv_{i}.png')
        print('errors', [e for e in errs if 'ERR_FAILED' not in e])
        await b.close()
    ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
    w, h = ims[0].size; cw, ch = int(w * .9), int(h * .62); y0 = int(h * .14); x0 = (w - cw) // 2
    cols = 4; rows = (len(F) + cols - 1) // cols; S = Image.new('RGB', (cols * cw, rows * (ch + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    except Exception: font = ImageFont.load_default()
    for i, ((lab, _), im) in enumerate(zip(F, ims)):
        r, c = divmod(i, cols); S.paste(im.crop((x0, y0, x0 + cw, y0 + ch)), (c * cw, r * (ch + 28) + 28)); d.text((c * cw + 8, r * (ch + 28) + 4), lab, fill=(59, 32, 22), font=font)
    S.save(D + 'gear_moves.png'); print(S.size)
asyncio.run(main())
