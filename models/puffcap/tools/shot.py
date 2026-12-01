# screenshots of the live test page. args: out,yaw,pitch,dist,ty[,act,time] ...
# act = lob | hurt (clip run up to `time` s, then held) or walk (walk cycle at clock `time`, held) or idle
import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 412, 'height': 915}, device_scale_factor=1)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/models/puffcap/test.html?m=puffcap'); await pg.wait_for_timeout(1500)
        await pg.click('#resBtn')
        for spec in sys.argv[1:]:
            a = spec.split(','); out, yaw, pitch, dist, ty = a[0], *a[1:5]; act = a[5] if len(a) > 5 else ''; at = float(a[6]) if len(a) > 6 else 0
            await pg.evaluate(f"(()=>{{const o=__dbg.orbit;o.yaw={yaw};o.pitch={pitch};o.dist={dist};o.target.set(0,{ty},0);}})()")
            if act:
                await pg.evaluate(f"""(()=>{{const c=__dbg.cur(), u=c.userData; u._anim = u._anim || u.anim; const A=u._anim; u.anim=()=>{{}};
                  u.act=null; u.sporeT=undefined; u.freeze=false; u.setFlash(0); u.blend=0;
                  const mv='{act}'==='walk'; if(!mv && '{act}'!=='idle') u.play('{act}');
                  if(mv){{ for(let i=0;i<60;i++) A(c, {at}-1+i/60, true, 1/60); A(c, {at}, true, 1e-6); }}
                  else if('{act}'==='idle'){{ A(c, {at}, false, 1e-6); }}
                  else {{ let t=0; while(t<{at}-1e-6){{ const d=Math.min(1/60,{at}-t); A(c, 10+t, false, d); t+=d; }} }} }})()""")
            await pg.wait_for_timeout(400)
            await pg.locator('#view').screenshot(path=out)
        print('errors', errs)
        await b.close()
asyncio.run(main())
