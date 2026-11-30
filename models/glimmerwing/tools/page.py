# Open the glimmerwing test page in headless Chrome. Files are handed to the browser straight from disk (no web server needed).
import os, mimetypes
from playwright.async_api import async_playwright
ROOT = '/home/claude/work'; URL = 'http://glimmerwing.local/models/glimmerwing/test.html'
async def open_page(p, w=520, h=950, scale=2):
    b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=scale)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    async def handler(route):
        url = route.request.url
        if not url.startswith('http://glimmerwing.local/'): return await route.abort()
        path = os.path.normpath(ROOT + '/' + url.split('glimmerwing.local/', 1)[1].split('?')[0])
        if not path.startswith(ROOT) or not os.path.isfile(path): return await route.fulfill(status=404, body='')
        ct = mimetypes.guess_type(path)[0] or 'application/octet-stream'
        if path.endswith('.js'): ct = 'text/javascript'
        await route.fulfill(status=200, body=open(path, 'rb').read(), headers={'content-type': ct})
    await pg.route('**/*', handler)
    await pg.goto(URL); await pg.wait_for_timeout(1500)
    return b, pg, errs
