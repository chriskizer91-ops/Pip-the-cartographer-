import asyncio, sys
from playwright.async_api import async_playwright
from PIL import Image
async def main(out, ref_path):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':520,'height':700})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; document.getElementById('ref').hidden=true;
          d.scene.background.set(0xe3bf95); d.camera.fov=12; d.camera.updateProjectionMatrix();})()""")
        shots=[]
        for yaw in [0, 0.55, 1.5708, 2.5, 3.1416]:
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;d.bigGround.visible=false;d.disc.visible=false;const o=d.orbit;o.yaw={yaw};o.pitch=0.05;o.dist=18;o.target.y=1.45;d.cur().userData.forceFace='neutral';d.cur().userData.J.sword.visible=false;}})()")
            await pg.wait_for_timeout(700)
            f=f'cmp_{yaw:.2f}.png'; await pg.locator('#view').screenshot(path=f); shots.append(f)
        print(errs)
        await b.close()
    ims=[Image.open(f).convert('RGB') for f in shots]
    ims=[im.crop((int(im.width*.2),int(im.height*.04),int(im.width*.8),int(im.height*.96))) for im in ims]
    ref=Image.open(ref_path).convert('RGB')
    W=sum(i.width for i in ims); ref=ref.resize((W, int(ref.height*W/ref.width)))
    S=Image.new('RGB',(W, ims[0].height+ref.height),(255,255,255)); x=0
    for im in ims: S.paste(im,(x,0)); x+=im.width
    S.paste(ref,(0,ims[0].height)); S=S.resize((S.width*2//3,S.height*2//3)); S.save(out)
asyncio.run(main(sys.argv[1], sys.argv[2]))
