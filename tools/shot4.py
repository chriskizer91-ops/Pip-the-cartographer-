import asyncio
from playwright.async_api import async_playwright
from PIL import Image
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':412,'height':915})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        await pg.evaluate("(()=>{const o=__dbg.orbit;o.yaw=0.5;o.pitch=0.1;o.dist=7.4;})()")
        out=[]
        for a,t in [('attack',.16),('attack',.3),('attack',.42),('roll',.3),('jump',.35),('hurt',.12),('victory',.8)]:
            await pg.evaluate(f"(()=>{{const u=__dbg.cur().userData;u.act='{a}';u.actT={t};u.freeze=true;}})()")
            await pg.wait_for_timeout(400)
            f=f'f_{a}_{t}.png'; await pg.locator('#view').screenshot(path=f); out.append(f)
        print(errs)
        ims=[Image.open(f) for f in out]; w,h=ims[0].size
        S=Image.new('RGB',(w*4,h*2)); [S.paste(im,((i%4)*w,(i//4)*h)) for i,im in enumerate(ims)]; S.resize((S.width//2,S.height//2)).save('fcombo.png')
        await b.close()
asyncio.run(main())
