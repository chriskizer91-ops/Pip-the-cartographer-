# Renders game models on the epic test stage (tools/epic/view.html) in headless Chrome.
#   python3 tools/epic/shoot.py job.json
# job.json:
# { "js": ["/models/covefolk/odo/out/test/covefolk.js"], "tex": ["/models/covefolk/odo/out/test/covefolk.tex.json"],
#   "w": 640, "h": 480,
#   "shots": [ { "make": "makeOdo", "args": [], "pose": {"t":0,"still":true}, "play": null, "run": 0,
#                "cam": {"yaw":0,"pitch":0.1,"dist":40,"fov":4,"target":[0,1.3,0]}, "bg": "#e3b88c", "rows": 0,
#                "mask": true, "out": "/home/claude/work/models/covefolk/odo/out/c_front.png" } ] }
# Each shot saves out (look) and, with mask true, out with _m.png (green #00ff00 background, additive light hidden) for outline scores.
# "rows": 360 renders at game resolution scaled up with sharp pixels; 0 = full resolution. Prints one JSON line per shot.
# Paths in js/tex are served by the shared server on :8765 rooted at /home/claude/work (started here if it is not running).
import asyncio, json, sys, subprocess, time, urllib.request
from playwright.async_api import async_playwright
job = json.load(open(sys.argv[1]))
def server():
    try: urllib.request.urlopen('http://localhost:8765/tools/epic/view.html', timeout=2); return
    except Exception: pass
    subprocess.Popen('cd /home/claude/work && nohup python3 -m http.server 8765 >/dev/null 2>&1 &', shell=True); time.sleep(1.5)
async def main():
    server()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': job.get('w', 640), 'height': job.get('h', 480)})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('http://localhost:8765/tools/epic/view.html'); await pg.wait_for_function('window.__ready')
        await pg.evaluate('([j,t]) => V.load(j,t)', [job.get('js', []), job.get('tex', [])])
        await pg.evaluate(f"V.size({job.get('w', 640)},{job.get('h', 480)},0)")
        for s in job['shots']:
            info = await pg.evaluate('([m,a]) => V.show(m, ...a)', [s['make'], s.get('args', [])])
            await pg.wait_for_timeout(300)   # textures decode
            await pg.evaluate(f"V.size({s.get('w', job.get('w', 640))},{s.get('h', job.get('h', 480))},{s.get('rows', 0)})")
            if s.get('play'): await pg.evaluate('n => V.play(n)', s['play'])
            if s.get('run'): await pg.evaluate(f"V.run({s['run']}, {str(bool(s.get('moving'))).lower()})")
            if s.get('pose') is not None: await pg.evaluate('p => V.pose(p)', s['pose'])
            await pg.evaluate(f"V.tick({(s.get('pose') or {}).get('t', 0)})")
            await pg.evaluate('c => V.cam(c)', s.get('cam', {}))
            if s.get('ground'): await pg.evaluate(f"V.showGround(true,{s['ground']})")
            await pg.evaluate('h => V.bg(h)', s.get('bg', '#e3b88c')); await pg.evaluate('V.render()')
            await pg.locator('#view').screenshot(path=s['out'])
            if s.get('mask'):
                await pg.evaluate("V.bg('#00ff00'); V.showGround(false); V.hideFx(true); V.render()")
                await pg.locator('#view').screenshot(path=s['out'].replace('.png', '_m.png'))
                await pg.evaluate('V.hideFx(false)')
            if s.get('ground'): await pg.evaluate('V.showGround(false)')
            info['out'] = s['out']; print(json.dumps(info))
        if errs: print('PAGE ERRORS:', errs[:8])
        await b.close()
asyncio.run(main())
