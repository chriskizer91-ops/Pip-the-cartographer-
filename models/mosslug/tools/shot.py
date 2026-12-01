# screenshots of the live test page. args: out,yaw,pitch,dist,ty[,act,time] ...
# act = walk (crawl cycle at clock `time`, held) | idle | guard (guard from rest, `time` s in) | unguard (guarded 1 s, then `time` s
# after Unguard) | hurt (one-shot run up to `time` s, then held)
import asyncio, sys
from playwright.async_api import async_playwright
URL = 'http://localhost:8765/models/mosslug/test.html?m=mosslug'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915}, device_scale_factor=1)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        for spec in sys.argv[1:]:
            a = spec.split(','); out, yaw, pitch, dist, ty = a[0], *a[1:5]; act = a[5] if len(a) > 5 else ''; at = float(a[6]) if len(a) > 6 else 0
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);}})()")
            if act:
                await pg.evaluate(f"""(()=>{{const c=__dbg.cur(), u=c.userData; u._anim = u._anim || u.anim; const A=u._anim; u.anim=()=>{{}};
                  u.act=null; u.freeze=false; u.setFlash(0); u.blend=0; u.guardOn=false; u.guard=0;
                  const act='{act}', T={at};
                  const run=(t0,dur,mv)=>{{ let t=0; while(t<dur-1e-6){{ const d=Math.min(1/60,dur-t); A(c, t0+t, mv, d); t+=d; }} }};
                  if(act==='walk'){{ for(let i=0;i<120;i++) A(c, T-2+i/60, true, 1/60); A(c, T, true, 1e-6); }}
                  else if(act==='idle'){{ A(c, T, false, 1e-6); }}
                  else if(act==='guard'){{ u.play('guard'); run(10, T, false); A(c, 10+T, false, 1e-6); }}
                  else if(act==='unguard'){{ u.play('guard'); run(10, 1, false); u.play('unguard'); run(11, T, false); A(c, 11+T, false, 1e-6); }}
                  else {{ u.play(act); run(10, T, false); }} }})()""")
            await pg.wait_for_timeout(400)
            await pg.locator('#view').screenshot(path=out)
        print('errors', errs)
        await b.close()
asyncio.run(main())
