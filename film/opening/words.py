"""The words of the film, in the game's own lettering (IM Fell English, out of the game file) and the studio's sign."""
import numpy as np, cv2, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad'); FN = {'ink': W0 + '/fonts/1.ttf', 'sc': W0 + '/fonts/3.ttf', 'italic': W0 + '/fonts/1.ttf', 'roman': W0 + '/fonts/2.ttf', 'sign': '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'}; _C = {}
ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(max((x - a) / (b - a), 0), 1))
#        from    to      kind      text                                             place (centre, share of the picture), size
WORDS = [(  1.00,   3.15, 'sign',   'NOIZY STUDIO PRODUCTIONS',                      (.5, .82), .042),
         (  4.00,   6.35, 'italic', 'Ten sheets. The whole world.',                  (.5, .85), .082),
         ( 37.50,  40.58, 'ink',    'A map is only true once you\u2019ve stood on it.', (.685, .165), .078),
         (138.62, 141.80, 'logo',   '',                                              (.5, .42), .95),
         (142.80, 145.10, 'italic', 'The last sheet is still blank.',                (.5, .85), .082)]
def card(kind, text, size, H):
    """letters as an alpha picture"""
    k = (kind, text, size, H)
    if k in _C: return _C[k]
    f = ImageFont.truetype(FN[kind], int(size * H)); tr = {'sign': .40, 'italic': .012, 'ink': .012}.get(kind, .02) * size * H; w = sum(f.getlength(c) + tr for c in text) - tr; h = int(size * H * 1.9); im = Image.new('L', (int(w) + 80, h + 80)); d = ImageDraw.Draw(im); x = 40.
    if kind == 'sign':
        for c in text: d.text((x, 40 + h * .22), c, 255, f); x += f.getlength(c) + tr
    else: d.text((40, 40 + h * .22), text, 255, f)
    _C[k] = np.asarray(im, 'f4') / 255; return _C[k]
def logo(H):
    """the game's own title: big cream letters with a brown edge, and the paper strip under them. returns rgb, alpha of both parts"""
    if ('logo', H) in _C: return _C[('logo', H)]
    s = H / 804; F = ImageFont.truetype(FN['sc'], int(300 * s)); G = ImageFont.truetype(FN['sc'], int(66 * s)); W = int(1100 * s); hh = int(560 * s); out = []
    def word(t, f, tr, y, col, layers):
        w = sum(f.getlength(c) + tr for c in t) - tr; a = Image.new('RGBA', (W, hh))
        for dy, c in layers + [(0, col)]:
            d = ImageDraw.Draw(a); x = (W - w) / 2
            for ch in t: d.text((x, y + dy), ch, c, f); x += f.getlength(ch) + tr
        return a
    big = word('Pip', F, 12 * s, 0, (255, 244, 226, 255), [(q * s, (59, 39, 22, 255)) for q in range(13, 7, -1)] + [(q * s, (107, 58, 20, 255)) for q in range(7, 0, -1)])
    t = 'the Cartographer'; w = sum(G.getlength(c) + 2 * s for c in t); st = Image.new('RGBA', (W, hh)); d = ImageDraw.Draw(st); x0, y0, x1, y1 = (W - w) / 2 - 46 * s, 336 * s, (W + w) / 2 + 46 * s, 440 * s; r = np.random.default_rng(3)
    P = [(x0 + (x1 - x0) * i / 40, y0 + r.normal() * 1.6 * s) for i in range(41)] + [(x1 + r.normal() * 1.6 * s, y0 + (y1 - y0) * i / 6) for i in range(7)] + [(x1 - (x1 - x0) * i / 40, y1 + r.normal() * 1.6 * s) for i in range(41)] + [(x0 + r.normal() * 1.6 * s, y1 - (y1 - y0) * i / 6) for i in range(7)]
    d.polygon(P, fill=(243, 230, 196, 255)); x = (W - w) / 2
    for ch in t: d.text((x, y0 + 8 * s), ch, (74, 48, 24, 255), G); x += G.getlength(ch) + 2 * s
    n = np.asarray(st, 'f4').copy(); g = cv2.GaussianBlur(r.normal(0, 1, (hh, W)).astype('f4'), (0, 0), 1.6 * s) * 9; n[..., :3] = np.clip(n[..., :3] + g[..., None], 0, 255); st = Image.fromarray(n.astype('u1')).rotate(1.5, Image.BICUBIC)
    _C[('logo', H)] = [np.asarray(q, 'f4') / 255 for q in (big, st)]; return _C[('logo', H)]
def over(y, rgba, cx, cy, a, zoom=1., shadow=.55, sh=10):
    """lays an rgba card on the picture y (0..1), centred at cx, cy; its own soft shadow first"""
    H, W = y.shape[:2]; h, w = rgba.shape[:2]; M = np.array([[zoom, 0, cx * W - zoom * w / 2], [0, zoom, cy * H - zoom * h / 2]], 'f4'); p = rgba.copy(); p[..., :3] *= p[..., 3:]; q = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_LINEAR); al = q[..., 3:]
    if shadow: s = cv2.GaussianBlur(q[..., 3], (0, 0), sh * H / 804)[..., None]; y = y * (1 - shadow * a * np.clip(s * 1.3, 0, 1))
    return y * (1 - al * a) + q[..., :3] * a
def put(y, T):
    """all words that belong to film second T, on a 0..1 picture"""
    H = y.shape[0]
    for a, b, kind, text, (cx, cy), size in WORDS:
        if not a <= T <= b: continue
        if kind == 'logo':
            big, st = logo(H); u = T - a; k1 = ss(0, .10, u) * ss(b, b - .45, T); k2 = ss(.50, .95, u) * ss(b, b - .45, T); z = size + .020 * u + .10 * np.exp(-u * 7)
            y = y * (1 - .34 * ss(0, .3, u) * ss(b, b - .45, T) * np.exp(-(((np.mgrid[0:H, 0:y.shape[1]][0] / H - .26) / .26) ** 2 + ((np.mgrid[0:H, 0:y.shape[1]][1] / y.shape[1] - .5) / .34) ** 2)).astype('f4')[..., None]); y = over(y, big, cx, cy, k1, z, .6, 16); y = over(y, st, cx, cy + .012 * (1 - k2), k2, z, .5, 9)
        else:
            c = card(kind, text, size, H); k = (ss(a, a + .35, T) * ss(b, b - .25, T) if kind == 'ink' else ss(a, a + .7, T) * ss(b, b - .6, T)) * (.92 if kind == 'sign' else .96); col = (.965, .965, .965) if kind == 'sign' else (.17, .10, .06) if kind == 'ink' else (1., .955, .87)
            if kind == 'ink':          # dark letters on a pale sky, with a breath of light behind them
                g = cv2.GaussianBlur(np.pad(c, 60), (0, 0), 16 * H / 804)[..., None]; y = over(y, np.dstack([np.full(g.shape[:2] + (3,), (1., .95, .88), 'f4'), np.clip(g * 1.5, 0, .7)]), cx, cy, k, 1 + .015 * (T - a), 0)
            y = over(y, np.dstack([np.full(c.shape + (3,), col, 'f4'), c]), cx, cy, k, 1 + .015 * (T - a), 0 if kind == 'ink' else .8, 12)
    return y
