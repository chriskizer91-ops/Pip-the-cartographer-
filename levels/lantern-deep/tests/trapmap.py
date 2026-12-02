import asyncio, json
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 400, 'height': 300})
        await pg.goto('http://localhost:' + __import__('os').environ.get('PORT', '8765') + '/' + __import__('os').environ.get('PAGE', 'index.html'), timeout=120000)
        await pg.wait_for_function('window.COVE_TEST && COVE_TEST.COVE', timeout=120000, polling=500)
        d = await pg.evaluate("(() => { const C = COVE_TEST.COVE; return { W: C.W, D: C.D, walk: [...C.WALK], wet: [...C.WET], trap: [...C.TRAP], back: [...C.BACK], route: C.ROUTE, tracks: [C.MAIN, ...C.SIDES].map(t => t.pts.filter((q, j) => j % 3 === 0)) }; })()")
        await b.close()
    W, D, S = d['W'], d['D'], 7
    im = Image.new('RGB', (W * S, D * S + 70), (24, 30, 20)); dr = ImageDraw.Draw(im)
    for z in range(D):
        for x in range(W):
            i = z * W + x; h = d['walk'][i]; t = max(0, min(1, h / 40))
            if d['trap'][i]: c = (222, 60, 50)
            elif d['wet'][i] and h < 30 and not d['back'][i]: c = (55, 170, 190)
            elif d['back'][i]: c = (int(70 + 120 * t), int(140 + 90 * t), int(60 + 120 * t))
            else: c = (120, 105, 100)
            dr.rectangle([x * S, z * S, x * S + S - 1, z * S + S - 1], fill=c)
    runs, pts = [], []
    for r in d['route']:
        if isinstance(r, str): runs.append(pts); pts = []; continue
        if isinstance(r[0], str): r = r[1]
        pts.append(r)
    runs.append(pts)
    for pts in runs: dr.line([(x * S, z * S) for x, z in pts], fill=(255, 230, 120), width=4)
    import math
    for tr in d['tracks']: dr.line([(q['x'] * S, q['z'] * S) for q in tr], fill=(230, 140, 90), width=3)
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
    y = D * S + 8
    for c, t in [((110, 190, 120), 'Pip can always get back from here (lighter = higher)'), ((222, 60, 50), 'Trap: Pip pops back to his last safe spot'), ((55, 170, 190), 'Water'), ((255, 230, 120), 'The route, bluff to arch')]:
        pass
    dr.rectangle([8, y, 24, y + 16], fill=(110, 190, 120)); dr.text((30, y - 1), 'Can always get back (lighter = higher)', fill=(240, 232, 214), font=F)
    dr.rectangle([8, y + 28, 24, y + 44], fill=(222, 60, 50)); dr.text((30, y + 27), 'Trap: pops back', fill=(240, 232, 214), font=F)
    dr.rectangle([360, y + 28, 376, y + 44], fill=(55, 170, 190)); dr.text((382, y + 27), 'Water', fill=(240, 232, 214), font=F)
    dr.rectangle([480, y + 28, 496, y + 44], fill=(255, 230, 120)); dr.text((502, y + 27), 'Route', fill=(240, 232, 214), font=F)
    dr.rectangle([600, y + 28, 616, y + 44], fill=(230, 140, 90)); dr.text((622, y + 27), 'Cart track', fill=(240, 232, 214), font=F)
    im.save(__import__('os').environ.get('OUT', __import__('os').environ.get('OUTDIR', '/tmp/pip-level/shots') + '/traps-map.png')); print('saved', im.size)
asyncio.run(main())
