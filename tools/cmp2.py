# bigger side-by-side: model (top) vs the body turnaround (bottom), same scale, per view.  usage: cmp2.py out.png [bind] [face]
import asyncio, sys
from playwright.async_api import async_playwright
from PIL import Image
OUT = sys.argv[1]; BIND = 'bind' in sys.argv; 
YAWS = [0, 0.55, 1.5708, 2.5, 3.1416]; REFX = [208, 548, 880, 1218, 1569]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':520,'height':950}, device_scale_factor=2)
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        await pg.evaluate("""(()=>{const d=__dbg; d.backdrop.visible=false; d.bigGround.visible=false; d.disc.visible=false; document.getElementById('ref').hidden=true;
          d.scene.background.set(0xe3bf95); d.camera.fov=12; d.camera.updateProjectionMatrix();})()""")
        shots=[]
        for yaw in YAWS:
            await pg.evaluate(f"(()=>{{const d=__dbg;d.scene.fog=null;const o=d.orbit;o.yaw={yaw};o.pitch=0.0;o.dist=18;o.target.y=1.45;const u=d.cur().userData;u.forceFace='neutral';u.J.sword.visible=false;u.bindPose={'true' if BIND else 'false'};}})()")
            await pg.wait_for_timeout(700)
            f=f'out2/c2_{yaw:.2f}.png'; await pg.locator('#view').screenshot(path=f); shots.append(f)
            await pg.evaluate("__dbg.scene.background.set(0x00ff00)"); await pg.wait_for_timeout(250)
            await pg.locator('#view').screenshot(path=f.replace('.png','_m.png')); await pg.evaluate("__dbg.scene.background.set(0xe3bf95)")
        tri = await pg.evaluate("document.getElementById('tri').textContent")
        print('errors:', errs, '|', tri)
        await b.close()
    import numpy as np, sys as _s; _s.path.insert(0,'tools'); import views as V
    from scipy import ndimage as ndi
    ref=Image.open('refs/batch2/body_turnaround_b.png').convert('RGB'); _, rfg, _ = V.sheet('body'); names=['front','3/4 front','side','3/4 back','back']
    CW, CH = 360, 680; S=Image.new('RGB',(CW*5, CH*2),(255,255,255))
    for i,f in enumerate(shots):
        im=Image.open(f).convert('RGB'); ppu = im.height/(2*18*0.10510424)  # tan(6deg)
        k = 223/ppu; im=im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS)
        cx, cy = im.width//2, im.height//2
        S.paste(im.crop((cx-CW//2, cy-CH//2+20, cx+CW//2, cy+CH//2+20)), (i*CW, 0))
        rx, ry = REFX[i], 429
        S.paste(ref.crop((rx-CW//2, ry-CH//2+20, rx+CW//2, ry+CH//2+20)), (i*CW, CH))
        mm=Image.open(f.replace('.png','_m.png')).convert('RGB'); mm=mm.resize((round(mm.width*k), round(mm.height*k)), Image.NEAREST)
        a=np.asarray(mm.crop((cx-CW//2, cy-CH//2+20, cx+CW//2, cy+CH//2+20))).astype(int); mod=~((a[...,1]>200)&(a[...,0]<90)&(a[...,2]<90))
        rm=np.zeros((CH,CW),bool); y0=ry-CH//2+20; x0=rx-CW//2; rm[:]=rfg[y0:y0+CH, x0:x0+CW]
        lab,n=ndi.label(rm); 
        if n>1: rm = lab==(1+int(np.argmax(ndi.sum(rm,lab,range(1,n+1)))))
        # slide the model mask a few px to the best overlap (the 3/4 views have no exact centre), then report
        best=(0,0,0)
        for dx in range(-14,15,2):
            for dy in range(-6,7,2):
                sh=np.roll(np.roll(mod,dx,1),dy,0); iou=(sh&rm).sum()/max(1,(sh|rm).sum())
                if iou>best[0]: best=(iou,dx,dy)
        bb=lambda m:(int(np.ptp(np.nonzero(m.any(0))[0]))+1, int(np.ptp(np.nonzero(m.any(1))[0]))+1)
        print(f'{names[i]:10s} outline overlap (IoU) {best[0]:.3f}  shift {best[1:]}  model w x h {bb(mod)}  art w x h {bb(rm)}')
    S.save(OUT)
asyncio.run(main())
