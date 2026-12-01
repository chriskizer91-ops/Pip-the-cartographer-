# screenshots of the live test page. args: out,yaw,pitch,dist,ty[,act,time] ...
# act = walk (crawl cycle at clock `time`, held) | idle | guard (guard from rest, `time` s in) | unguard (guarded 1 s, then `time` s
# after Unguard) | hurt (one-shot run up to `time` s, then held)
import asyncio, sys
from playwright.async_api import async_playwright
URL = 'http://localhost:8765/models/bramble/test.html?m=bramble'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915}, device_scale_factor=1)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        for spec in sys.argv[1:]:
            a = spec.split(','); out, yaw, pitch, dist, ty = a[0], *a[1:5]; act = a[5] if len(a) > 5 else ''; at = float(a[6]) if len(a) > 6 else 0; look = float(a[7]) if len(a) > 7 else 0
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);}})()")
            if act:
                await pg.evaluate(f"""(()=>{{const c=__dbg.cur(), u=c.userData; u._anim = u._anim || u.anim; const A=u._anim; u.anim=()=>{{}};
                  u.act=null; u.freeze=false; u.setFlash(0); u.blend=0; u.loop='idle'; u.talk=0; u.walkT=0; u.look=0; u.lookTo=0; u.lookT=99; u.swing=0; u.swingV=0;
                  const act='{act}', T={at};
                  const run=(t0,dur,mv)=>{{ let t=0; while(t<dur-1e-6){{ const d=Math.min(1/60,dur-t); A(c, t0+t, mv, d); t+=d; }} }};
                  if(act==='walk'){{ run(0, 2+T, true); }}
                  else if(act==='idle'){{ run(0, 3, false); u.lookT=99; u.lookTo={look}; run(3, T, false); }}
                  else if(act==='talk'){{ u.play('talk'); run(10, T, false); }}
                  else if(act==='bind'){{ u.bindPose=true; A(c, 0, false, 1e-6); u.bindPose=false; }}
                  else {{ u.play(act); run(10, T, false); }} }})()""")
            await pg.wait_for_timeout(400)
            await pg.locator('#view').screenshot(path=out)
        print('errors', errs)
        await b.close()
asyncio.run(main())
