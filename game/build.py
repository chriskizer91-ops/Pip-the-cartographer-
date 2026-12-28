"""Builds the whole game: one folder of pages that open each other, published as one artifact.

    python3 game/build.py [three.js url] [out folder]          (defaults: jsDelivr three 0.170.0, game/dist)
    python3 game/build.py --sheets [three.js url] [out folder]  also redraws the Atlas sheets (game/sheets/*.png)

What it makes, from game/levels.json (the world: each level's page, its place on the Atlas, its roads):
  index.html          Windmill Rise, which is also the title screen (levels/game.js)
  <level>.html        every other level that is built (levels/build.py with GAME set)
  builder.html        the map table (builder/build.py), with a button back to the title
Each page carries its own models, textures and sounds (about 7 to 11 MB each) and only loads when Pip goes there.
The Atlas sheets are drawn by each level from its own land (GAMEUI.inkSheet): --sheets builds the pages once,
opens each in headless Chrome to draw its sheet, then builds them again with every sheet inside."""
import json, os, subprocess, sys, base64, glob, shutil, time, threading, http.server, socketserver, functools

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
args = [a for a in sys.argv[1:] if not a.startswith('--')]
SHEETS = '--sheets' in sys.argv
URL = args[0] if args else 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js'
OUT = os.path.abspath(args[1] if len(args) > 1 else os.path.join(HERE, 'dist'))
os.makedirs(OUT, exist_ok=True)
CAT = json.load(open(os.path.join(HERE, 'levels.json')))


def sheets():
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'sheets', '*.png'))):
        out[os.path.basename(f)[:-4]] = 'data:image/png;base64,' + base64.b64encode(open(f, 'rb').read()).decode()
    return out


def build_all(url, out):
    cat = dict(CAT); cat['sheets'] = sheets()
    gj = os.path.join(out, '.game.json'); json.dump(cat, open(gj, 'w'))
    sizes = {}
    for lid, L in CAT['levels'].items():
        if not L.get('file'):
            continue
        dst = os.path.join(out, L['file'])
        r = subprocess.run([sys.executable, 'build.py', lid, url, dst], cwd=os.path.join(ROOT, 'levels'), env=dict(os.environ, GAME=gj), capture_output=True, text=True)
        if r.returncode:
            sys.exit('levels/build.py %s failed:\n%s%s' % (lid, r.stdout, r.stderr))
        sizes[L['file']] = os.path.getsize(dst)
    # the map table, with a way back to the title
    dst = os.path.join(out, CAT['builder'])
    r = subprocess.run([sys.executable, 'build.py', url, dst], cwd=os.path.join(ROOT, 'builder'), capture_output=True, text=True)
    if r.returncode:
        sys.exit('builder/build.py failed:\n' + r.stdout + r.stderr)
    s = open(dst).read()
    # 'Back to the title' as the first line of the map table's own menu (the menu closes on any tap; this one also leaves)
    item = '<button onclick="location.href=\'index.html#title\'">Back to the title</button>\n    <hr>\n    '
    mark = '<div id="menu" hidden><div class="sheet" role="menu">\n    '
    if mark not in s:
        sys.exit('builder/shell.html menu has moved: update the Back to the title line in game/build.py')
    s = s.replace(mark, mark + item, 1)
    open(dst, 'w').write(s); sizes[CAT['builder']] = len(s)
    os.remove(gj)
    # what the page is, for finding it again
    ix = os.path.join(out, 'index.html'); s = open(ix).read()
    s = s.replace('</title>', '</title>\n<meta name="claude:search" content="Pip the Cartographer: a 3D adventure game for phones and laptops. Play a small fox mapmaker who runs, jumps, glides and fights through a windmill meadow, a palm cove, a lake and a giant autumn forest, talking to animal folk, planting survey pins to ink in a parchment map, and spending coins at a badger\'s shop. Bright faceted low-poly look, like a classic action-adventure or platformer.">', 1); open(ix, 'w').write(s)
    # the cover picture on the artifact's card (game/thumb.png), linked from the title page
    th = os.path.join(HERE, 'thumb.png')
    if os.path.exists(th):
        shutil.copy(th, os.path.join(out, 'thumb.png')); ix = os.path.join(out, 'index.html'); s = open(ix).read()
        s = s.replace('</title>', '</title>\n<link rel="artifact-thumbnail" href="thumb.png">', 1); open(ix, 'w').write(s)
    return sizes


def draw_sheets(out):
    """Open each built level in headless Chrome (a local server over the out folder) and keep its inked sheet."""
    from playwright.sync_api import sync_playwright
    os.makedirs(os.path.join(HERE, 'sheets'), exist_ok=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=out)
    handler.log_message = lambda *a: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), handler); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            pg = b.new_page(viewport={'width': 480, 'height': 640})
            for lid, L in CAT['levels'].items():
                if not L.get('file') or L.get('card'):
                    continue
                pg.goto('http://127.0.0.1:%d/%s#play' % (port, L['file']), timeout=180000)
                pg.wait_for_function('window.GAMEUI && window.LEVEL_TEST && LEVEL_TEST.game.world', timeout=180000)
                url = pg.evaluate('GAMEUI.inkSheet(480)')
                from PIL import Image
                import io
                im = Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB').quantize(32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
                im.save(os.path.join(HERE, 'sheets', lid + '.png'), optimize=True)   # 32 inks are plenty: about a quarter of the size
                print('sheet', lid, os.path.getsize(os.path.join(HERE, 'sheets', lid + '.png')) // 1024, 'KB')
            b.close()
    finally:
        srv.shutdown()


if SHEETS:
    # the pages need three.js to draw: a local copy if there is one, else the given url
    local = os.path.join(ROOT, 'levels', 'three.module.js')
    tmp = os.path.join(OUT, '.sheets'); os.makedirs(tmp, exist_ok=True)
    if os.path.exists(local):
        shutil.copy(local, os.path.join(tmp, 'three.module.js'))
    build_all('./three.module.js' if os.path.exists(local) else URL, tmp)
    draw_sheets(tmp); shutil.rmtree(tmp)
t = time.time()
sizes = build_all(URL, OUT)
for f, n in sizes.items():
    print('%-20s %5.1f MB' % (f, n / 1e6))
print('all %d pages: %.1f MB, in %s (%.0f s)' % (len(sizes), sum(sizes.values()) / 1e6, OUT, time.time() - t))
