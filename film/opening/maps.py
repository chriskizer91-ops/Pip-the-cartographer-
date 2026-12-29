"""The Great Atlas, drawn by pen: five real lands from their level dumps, the unvisited ones as vignettes, the blank last sheet.

  python maps_views.py                 the game's own models as plain colour / normal / depth pictures (once, about 6 min); maps.py makes pen drawings of them
  python maps.py [windmill-rise ...]   the sheets -> $W0/maps/<land>_ink.png _wash.png _full.jpg (4096 long side), *_2k.*  (pixel u,v = x/W, z/D)
  python maps.py blank | far | world   blank.jpg | bramblewick, galecrest, meridian-vault, starwatch-peak | atlas_world.jpg
"""
import sys, os, json, math, io, base64, re, numpy as np, cv2
sys.dont_write_bytecode = True
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad'); OUT = W0 + '/maps/'; VIEWS = W0 + '/maps/views/'; EPIC = '/home/user/Pip-the-cartographer-/art/reference/epic/'
sys.path[:0] = [W0 + '/readers/levels', W0 + '/readers/models']
INK = np.array([0x4a, 0x30, 0x18], 'f4'); DARK = np.array([52, 34, 18], 'f4'); TEAL = np.array([38, 88, 92], 'f4'); PAPER = np.array([0xef, 0xe1, 0xbd], 'f4'); LONG = 4096
NAMES = {'windmill-rise': 'Windmill Rise', 'conch-cove-1': 'Conch Cove', 'mirrormere': 'Mirrormere', 'amberfall': 'Amberfall', 'lantern-deep': 'Lantern Deep', 'bramblewick': 'Bramblewick', 'galecrest': 'Galecrest', 'meridian-vault': 'Meridian Vault', 'starwatch-peak': 'Starwatch Peak'}
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def noise(h, w, cell, seed=0, oct=3, rough=.5):
    """smooth noise 0..1, cell = size of the largest lump in pixels"""
    r = np.random.default_rng(seed); o = np.zeros((h, w), 'f4'); a = 1.; t = 0
    for k in range(oct):
        c = max(cell / 2 ** k, 1.); g = r.random((int(h / c) + 4, int(w / c) + 4)).astype('f4'); M = np.array([[1 / c, 0, 1.], [0, 1 / c, 1.]], 'f4'); o += a * cv2.warpAffine(g, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT); t += a; a *= rough
    return np.clip(o / t, 0, 1)
def paper(h, w, seed=1, edge=1., stains=True):
    """bare parchment, sRGB 0..255"""
    u = max(h, w) / 1000; n = noise(h, w, 260 * u, seed, 5, .55); m = noise(h, w, 9 * u, seed + 1, 4, .7); g = np.random.default_rng(seed).normal(0, 1, (h, w)).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .8) * 2.2
    v = 1 + (n - .5) * .17 + (m - .5) * .11 + g * .010; fib = np.zeros((h, w), 'u1'); r = np.random.default_rng(seed + 5)
    for i in range(1500):
        p = r.random(2) * [w, h]; a = r.random() * 6.28; L = r.uniform(4, 16) * u; b = r.normal() * .06; q = []
        for j in range(8): q.append(p.copy()); p += np.array([math.cos(a), math.sin(a)]) * L / 8; a += b
        cv2.polylines(fib, [np.int32(np.array(q) * 16)], False, int(r.uniform(60, 190)), 1, cv2.LINE_AA, 4)
    v -= cv2.GaussianBlur(fib, (0, 0), .7).astype('f4') / 255 * .05; Y, X = np.mgrid[0:h, 0:w].astype('f4'); d = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) / (max(h, w)); d = d + (noise(h, w, 60 * u, seed + 7, 4) - .5) * .03; e = np.exp(-np.maximum(d, 0) / .035) * edge
    c = PAPER[None, None] * v[..., None]; c = c * (1 - e[..., None] * np.array([.20, .30, .46], 'f4'))
    if stains:
        for i in range(3): cx, cy, R = r.random() * w, r.random() * h, r.uniform(50, 140) * u; q = np.hypot(X - cx, Y - cy) / R + (noise(h, w, 50 * u, seed + 20 + i, 3) - .5) * .5; c *= 1 - (ss(1.0, .93, q) * .035 + np.exp(-((q - .97) / .02) ** 2) * .05)[..., None] * np.array([.7, 1., 1.4], 'f4')
    return np.clip(c, 0, 255)
# ------------------------------------------------------------------ the pen
class Sheet:
    def __init__(s, w, h, seed=1):
        s.w, s.h = w, h; s.u = max(w, h) / 1000; s.ink = np.zeros((h, w), 'u1'); s.teal = np.zeros((h, w), 'u1'); s.wash = np.zeros((h, w, 4), 'f4') if 0 else None; s.r = np.random.default_rng(seed); s.seed = seed; s.tints = []
    def line(s, p, w=1., teal=False, taper=.0, wob=.35, vary=.35, cl=False, on=None, val=255):
        """a pen line through points (pixels), w in units (1/1000 of the sheet)"""
        p = np.asarray(p, 'f8')
        if len(p) < 2: return
        L = on if on is not None else s.teal if teal else s.ink; d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(d[-1] / (1.1 * s.u)) + 1)
        if d[-1] < 1e-3: return
        t = np.linspace(0, d[-1], n); q = np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1); f = lambda k, sd: np.interp(t / s.u, np.arange(int(d[-1] / s.u / k) + 3) * k, s.r.normal(0, 1, int(d[-1] / s.u / k) + 3))
        if wob: q[:, 0] += (f(9, 0) * .6 + f(3, 1) * .25) * wob * s.u; q[:, 1] += (f(9, 2) * .6 + f(3, 3) * .25) * wob * s.u
        W = w * s.u * (1 + vary * (f(14, 4) * .5 + f(5, 5) * .22))
        if taper: x = t / d[-1]; W = W * (np.clip(np.minimum(x / max(taper, 1e-3), 1), .25, 1) if taper < .5 else np.clip(1.15 - x, .12, 1))
        W = np.maximum(np.round(W), 1).astype(int); Q = np.round(q * 16).astype(int)
        for i in range(n - 1): cv2.line(L, tuple(Q[i].tolist()), tuple(Q[i + 1].tolist()), val, int(W[i]), cv2.LINE_AA, 4)
    def fast(s, a, b, w, teal=False, val=255):
        """many short straight strokes at once; w in units per stroke"""
        L = s.teal if teal else s.ink; A, B_ = np.round(np.asarray(a) * 16).astype(int), np.round(np.asarray(b) * 16).astype(int); W = np.maximum(np.round(np.broadcast_to(w, len(A)) * s.u), 1).astype(int)
        for i in range(len(A)): cv2.line(L, tuple(A[i].tolist()), tuple(B_[i].tolist()), val, int(W[i]), cv2.LINE_AA, 4)
    def dots(s, p, r, teal=False):
        L = s.teal if teal else s.ink; P = np.round(np.asarray(p) * 16).astype(int); R = np.maximum(np.round(np.broadcast_to(r, len(P)) * s.u * 16), 8).astype(int)
        for i in range(len(P)): cv2.circle(L, tuple(P[i].tolist()), int(R[i]), 255, -1, cv2.LINE_AA, 4)
    def clear(s, mask, x=0, y=0):
        """bare paper where mask = 1"""
        h, w = mask.shape; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, s.w), min(y + h, s.h)
        if x1 <= x0 or y1 <= y0: return
        k = 1 - mask[y0 - y:y1 - y, x0 - x:x1 - x].astype('f4')
        for L in (s.ink, s.teal): L[y0:y1, x0:x1] = (L[y0:y1, x0:x1] * k).astype('u1')
    def stamp(s, st, x, y, teal=False):
        """a pen drawing (ink, silhouette, colours) with its foot at x, y"""
        ink, sil, col, (fx, fy) = st; h, w = ink.shape; X, Y = int(x - fx), int(y - fy); s.clear(sil.astype('f4') / 255, X, Y); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + w, s.w), min(Y + h, s.h)
        if x1 <= x0 or y1 <= y0: return
        L = s.teal if teal else s.ink; L[y0:y1, x0:x1] = np.maximum(L[y0:y1, x0:x1], ink[y0 - Y:y1 - Y, x0 - X:x1 - X])
        if col is not None: s.tints.append((x0, y0, col[y0 - Y:y1 - Y, x0 - X:x1 - X], sil[y0 - Y:y1 - Y, x0 - X:x1 - X]))
_V = {}
def engrave(name, H, u, seed=0, hatch=1., flip=False, foot=.03):
    """one of the views as a pen drawing H pixels high; u = pixels of one pen unit"""
    k = (name, int(H), seed, hatch, flip)
    if k in _V: return _V[k]
    if name not in _V:
        z = np.load(VIEWS + name + '.npz'); a = z['a'].astype('f4') / 255; ys, xs = np.where(a > .5); q = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; dep = np.where(a > .5, z['dep'], z['dep'][a > .5].min() - 0); _V[name] = (z['alb'][q].astype('f4'), z['nor'][q].astype('f4'), dep[q], a[q], float(np.ptp(dep[q])))
    alb, nor, dep, a, dr = _V[name]; h = int(H); w = max(4, int(alb.shape[1] * H / alb.shape[0])); rs = lambda x: cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA); pad = int(3 * u) + 2; P = lambda x, v=0: cv2.copyMakeBorder(x, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=v)
    alb, nor, dep, a = P(rs(alb)), P(rs(nor)), P(rs(dep), float(dep.min())), P(rs(a)); 
    if flip: alb, nor, dep, a = [np.ascontiguousarray(x[:, ::-1]) for x in (alb, nor, dep, a)]; nor[..., 0] *= -1
    r = np.random.default_rng(seed + 11); hh, ww = a.shape; sil = (a > .5).astype('u1'); e = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(int(round(k)), 1),) * 2)
    thin = float(np.interp(H / u, [10, 40], [.45, 1.])); out = cv2.dilate(sil, e(1.5 * u * thin)) - cv2.erode(sil, e(.7 * u * thin)); st = max(1, int(.5 * u)); N = nor / np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-3); ne = np.zeros((hh, ww), 'f4'); de = np.zeros((hh, ww), 'f4')
    for ax in (0, 1): m = np.roll(N, st, ax); ne = np.maximum(ne, 1 - (N * m).sum(2)); de = np.maximum(de, abs(dep - np.roll(dep, st, ax)))
    brk = noise(hh, ww, 7 * u, seed + 1, 2); inn = cv2.erode(sil, e(.8 * u)); L1 = ((de > .035 * dr) & (inn > 0)).astype('u1'); size = H / u; T = np.interp(size, [15, 60, 160], [1.05, .45, .22]); L2 = ((ne > T * (.6 + .8 * brk)) & (inn > 0)).astype('u1')
    L1 = cv2.dilate(cv2.morphologyEx(L1, cv2.MORPH_OPEN, e(1)), e(.45 * u)); L2 = L2 if u < 5 else cv2.dilate(L2, e(.2 * u)); g = alb @ np.array([.3, .59, .11], 'f4') / 255; ink = np.maximum(np.maximum(out * 1., L1 * 1.), L2 * .8)
    if size > 45: gg = cv2.GaussianBlur((g * 255).astype('u1'), (0, 0), max(.45 * u, .8)); c = cv2.Canny(gg, 40, 95); c = cv2.dilate(c, e(.35 * u)) * (inn > 0) * (brk > .3); ink = np.maximum(ink, c / 255 * .8)
    L = np.array([-.62, .62, .48]); sh = np.clip(N @ (L / np.linalg.norm(L)), 0, 1); sh = cv2.GaussianBlur(sh, (0, 0), .5 * u) * .75 + g * .45; Y, X = np.mgrid[0:hh, 0:ww].astype('f4'); wx = (noise(hh, ww, 12 * u, seed + 2, 2) - .5) * 2.4 * u; pi = 2.1 * u if size > 60 else 1.7 * u
    def hat(ang, lo, hi): q = ((X + wx) * math.cos(ang) + (Y + wx) * math.sin(ang)) / pi; f = abs(q - np.floor(q) - .5) * 2; dk = ss(hi, lo, sh + (brk - .5) * .10); return (f < .10 + .42 * dk) * (dk > .06)
    H1 = hat(math.radians(38), .12, .56) * 1.; H1 = np.maximum(H1, hat(math.radians(-32), .0, .32)); ink = np.maximum(ink * (1. if thin > .9 else .92), H1 * (inn > 0) * (.85 if thin > .9 else .62) * hatch); ink = cv2.GaussianBlur((ink * 255).astype('f4'), (0, 0), .16 * u)
    sil2 = cv2.dilate(sil, e(1.6 * u)) * 255; col = cv2.GaussianBlur(alb, (0, 0), 1.2 * u); aw = cv2.GaussianBlur(a, (0, 0), 1.2 * u)[..., None]; col = col / np.maximum(aw, .05); ys, xs = np.where(sil > 0); _V[k] = (np.clip(ink, 0, 255).astype('u1'), sil2.astype('u1'), np.clip(col, 0, 255).astype('u1'), ((xs.min() + xs.max()) / 2, ys.max() - foot * H)); return _V[k]
def doodle(box, W, u, tint=False):
    """one of Christopher's own margin doodles (K11), box = x0 y0 x1 y1 on his page"""
    im = cv2.imread(EPIC + 'K11_margin_doodles.png')[..., ::-1].astype('f4'); x0, y0, x1, y1 = box; bg = cv2.GaussianBlur(cv2.dilate(im, np.ones((61, 61))), (0, 0), 30); q = (im / bg)[y0:y1, x0:x1]; k = W / (x1 - x0); q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); g = q @ np.array([.3, .59, .11], 'f4'); ink = ss(.80, .52, g) * 255; ink = ink.astype('u1'); m = (ss(.90, .8, g) * 255).astype('u1')
    E_ = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(q * k) * 2 + 1,) * 2); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, E_(.8)); f = cv2.morphologyEx(cv2.copyMakeBorder((m > 128).astype('u1') * 255, int(9 * k), int(9 * k), int(9 * k), int(9 * k), cv2.BORDER_CONSTANT, value=0), cv2.MORPH_CLOSE, E_(5))[int(9 * k):-int(9 * k), int(9 * k):-int(9 * k)]; C, _ = cv2.findContours(f, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); sil = np.zeros_like(ink); cv2.drawContours(sil, C, -1, 255, -1); sil = (ss(100, 155, cv2.GaussianBlur(cv2.erode(sil, np.ones((int(3 * k) + 1,) * 2)).astype('f4'), (0, 0), 3. * k)) * 255).astype('u1'); h, w = ink.shape; return ink, sil, None, (w / 2, h)
MTN, TREE, WAVE, ROSE, DRAGON, SCROLL, CROSS, RING = (30, 245, 350, 425), (355, 200, 605, 445), (610, 245, 910, 440), (915, 190, 1195, 465), (1205, 235, 1512, 445), (40, 610, 345, 795), (678, 615, 855, 790), (925, 595, 1168, 822)
def font(size):
    from PIL import ImageFont; from fontTools.ttLib import TTFont; f = OUT + 'fell_sc.ttf'
    if not os.path.exists(f): L = open('/root/.claude/uploads/ecd69864-83a9-5afe-9f38-092348129c9a/e913c749-pip-the-cartographer_1.html', encoding='utf8').read().split('\n'); big = json.loads(re.sub(r'^<script[^>]*>', '', re.sub(r'</script>$', '', L[6]))); t = TTFont(io.BytesIO(base64.b64decode(big[3].split('base64,')[1]))); t.flavor = None; t.save(f)
    return ImageFont.truetype(f, int(size))
def text(S, word, x, y, size, rot=0., space=.04, clear=True, bold=.0):
    """the game's lettering, centred at x, y (pixels); size in units"""
    from PIL import Image, ImageDraw; F = font(size * S.u); w = sum(F.getlength(c) + size * S.u * space for c in word); im = Image.new('L', (int(w + size * S.u), int(size * S.u * 1.7))); d = ImageDraw.Draw(im); q = size * S.u * .5
    for c in word: d.text((q, size * S.u * .2), c, 255, font=F, stroke_width=int(bold * S.u)); q += F.getlength(c) + size * S.u * space
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    a = np.array(im); ys, xs = np.where(a > 90); fx, fy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2; sil = cv2.dilate(a, np.ones((int(3 * S.u),) * 2)) if clear else a * 0; S.stamp((a, sil, None, (fx, fy)), x, y)
def border(S, fancy=True):
    """double rule with a surveyor's scale between, north arrow at the top"""
    w, h, u = S.w, S.h, S.u; m = np.ones((h, w), 'f4'); b = int(13 * u); m[b:-b, b:-b] = 0; S.clear(m)
    for a, k in ((3.2, 2.3), (8.0, .7), (13, 1.3)):
        a *= u; q = [(a, a), (w - a, a), (w - a, h - a), (a, h - a)]
        for i in range(4): S.line([q[i], q[(i + 1) % 4]], k, wob=.45, vary=.25)
    for ax in (0, 1):
        n = w if ax == 0 else h; c = round((n - 26 * u) / (26 * u)); L = (n - 26 * u) / c
        for i in range(c + 1):
            p = 13 * u + i * L
            for far in (0, 1):
                e = (h if ax == 0 else w); A, B_ = (8 * u, 13 * u) if not far else (e - 13 * u, e - 8 * u); f = lambda a, b: (a, b) if ax == 0 else (b, a); S.line([f(p, A), f(p, B_)], .7, wob=.1)
                if i % 2 == 0 and i < c: q = np.array([f(p, A + 1.0 * u), f(p + L, A + 1.0 * u), f(p + L, B_ - 1.0 * u), f(p, B_ - 1.0 * u)]) + S.r.normal(0, .25 * u, (4, 2)); cv2.fillPoly(S.ink, [np.int32(q * 16)], 255, cv2.LINE_AA, 4)
    t = np.array([(w / 2, 4 * u), (w / 2 - 9 * u, 25 * u), (w / 2 + 9 * u, 25 * u)]); k = np.zeros((h, w), 'u1')[:int(40 * u)]; cv2.circle(k, (int(w / 2), int(16 * u)), int(17 * u), 255, -1); S.clear(k / 255., 0, 0); cv2.fillPoly(S.ink, [np.int32(t[[0, 1, 2]])], 255, cv2.LINE_AA); q = np.array([(w / 2 + 1.2 * u, 10 * u), (w / 2 + 1.2 * u, 23 * u), (w / 2 + 6.5 * u, 23 * u)]); cv2.fillPoly(S.ink, [np.int32(q)], 0, cv2.LINE_AA); S.line([(w / 2 - 14 * u, 27.5 * u), (w / 2 + 14 * u, 27.5 * u)], .9)
def finish(S, tint):
    """rough edges, ink that is thicker here and thinner there; two times too big -> right size. tint: (h, w, 4) float wash at the final size"""
    h, w = S.h // 2, S.w // 2; u = S.u; jx = (noise(S.h, S.w, 2.6 * u, S.seed + 31, 2) - .5) * .55 * u; jy = (noise(S.h, S.w, 2.6 * u, S.seed + 32, 2) - .5) * .55 * u; Y, X = np.mgrid[0:S.h, 0:S.w].astype('f4'); X += jx; Y += jy; out = []
    for L in (S.ink, S.teal): out.append(cv2.resize(cv2.remap(L, X, Y, cv2.INTER_LINEAR), (w, h), interpolation=cv2.INTER_AREA).astype('f4') / 255)
    del X, Y, jx, jy; b, t = out; d = .74 + .26 * ss(.3, .62, noise(h, w, 20 * u / 2, S.seed + 33, 3)); gr = noise(h, w, 2.2, S.seed + 34, 1); a = np.clip(np.maximum(b, t) * (d - .10 * gr), 0, 1); k = (t > b)[..., None]; pool = ss(.35, .75, noise(h, w, 9 * u / 2, S.seed + 35, 2))[..., None]; col = np.where(k, TEAL, INK * (1 - pool) + DARK * pool)
    ink = np.dstack([col, a * 255]).astype('u1'); return ink, tint
def compose(pap, ink, wash):
    a = wash[..., 3:4].astype('f4') / 255; c = pap * (1 - a) + pap / 255 * wash[..., :3].astype('f4') * a; b = ink[..., 3:4].astype('f4') / 255; k = ink[..., :3].astype('f4'); return np.clip(c * (1 - b) + (k * .82 + c * k / 255 * .18) * b, 0, 255).astype('u1')
def save(name, ink, wash, pap):
    os.makedirs(OUT, exist_ok=True); full = compose(pap, ink, wash); W = lambda f, x, q=None: cv2.imwrite(OUT + f, cv2.cvtColor(x, cv2.COLOR_RGBA2BGRA if x.shape[2] == 4 else cv2.COLOR_RGB2BGR), q or []); h, w = ink.shape[:2]; H = lambda x: cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    W(name + '_ink.png', ink); W(name + '_wash.png', wash); W(name + '_full.jpg', full, [1, 95]); W(name + '_ink_2k.png', H(ink)); W(name + '_wash_2k.png', H(wash)); W(name + '_full_2k.jpg', H(full), [1, 94]); print(name, w, h, flush=True)
# ------------------------------------------------------------------ the lands
class Wash:
    """thin colour, layer over layer (multiply), with the darker rims and blooms of a real wash"""
    def __init__(s, h, w, seed): s.h, s.w, s.seed = h, w, seed; s.T = np.ones((h, w, 3), 'f4'); s.k = 0; s.u = max(h, w) / 1000; s.n = noise(h, w, 42 * s.u, seed + 40, 5, .6); s.g = noise(h, w, 2.4, seed + 41, 2)
    def lay(s, m, rgb, k=.6, rim=.35, soft=1.2):
        m = m.astype('f4'); m = cv2.resize(m, (s.w, s.h), interpolation=cv2.INTER_LINEAR) if m.shape != (s.h, s.w) else m; m = cv2.GaussianBlur(m, (0, 0), soft * s.u); w = (noise(s.h, s.w, 14 * s.u, s.seed + 50 + s.k, 3) - .5) * .5; m = ss(.35, .65, m + w * (m > .02) * (m < .98)); s.k += 1
        e = np.clip(m - cv2.GaussianBlur(m, (0, 0), 2.6 * s.u), 0, 1) * 2; a = m * (.62 + .55 * (s.n if s.k % 2 else 1 - s.n)) + rim * e * m - .10 * m * s.g; s.T *= 1 - np.clip(a, 0, 1.3)[..., None] * k * (1 - np.array(rgb, 'f4') / 255)
    def rgba(s): T = np.clip(s.T, .02, 1); a = np.clip((1 - T.min(2)) * 1.6, 0, 1); a = np.maximum(a, 1e-3); c = 1 - (1 - T) / a[..., None]; return np.dstack([np.clip(c, 0, 1) * 255, a * 255]).astype('u1')
def up(a, k, h, w, blur=0., cubic=True):
    """a one-metre grid as a big picture: cell (i, j) covers i..i+1 metres"""
    a = a.astype('f4'); a = cv2.GaussianBlur(a, (0, 0), blur) if blur else a; M = np.array([[1 / k, 0, -.5], [0, 1 / k, -.5]], 'f4'); return cv2.warpAffine(a, M, (w, h), flags=(cv2.INTER_CUBIC if cubic else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def trace(m, k, sm=2.2, minlen=8):
    """outlines of a picture of truth values drawn at 4 samples a metre -> smooth pixel lines"""
    m = cv2.copyMakeBorder(m.astype('u1'), 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0) if 0 else m.astype('u1'); C, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); out = []; H, W = m.shape
    for c in C:
        c = c[:, 0].astype('f8') + .5
        if len(c) < minlen: continue
        n = len(c); g = int(sm * 4) * 2 + 1; x = np.arange(g) - g // 2; w = np.exp(-(x / (sm * 1.6)) ** 2 / 2); w /= w.sum(); e = np.concatenate([c[-g:], c, c[:g]]); q = np.stack([np.convolve(e[:, i], w, 'same')[g:-g] for i in (0, 1)], 1); edge = (c[:, 0] < 2) | (c[:, 1] < 2) | (c[:, 0] > W - 2) | (c[:, 1] > H - 2); out.append((np.concatenate([q, q[:1]]) * k / 4, np.r_[edge, edge[:1]]))
    return out
def runs(ok, least=4):
    ok = np.asarray(ok); d = np.diff(np.r_[0, ok.astype(int), 0]); a, b = np.where(d == 1)[0], np.where(d == -1)[0]; return [(i, j) for i, j in zip(a, b) if j - i >= least]
def bil(a, x, y):
    """grid value at metres (x, y)"""
    return cv2.remap(a.astype('f4'), (np.asarray(x, 'f4') - .5).reshape(1, -1), (np.asarray(y, 'f4') - .5).reshape(1, -1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0] if len(x) < 32000 else np.concatenate([bil(a, x[i:i + 30000], y[i:i + 30000]) for i in range(0, len(x), 30000)])
_TRI = None
def flora(D, G):
    """where the game's plants stand: [(kind, x, z, height)]"""
    global _TRI
    import glob
    if _TRI is None:
        _TRI = {}
        for f in glob.glob(W0 + '/readers/models/out/all/*/model.json'):
            for g in json.load(open(f))['geos'].values(): _TRI.setdefault(g['index']['n'] // 3 if g['index'] else next(iter(g['attrs'].values()))['n'] // 3, f.split('/')[-2])
    out = []
    for m in D.meshes():
        if m['kind'] not in ('baked',) or m['who']: continue
        I = D.instances(m); key = m['material'].get('key') or ''
        if I is not None:
            lo, hi = m['P'].min(0), m['P'].max(0); h = np.linalg.norm(I[:, :3, 1], axis=1) * (hi[1] - lo[1]); k = _TRI.get(len(m['T']), '?'); out += [(k, a[0, 3], a[2, 3], q) for a, q in zip(I, h)]
        elif 'planted' in key:
            P = m['P'][m['T']].mean(1); x, z = P[:, 0], P[:, 2]; q = (x > 0) & (z > 0) & (x < D.W) & (z < D.D); P = P[q]; hh = P[:, 1] - bil(G, P[:, 0], P[:, 2]); t = np.full((D.D, D.W), 0., 'f4'); np.maximum.at(t, (P[:, 2].astype(int), P[:, 0].astype(int)), hh); t = cv2.GaussianBlur(t, (0, 0), 1.2); pk = (t == cv2.dilate(t, np.ones((7, 7)))) & (t > .7); kk = 'palm' if 'palms' in key else 'willowish' if 'mere' in key else 'tree'; out += [(kk, x + .5, z + .5, t[z, x] * 1.7) for z, x in zip(*np.where(pk))]
    return out
def amber(c): h = cv2.cvtColor(c, cv2.COLOR_RGB2HSV); q = (h[..., 0] > 26) & (h[..., 0] < 95); h[..., 0] = np.where(q, 8 + (h[..., 0].astype(int) * 7) % 14, h[..., 0]); h[..., 1] = np.where(q, np.maximum(h[..., 1], 170), h[..., 1]); return cv2.cvtColor(h, cv2.COLOR_HSV2RGB)
LAND = {   # colours of the ground kinds, the wood on the rim, the big pictures (view, x, z, metres high on the paper, flip), title, rose
 'windmill-rise': dict(sand=(2,), rail=(), green=(1, 6), stone=(4,), wood=(), glow=(), greens=(184, 202, 136), rock=(206, 180, 140), rim=('oak', 'pine', 'oak', 'birch'), trees=('oak', 'birch'),
    big=[('windmill', 90, 105, 46, 0), ('cottage', 22, 196, 21, 0), ('ruin_tower', 147, 73, 24, 0), ('drawbridge', 84.5, 24, 15, 0), ('well', 40, 184, 7, 0), ('haystack', 118, 158, 7, 0), ('scarecrow', 110, 148, 9, 0), ('ruin_wall', 104, 172, 9, 0)], title=(.235, .083, 27), rose=(.885, .905, 74), extra=[]),
 'conch-cove-1': dict(sand=(2, 5), rail=(), green=(1, 6), stone=(4,), wood=(), glow=(), greens=(176, 204, 136), rock=(222, 190, 140), rim=('coconutpalm', 'leaningpalm', 'youngpalm', 'coconutpalm'), trees=('coconutpalm', 'leaningpalm'),
    big=[('greatarch', 108, 31, 27, 0), ('watermill', 142, 141, 32, 0), ('archbridge', 112, 157, 15, 0), ('clam', 201, 279, 17, 0), ('ruin_gate', 70.5, 213, 16, 0), ('shellback', 166, 240, 12, 1), ('conchpost', 40, 262, 11, 0), ('bucketlift', 190, 128, 20, 0)], title=(.30, .935, 28), rose=(.665, .925, 70), extra=[('dragon', 128, 270, 40)]),
 'mirrormere': dict(sand=(2,), rail=(), green=(1, 6), stone=(4,), wood=(5,), glow=(), greens=(168, 194, 146), rock=(196, 184, 156), rim=('oak', 'willow', 'pine', 'oak'), trees=('willow', 'oak'),
    big=[('belfry', 71, 141, 52, 0), ('willow', 92, 88, 30, 0), ('oak', 192, 211, 28, 0), ('ruin_tower', 126, 61, 20, 0), ('heron', 13, 106, 14, 1), ('frogstone', 46, 200, 13, 0), ('jetty', 163, 107, 12, 0), ('fennimore', 176, 98, 9, 0), ('raft', 112, 176, 8, 0), ('buoy', 104, 205, 8, 0), ('ruin_oak', 220, 118, 12, 0)], title=(.60, .895, 34), rose=(.44, .745, 74), extra=[]),
 'amberfall': dict(sand=(2,), rail=(), green=(), stone=(6,), wood=(), glow=(8,), greens=(226, 176, 98), rock=(204, 156, 104), rim=('oak', 'pine', 'oak', 'birch'), trees=('oak', 'birch'),
    big=[('ambertree', 150, 88, 62, 0), ('rootback', 140, 124, 26, 0), ('callisto', 110.5, 361, 12, 0), ('puffcap', 60, 250, 11, 0), ('ruin_shrooms', 66, 244, 12, 0), ('bramblehog', 214, 262, 11, 1), ('glimmerwing', 214, 62, 15, 0), ('ruin_stump', 288, 266, 13, 0), ('raft', 70, 352, 9, 0)], title=(.615, .955, 34), rose=(.90, .80, 62), extra=[('maze', 118, 200, 122, 84)]),
 'lantern-deep': dict(sand=(), rail=(10,), green=(9,), stone=(8, 12), wood=(), glow=(9, 12), greens=(150, 200, 184), rock=(150, 160, 178), rim=(), trees=(),
    big=[('vault', 126, 71, 46, 0), ('glowcapLantern', 220, 143, 19, 0), ('echo', 212, 48, 26, 0), ('crystals', 196, 128, 16, 0), ('puffcap', 184, 150, 9, 1), ('glowcaps', 74, 121, 16, 0), ('glowcaps', 84.5, 113.5, 15, 1), ('glowcaps', 94, 104.5, 14, 0), ('glowcaps', 103, 97, 13, 1), ('glowcaps', 110.5, 91, 12, 0), ('bounceMushroom', 60, 132, 24, 0)], title=(.36, .815, 34), rose=(.765, .80, 74), extra=[]),
}
def land(name):
    from load_dump import Scene
    C = LAND[name]; D = Scene(W0 + '/readers/levels/dump/' + name); W, Dp = D.W, D.D; L = D.j['land']; g = lambda k: D.arr(L[k]).reshape(Dp, W); G, KD, WET, DECK = [g(k).copy() for k in ('G', 'KD', 'WET', 'DECK')]; k = 2 * LONG / max(W, Dp); w, h = int(round(W * k / 2)) * 2, int(round(Dp * k / 2)) * 2; S = Sheet(w, h, sum(map(ord, name))); u = S.u; r = S.r; ku = k / u        # ku: pen units in a metre
    G = G.astype('f4'); q4 = lambda a, b=.55: up(a, 4, Dp * 4, W * 4, b, False); G4 = q4(G, .5); hi = cv2.dilate(G, np.ones((3, 3))); lo = cv2.erode(G, np.ones((3, 3))); drop = hi - lo; Gs = cv2.GaussianBlur(G, (0, 0), 1.1); gx, gz = cv2.Sobel(Gs, -1, 1, 0, ksize=3) / 8, cv2.Sobel(Gs, -1, 0, 1, ksize=3) / 8; wet = WET > 0; wetf = cv2.GaussianBlur(wet.astype('f4'), (0, 0), .6)
    # ---- water: shore, two paler echoes inside, little dashes
    if wet.any():
        W4 = q4(wet, .7) > .5; big = cv2.resize(W4.astype('u1'), (w // 4, h // 4), interpolation=cv2.INTER_NEAREST); dist = cv2.distanceTransform(big, cv2.DIST_L2, 5) * 4 / u
        for c, e in trace(W4, k):
            for a, b in runs(~e): S.line(c[a:b], 1.25, True, wob=.5)
        for lv, wd, keep in ((1.9, .55, .93), (4.4, .45, .72), (7.8, .38, .5)):
            for c, e in trace(dist > lv, 16, 2.2, 20):
                n = len(c); ph = r.random() * 50; ok = np.array([math.sin(i * .061 + ph) + .7 * math.sin(i * .137 + ph * 2) + .5 * math.sin(i * .31) for i in range(n)]) > (.5 - keep) * 3
                for a, b in runs(ok & ~e, 8): S.line(c[a:b] , wd, True, wob=.45, taper=.12)
        A, B_ = [], []; yy = np.arange(3 * u, h, 4.6 * u)
        for j, y in enumerate(yy):
            x = r.uniform(0, 14) * u + (j % 3) * 5 * u
            while x < w: ln = r.uniform(3.5, 9) * u; y1 = y + r.normal() * .5 * u; A.append((x, y1)); B_.append((x + ln, y1 + r.normal() * .22 * u)); x += ln + r.uniform(4.5, 15) * u
        A, B_ = np.array(A), np.array(B_); f = lambda P: dist[np.clip((P[:, 1] / 4).astype(int), 0, dist.shape[0] - 1), np.clip((P[:, 0] / 4).astype(int), 0, dist.shape[1] - 1)]; ok = (np.minimum(f(A), f(B_)) > 3.2) & (r.random(len(A)) < np.clip(1.05 - f((A + B_) / 2) / 90, .5, 1)); S.fast(A[ok], B_[ok], r.uniform(.32, .6, ok.sum()), True)
    # ---- gentle ground: hachures down the slope, dots, tufts
    n = int(W * Dp * 1.7); x, z = r.random(n) * W, r.random(n) * Dp; dx, dz = bil(gx, x, z), bil(gz, x, z); sl = np.hypot(dx, dz); dr = bil(drop, x, z); wt = bil(wetf, x, z); ok = (sl > .05) & (dr < 1.7) & (wt < .1) & (r.random(n) < np.clip(sl * 1.7, 0, .75)); X = np.stack([x, z], 1)[ok] * k; d = -np.stack([dx, dz], 1)[ok] / sl[ok, None]; ln = np.clip(2.2 + 7 * sl[ok], 2, 6)[:, None] * u * r.uniform(.6, 1.2, (ok.sum(), 1)); S.fast(X, X + d * ln + r.normal(0, .2 * u, X.shape), r.uniform(.3, .55, len(X)))
    lit = -dx * .6 - dz * .6; ok = (wt < .05) & (dr < 2.5) & (r.random(n) < np.clip(.035 + 1.3 * np.maximum(lit * -1, 0) + .06 * (noise(Dp, W, 18, 5)[z.astype(int), x.astype(int)] > .55), 0, .6)); S.dots(np.stack([x, z], 1)[ok] * k, r.uniform(.22, .5, ok.sum()))
    kd = KD[z.astype(int), x.astype(int)]; sandy = np.isin(kd, C['sand']); ok = sandy & (wt < .1) & (r.random(n) < .30); S.dots(np.stack([x, z], 1)[ok] * k, r.uniform(.2, .38, ok.sum())); tf = np.where(np.isin(kd, C['green'] or (7,)) & (wt < .02) & (dr < .8) & (r.random(n) < .022 * (1 + (noise(Dp, W, 24, 9)[z.astype(int), x.astype(int)] > .5) * 1.6)))[0]
    for i in tf:
        p = np.array([x[i], z[i]]) * k; m = r.integers(3, 6)
        for j in range(m): a = -math.pi / 2 + (j - (m - 1) / 2) * .28 + r.normal() * .08; S.line([p + [(j - m / 2) * .7 * u, 0], p + [(j - m / 2) * .8 * u + math.cos(a) * 3 * u, math.sin(a) * r.uniform(2, 3.6) * u]], .5, taper=.9, wob=.1)
    # ---- paths and rails
    if C['sand'][:1] == (2,):
        for c, e in trace((q4(KD == 2, .8) > .45) & ~(q4(wet, .7) > .5), k, 3.):
            s_ = r.uniform(5, 8); L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))] / u; ok = (L_ % 6.4 < 4.3) & ~e
            for a, b in runs(ok, 2): S.line(c[a:b], .62, wob=.25)
    if C['rail']:
        m = q4(np.isin(KD, C['rail']), .7) > .5; dd = cv2.distanceTransform(m.astype('u1'), cv2.DIST_L2, 5)
        for c, e in trace(m, k, 3.):
            S.line(c, .8, wob=.2); L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))] / u; t = np.gradient(c, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; no = np.stack([-t[:, 1], t[:, 0]], 1); idx = np.searchsorted(L_, np.arange(0, L_[-1], 3.2)); idx = idx[idx < len(c)]; P = c[idx]; I = no[idx]; sg = np.where(m[np.clip(((P + I * k * .6)[:, 1] * 4 / k).astype(int), 0, m.shape[0] - 1), np.clip(((P + I * k * .6)[:, 0] * 4 / k).astype(int), 0, m.shape[1] - 1)], 1, -1)[:, None]; S.fast(P - I * sg * .9 * u, P + I * sg * k * 1.6, .9)
    # ---- bridges and boards
    dk = (q4(DECK > 0, .35) > .5).astype('u1'); cn, lab, st, _ = cv2.connectedComponentsWithStats(dk)
    for i in range(1, cn):
        if st[i][4] < 24 or st[i][4] > 16 * 700: continue
        m = lab == i; M8 = cv2.warpAffine(m.astype('f4'), np.array([[4 / k, 0, -.5], [0, 4 / k, -.5]], 'f4'), (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) if st[i][4] * (k / 4) ** 2 < 3e7 else None; S.clear(M8 > .5); (cx, cy), (rw, rh), an = cv2.minAreaRect(np.argwhere(m)[:, ::-1].astype('f4')); a = math.radians(an if rw > rh else an + 90); T = np.array([math.cos(a), math.sin(a)]); fat = st[i][4] > .5 * rw * rh; tmp = np.zeros_like(S.ink)
        if fat and min(rw, rh) < 60:
            ln, wd = max(rw, rh), min(rw, rh); c0 = np.array([cx + .5, cy + .5]) * k / 4; N = np.array([-T[1], T[0]])
            for q in np.arange(-ln / 2 * k / 4, ln / 2 * k / 4, 2.7 * u): p = c0 + T * (q + r.normal() * .2 * u); S.line([p - N * wd * k / 8, p + N * wd * k / 8], .55, wob=.12, on=tmp)
        else:
            for q in np.arange(0, h, 2.9 * u): S.line([(st[i][0] * k / 4, q), ((st[i][0] + st[i][2]) * k / 4, q)], .5, wob=.15, on=tmp) if st[i][1] * k / 4 < q < (st[i][1] + st[i][3]) * k / 4 else None
        S.ink = np.maximum(S.ink, (tmp * (M8 > .5)).astype('u1')); del tmp
        for c, e in trace(m, k, 1.6): S.line(c, 1.1, wob=.3)
    # ---- cliffs: a heavy line along the top edge, strokes that fall down the face
    top = int(G.max()) + 1; HA, HB, HW, TA, TB = [], [], [], [], []
    for lv in np.arange(math.floor(G.min()) + 1., top, 2.):
        for c, e in trace(G4 > lv, k, 1.7, 14):
            X, Z = c[:, 0] / k, c[:, 1] / k; a, b = bil(hi, X, Z), bil(drop, X, Z); ok = (b > 1.8) & (a > lv) & (a <= lv + 2.0) & ~e; ok = cv2.morphologyEx(ok.astype('u1')[None], cv2.MORPH_CLOSE, np.ones((1, 9)))[0] > 0
            gn = np.stack([bil(gx, X, Z), bil(gz, X, Z)], 1); gn = -gn / np.maximum(np.hypot(*gn.T), 1e-4)[:, None]; L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))] / u
            for i, j in runs(ok, 10):
                S.line(c[i:j], 1.25 + .16 * float(np.clip(np.median(b[i:j]), 2, 12)) ** 1., wob=.95, vary=.5, taper=.03); s0 = L_[i]
                while s0 < L_[j - 1]:
                    q = int(np.searchsorted(L_, s0)); q = min(q, j - 1); dn = gn[q]; f = max(dn[1], 0); deep = float(np.clip(b[q], 2, 16)); ln = (1.6 + deep * (.35 + .85 * f)) * r.uniform(.45, 1.25); v = dn * (1 - .55 * f) + np.array([0, 1]) * .55 * f + r.normal(0, .10, 2); p = c[q] + dn * .4 * u; (TA if wt is None else HA).append(p); HB.append(p + v * ln * u); HW.append(r.uniform(.42, .85)); s0 += r.uniform(.9, 2.3) * (1.25 - .45 * f)
                    if f > .55 and deep > 4 and r.random() < .10: o = p + np.array([0, 1]) * r.uniform(.3, .9) * deep * .9 * u; HA.append(o); HB.append(o + np.array([r.uniform(2, 5), r.normal() * .5]) * u); HW.append(.6)
    A, B_, wd = np.array(HA), np.array(HB), np.array(HW)
    for f0, f1, m in ((0, .55, 1.), (.55, 1., .6)): S.fast(A + (B_ - A) * f0, A + (B_ - A) * f1, wd * m)
    # ---- drawn things, from north to south
    pl = []; F = flora(D, G); occ = [(b[1], b[2], b[3] * .42) for b in C['big']]; ttl = C['title']; rs = C['rose']
    def free(x, z, m=0.): X, Z = x * ku, z * ku; W_, H_ = w / u, h / u; return all(abs(x - a) > c + m or z - b > 2 + m or b - z > 2 * c for a, b, c in occ) and not (abs(X - ttl[0] * W_) < ttl[2] * len(NAMES[name]) * .36 and abs(Z - ttl[1] * H_) < ttl[2] * 1.0) and math.hypot(X - rs[0] * W_, Z - rs[1] * H_) > rs[2] * .62
    import collections; print(name, collections.Counter(f[0] for f in F).most_common(20), flush=True)
    big_kinds = {'oak', 'pine', 'willow', 'birch', 'coconutpalm', 'leaningpalm', 'youngpalm', 'banana'}; low = {'hibiscusbush', 'bush', 'fern', 'cattails', 'rock', 'boulder'}; got = []
    for kd_, x, z, hh in F:
        t = kd_ if kd_ in big_kinds | low else {'palm': 'coconutpalm', 'willowish': 'willow', 'tree': C['trees'][len(got) % 2] if C['trees'] else None}.get(kd_)
        if t is None: continue
        s_ = float(np.clip(hh, 2.5, 11)) if t in big_kinds else float(np.clip(hh, .8, 3)) * .8; H_ = max(s_ * ku * 1.05, 11. if t in big_kinds else 4.5); sep = H_ * (.36 if t in big_kinds else .8) / ku
        if any(abs(x - a) < sep and abs(z - b) < sep * .6 for a, b in got) or not free(x, z, .5) or x * ku < 20 or z * ku < 24 or x > W - 18 / ku or z > Dp - 14 / ku: continue
        got.append((x, z)); pl.append((z, t, x, H_, r.random() < .5))
    if name == 'mirrormere':
        for _ in range(900):
            x, z = r.random() * W, r.random() * Dp
            if DECK[int(z), int(x)] and x < 90 and z > 160 and all(math.hypot(x - a, (z - b) * 1.5) * ku > 13 for a, b in got) and free(x, z, 1): got.append((x, z)); pl.append((z, 'lilypad', x, r.uniform(7, 11), r.random() < .5))
    if C['rim']:                          # the woods beyond, all along the rim
        rimm = (KD == 0) & ~wet & (G > G.max() * .30) if name != 'amberfall' else (KD == 0); st_ = (8.2 if 'oak' in C['rim'] else 11.5) / ku
        for z in np.arange(16 / ku, Dp - 12 / ku, st_ * .62):
            for x in np.arange(16 / ku, W - 14 / ku, st_):
                x1, z1 = x + r.uniform(-.4, .4) * st_ + (int(z / st_ / .62) % 2) * st_ / 2, z + r.uniform(-.25, .25) * st_
                if x1 < W - 14 / ku and z1 < Dp - 1 and rimm[int(min(z1, Dp - 1)), int(min(x1, W - 1))] and free(x1, z1) and r.random() < .93: pl.append((z1, C['rim'][r.integers(0, len(C['rim']))], x1, r.uniform(12, 18) * (1 if 'oak' in C['rim'] else 1.25), r.random() < .5))
        q = noise(Dp, W, 30, 77, 2)       # copses on the open ground
        if name in ('windmill-rise', 'mirrormere', 'amberfall'):
            for _ in range(700):
                x, z = r.random() * W, r.random() * Dp; i, j = int(z), int(x)
                if q[i, j] > .56 and WET[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3].max() == 0 and drop[i, j] < .9 and KD[i, j] in (1, 6, 7) and free(x, z, 1) and all(math.hypot(x - a, (z - b) * 1.6) * ku > 9 for a, b in got) and 18 < x * ku < w / u - 18 and 26 < z * ku < h / u - 14: got.append((x, z)); pl.append((z, C['trees'][int(r.random() < .3)], x, r.uniform(12, 19), r.random() < .5))
    if name == 'amberfall':               # the giants
        m = np.zeros((Dp, W), 'u1')
        for q in D.meshes():
            if q['material'].get('key') == 'forestpiece' and not q['who']:
                P = q['P'][q['T']].mean(1); x, z = P[:, 0], P[:, 2]; s_ = (x > 1) & (z > 1) & (x < W - 1) & (z < Dp - 1); P = P[s_]; hh = P[:, 1] - bil(G, P[:, 0], P[:, 2]); s_ = (hh > 8) & (hh < 16); np.add.at(m, (P[s_, 2].astype(int), P[s_, 0].astype(int)), 1)
        m = cv2.morphologyEx((m > 0).astype('u1'), cv2.MORPH_CLOSE, np.ones((9, 9), 'u1')); cn, lab, st, ce = cv2.connectedComponentsWithStats(m); gi = [(ce[i][0], ce[i][1], math.sqrt(st[i][4] / 3.14)) for i in range(1, cn) if 14 < st[i][4] < 330 and st[i][2] < 26 and st[i][3] < 26]; print('giants', len(gi))
        pl = [q for q in pl if all(abs(q[2] - a) > c + 7 or not -26 < q[0] - b < 4 for a, b, c in gi)]
        for a, b, c in gi:
            if math.hypot(a - 150, b - 70) > 24: pl.append((b + c * .5, 'ambertrunk', a, float(np.clip(c * 8, 36, 50)) * ku, r.random() < .5))
    for b in C['big']: pl.append((b[2], b[0], b[1], b[3] * ku, bool(b[4])))
    if name == 'lantern-deep':            # solid rock round the cave: crossed strokes; glowcaps in the moss
        m = (KD == 7) & (G > 6); n = 26000; x, z = r.random(n) * W, r.random(n) * Dp; ok = m[z.astype(int), x.astype(int)]; P = np.stack([x, z], 1)[ok] * k; a = np.where(noise(Dp, W, 26, 3)[z.astype(int), x.astype(int)][ok] > .5, .7, -.6) + r.normal(0, .1, ok.sum()); v = np.stack([np.cos(a), np.sin(a)], 1) * r.uniform(2.5, 6, ok.sum())[:, None] * u; S.fast(P - v, P + v, r.uniform(.35, .7, len(P)))
        for m_, kinds, nn, hh in ((KD == 9, ('glowcaps', 'fern', 'puffcap', 'glowcaps'), 60, (9, 20)), (KD == 8, ('crystals', 'rock', 'glowcaps', 'crystals', 'echo'), 70, (9, 20))):
            for _ in range(nn * 12):
                x, z = r.random() * W, r.random() * Dp; i, j = int(z), int(x)
                if nn and m_[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4].all() and not wet[i, j] and drop[i, j] < 1 and free(x, z, 2) and all(math.hypot(x - a, z - b) * ku > 21 for a, b in got) and z * ku > 34 and 20 < x * ku < w / u - 20: got.append((x, z)); pl.append((z, kinds[r.integers(0, len(kinds))], x, r.uniform(*hh), r.random() < .5)); nn -= 1
    for q in C['extra']:
        if q[0] == 'maze':                # the bramble maze
            pass
    for z, t, x, H_, fl in sorted(pl, key=lambda q: q[0]):
        H_ = round(H_ / 1.5) * 1.5 if H_ < 60 else H_
        try: st = engrave(t, H_ * u, u, seed=int(r.integers(0, 3)) if H_ < 60 else 0, flip=fl, hatch=.9)
        except FileNotFoundError: print('no view', t); continue
        if name == 'amberfall' and t in ('oak', 'birch', 'willow', 'bush', 'coconutpalm'): st = (st[0], st[1], amber(st[2]), st[3])
        S.stamp(st, x * k, z * k)
        if H_ > 26:                       # a little ground under the big ones
            wd = (st[0].shape[1] / 2 - 3 * u); y = z * k + .03 * H_ * u
            for j in range(int(wd * 2 / u / 3.2)): a = -wd + r.random() * 2 * wd; o = np.array([x * k + a, y + r.uniform(-.4, 1.8) * u + (1 - (a / wd) ** 2) * 2 * u]); S.line([o, o + [r.uniform(3, 8) * u, r.normal() * .4 * u]], .6, taper=.3, wob=.2)
    # ---- wash
    WS = Wash(h // 2, w // 2, S.seed); kk = lambda a, b=.8: up(a, k / 2, h // 2, w // 2, b, False); d1 = (~wet).astype('f4')
    WS.lay(kk(wet), (134, 184, 178), .82, .55); WS.lay(kk(wet & (cv2.distanceTransform(wet.astype('u1'), cv2.DIST_L2, 3) > 5)), (136, 190, 190), .42, .1, 5)
    for ids, col, s_ in ((C['green'], C['greens'], .66), (C['sand'], (236, 206, 140), .55), (C['stone'], (180, 164, 140), .5), (C['wood'], (170, 132, 88), .6), (C['glow'], (196, 160, 150) if name == 'amberfall' else (140, 214, 200), .4)):
        if ids: WS.lay(kk(np.isin(KD, ids) & ~wet), col, s_)
    if name == 'amberfall': WS.lay(kk((KD == 7) & ~wet), C['greens'], .55); WS.lay(kk((KD == 3) & ~wet), (190, 180, 110), .5)
    if name == 'lantern-deep': WS.lay(kk((KD == 7)), (104, 116, 146), .72); WS.lay(kk((KD == 8) & ~wet), (136, 152, 188), .62)
    hi_ = (G > np.percentile(G, 72)) & ~wet; WS.lay(kk(hi_, 2.), (222, 196, 150), .35, .2, 6); WS.lay(kk((KD == 0) & ~wet, 1.), C['greens'], .5)
    sh = np.clip((gx * .55 + gz * .62) * -1.1, 0, 1) * (~wet); sh = np.maximum(sh, np.clip(drop / 7, 0, 1) * (gz < 0) * .75); T = kk(sh, .7)[..., None] * (.75 + .5 * WS.n[..., None]); WS.T *= 1 - np.clip(T, 0, 1) * .62 * (1 - np.array([150, 112, 72], 'f4') / 255)
    LX = WS.T
    for x0, y0, col, sil in S.tints:
        a, b = x0 // 2 + 1, y0 // 2 + 1; q = cv2.resize(col, (col.shape[1] // 2, col.shape[0] // 2), interpolation=cv2.INTER_AREA).astype('f4') / 255; m = cv2.resize(sil, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_AREA).astype('f4')[..., None] / 255; hh, ww = min(q.shape[0], LX.shape[0] - b), min(q.shape[1], LX.shape[1] - a)
        if hh > 0 and ww > 0 and a >= 0 and b >= 0: q, m = q[:hh, :ww], m[:hh, :ww]; q = np.clip(q / np.maximum(q.max(2, keepdims=True), .3) * .55 + q ** .6 * .45, 0, 1); LX[b:b + hh, a:a + ww] = LX[b:b + hh, a:a + ww] * (1 - m) + m * (1 - (1 - q) * .62 * (.8 + .35 * WS.n[b:b + hh, a:a + ww, None]))
    # ---- lettering, rose, frame
    W_ = lambda f: f * w; tw = ttl[2] * len(NAMES[name]) * .60 + 60; sc = doodle(SCROLL, tw * u, u); s2 = [cv2.resize(q, None, fx=1, fy=ttl[2] * 3.0 * u / sc[0].shape[0], interpolation=cv2.INTER_AREA) for q in sc[:2]]; hh = s2[0].shape[0]; S.stamp((s2[0], s2[1], None, (s2[0].shape[1] / 2, hh / 2)), ttl[0] * w, ttl[1] * h); text(S, NAMES[name], ttl[0] * w, ttl[1] * h - ttl[2] * .05 * u, ttl[2], rot=2.6, clear=False, bold=.25)
    ro = doodle(ROSE, rs[2] * u, u); S.stamp((ro[0], ro[1], None, (ro[0].shape[1] / 2, ro[0].shape[0] / 2)), rs[0] * w, rs[1] * h); text(S, 'N', rs[0] * w, rs[1] * h - rs[2] * .60 * u, 11, clear=True)
    m = np.zeros((h // 2, w // 2), 'f4')
    for a, b, x, y in ((s2[1], None, ttl[0], ttl[1]), (ro[1], None, rs[0], rs[1])):
        q = cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2)).astype('f4') / 255; X, Y = int(x * w / 2 - q.shape[1] / 2), int(y * h / 2 - q.shape[0] / 2); X, Y = max(X, 0), max(Y, 0); z_ = m[Y:Y + q.shape[0], X:X + q.shape[1]]; m[Y:Y + q.shape[0], X:X + q.shape[1]] = np.maximum(z_, q[:z_.shape[0], :z_.shape[1]])
    WS.T = 1 - (1 - WS.T) * (1 - .86 * m[..., None]); border(S); b = int(6.5 * u); WS.T[:b] = WS.T[-b:] = WS.T[:, :b] = WS.T[:, -b:] = 1.
    ink, _ = finish(S, None); wash = WS.rgba(); save(name, ink, wash, paper(h // 2, w // 2, S.seed + 60)); return S
# ------------------------------------------------------------------ the lands nobody has surveyed yet: simple vignettes from Christopher's own pictures
def artpen(f, box, H, u):
    """a painted picture as pen lines and thin colour"""
    im = cv2.imread(EPIC + f)[..., ::-1]; x0, y0, x1, y1 = box; bg = np.median(im[:12].reshape(-1, 3), 0); im = im[y0:y1, x0:x1]; d = np.abs(im.astype('f4') - bg).max(2); green = bg[1] > 200 and bg[0] < 60; m = ((im[..., 1].astype(int) - np.maximum(im[..., 0], im[..., 2]).astype(int) < 60) if green else d > 34).astype('u1'); cn, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5)))); m = np.isin(lab, [i for i in range(1, cn) if st[i][4] > 60]).astype('u1')
    if green: im = im.copy(); im[..., 1] = np.minimum(im[..., 1], np.maximum(im[..., 0], im[..., 2]).astype(int) + 24).astype('u1')
    k = H / (y1 - y0); w = int((x1 - x0) * k); im = cv2.resize(im, (w, int(H)), interpolation=cv2.INTER_CUBIC); m = (cv2.resize(m.astype('f4'), (w, int(H)), interpolation=cv2.INTER_LINEAR) > .5).astype('u1'); g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype('f4'); g[m == 0] = g[m > 0].mean(); e = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(int(q), 1),) * 2)
    ln = ss(5, 20, cv2.GaussianBlur(g, (0, 0), 1.5 * u) - cv2.GaussianBlur(g, (0, 0), .28 * u)); c = cv2.dilate(cv2.Canny(cv2.GaussianBlur(g, (0, 0), .5 * u).astype('u1'), 30, 75), e(.4 * u)) / 255.; out = (cv2.dilate(m, e(1.6 * u)) - cv2.erode(m, e(1. * u))) * 1.; Y, X = np.mgrid[0:g.shape[0], 0:g.shape[1]].astype('f4'); q = (X + Y * .8 + noise(*g.shape, 12 * u, 3, 2) * 4 * u) / (2.2 * u); hat = (abs(q - np.floor(q) - .5) * 2 < .1 + .4 * ss(120, 40, cv2.GaussianBlur(g, (0, 0), u))) * (cv2.GaussianBlur(g, (0, 0), u) < 118); ink = np.maximum(np.maximum(ln * .9, c * .7), hat * .75) * cv2.erode(m, e(u)); ink = np.maximum(ink, out); ys, xs = np.where(m > 0)
    return (cv2.GaussianBlur((ink * 255).astype('u1'), (0, 0), .2 * u), cv2.dilate(m, e(2 * u)) * 255, cv2.GaussianBlur(im, (0, 0), 1. * u), ((xs.min() + xs.max()) / 2, ys.max()))
FAR = {
 'bramblewick': dict(art=[('H4_the_guildhall_oak.png', (60, 0, 570, 645), .50, .56, 420), ('K5_village_kit.png', None, 0, 0, 0)], tone=(222, 186, 116), stamps=[('oak', 26, 24), ('birch', 20, 12), ('haystack', 10, 5)], sea=False),
 'galecrest': dict(art=[('B12_pinned_far_landmarks.png', (655, 75, 1220, 560), .5, .50, 420), ('H7_the_weathercock_mill.png', (50, 10, 545, 985), .20, .80, 200)], tone=(190, 206, 196), stamps=[('pine', 16, 14)], sea=True),
 'meridian-vault': dict(art=[('K9_vault_kit.png', (814, 660, 1250, 1018), .50, .60, 330), ('C11_the_gnomon.png', None, 0, 0, 0)], tone=(220, 196, 146), stamps=[('rock', 11, 26), ('boulder', 14, 12), ('ruin_wall', 22, 5), ('ruin_gate', 40, 3)], sea=False),
 'starwatch-peak': dict(art=[('B12_pinned_far_landmarks.png', (40, 75, 615, 560), .5, .50, 440), ('H5_the_observatory.png', (15, 140, 490, 810), .78, .82, 170)], tone=(190, 204, 216), stamps=[('pine', 20, 44)], sea=False)}
def far(name):
    C = FAR[name]; h, w = 2 * LONG, 2 * 3392 ; S = Sheet(w, h, sum(map(ord, name))); u = S.u; r = S.r; n = noise(h // 8, w // 8, 420 * u / 8, S.seed, 5, .55); Y, X = np.mgrid[0:h // 8, 0:w // 8].astype('f4'); d = np.hypot((X / (w / 8) - .5) * 1.05, (Y / (h / 8) - .52)); L = (n + .62 - d * 1.55 > .5).astype('u1'); L[:4] = L[-4:] = 0; L[:, :4] = L[:, -4:] = 0; dist = cv2.distanceTransform(1 - L, cv2.DIST_L2, 5) * 8 / u; land_ = cv2.resize(L.astype('f4'), (w // 2, h // 2))
    for c, e in trace(L, 32, 1.6, 60): S.line(c, 1.7, wob=.7, vary=.5)
    for lv, q in ((2.4, .5), (5.4, .4), (9, .35)):
        for c, e in trace(dist > lv, 32, 1.6, 60):
            ok = np.sin(np.arange(len(c)) * .09 + lv * 5) + .6 * np.sin(np.arange(len(c)) * .23) > -.6
            for a, b in runs(ok & ~e, 5): S.line(c[a:b], q, not C['sea'], wob=.5, taper=.15)
    if not C['sea']:
        A = np.stack([r.random(4200) * w, r.random(4200) * h], 1); A[:, 1] = np.round(A[:, 1] / (5 * u)) * 5 * u + r.normal(0, .5 * u, 4200); q = dist[(A[:, 1] / 8).astype(int).clip(0, h // 8 - 1), (A[:, 0] / 8).astype(int).clip(0, w // 8 - 1)] > 12; A = A[q]; S.fast(A, A + np.stack([r.uniform(4, 9, len(A)) * u, r.normal(0, .3 * u, len(A))], 1), .5, True)
    else:                                  # a sea of cloud: rows of curls
        for y in np.arange(40 * u, h - 20 * u, 17 * u):
            x = r.uniform(0, 40) * u
            while x < w:
                R_ = r.uniform(7, 15) * u
                if dist[int(min(y / 8, h // 8 - 1)), int(min(x / 8, w // 8 - 1))] > 11 and r.random() < .62: a = np.linspace(math.pi * 1.02, math.pi * 2.15, 14); S.line(np.stack([x + np.cos(a) * R_, y + np.sin(a) * R_ * .62], 1), .8, True, taper=.2); S.line(np.stack([x + R_ * 1.4 + np.cos(a) * R_ * .6, y + np.sin(a) * R_ * .4], 1), .6, True, taper=.2)
                x += r.uniform(2.2, 4.5) * R_
    pl = []; Wn, Hn = w / u, h / u; at = [(a[2] * Wn, a[3] * Hn + a[4] * .4, a[4]) for a in C['art'] if a[1]]; got = []
    for kind, H_, cnt in C['stamps']:
        for _ in range(cnt * 40):
            x, y = r.random() * Wn, r.random() * Hn
            if L[int(y * u / 8), int(x * u / 8)] and L[int(min(y * u / 8 + 8, h // 8 - 1)), int(x * u / 8)] and all(abs(x - a) > c * .46 + H_ * .4 or y > b + H_ or y < b - c - 6 for a, b, c in at) and all(math.hypot(x - a, (y - b) * 1.5) > H_ * .9 for a, b in got) and y < Hn * .93 and cnt > 0: got.append((x, y)); pl.append((y, lambda k=kind, s_=H_ * r.uniform(.85, 1.2): engrave(k, round(s_) * u, u, flip=r.random() < .5), x)); cnt -= 1
    for a in C['art']:
        if a[1]: pl.append((a[3] * Hn + a[4] * .40, lambda a=a: artpen(a[0], a[1], a[4] * u, u), a[2] * Wn))
    for y, f, x in sorted(pl, key=lambda q: q[0]): S.stamp(f(), x * u, y * u)
    ti = NAMES[name]; tw = 34 * len(ti) * .60 + 60; sc = doodle(SCROLL, tw * u, u); s2 = [cv2.resize(q, None, fx=1, fy=100 * u / sc[0].shape[0], interpolation=cv2.INTER_AREA) for q in sc[:2]]; hh = s2[0].shape[0]; S.stamp((s2[0], s2[1], None, (s2[0].shape[1] / 2, hh / 2)), .5 * w, .115 * h); text(S, ti, .5 * w, .115 * h - 2 * u, 34, rot=2.6, clear=False, bold=.25); ro = doodle(ROSE, 70 * u, u); S.stamp((ro[0], ro[1], None, (ro[0].shape[1] / 2, ro[0].shape[0] / 2)), .10 * w if name != 'galecrest' else .88 * w, .90 * h); border(S)
    WS = Wash(h // 2, w // 2, S.seed); WS.lay(land_, C['tone'], .8, .5); WS.lay(1 - land_, (134, 184, 178) if not C['sea'] else (196, 208, 214), .75, .5); sl = noise(h // 2, w // 2, 90 * u, 9, 4); WS.lay((land_ > .5) & (sl > .54), (190, 190, 130) if name != 'starwatch-peak' else (222, 230, 236), .4, .2, 4)
    for x0, y0, col, sil in S.tints:
        a, b = max(x0 // 2, 0), max(y0 // 2, 0); q = cv2.resize(col, (col.shape[1] // 2, col.shape[0] // 2), interpolation=cv2.INTER_AREA).astype('f4') / 255; m = cv2.resize(sil, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_AREA).astype('f4')[..., None] / 255; T = WS.T[b:b + q.shape[0], a:a + q.shape[1]]; q, m = q[:T.shape[0], :T.shape[1]], m[:T.shape[0], :T.shape[1]]; T[:] = T * (1 - m) + m * (1 - (1 - q) * .72)
    b = int(6.5 * u); WS.T[:b] = WS.T[-b:] = WS.T[:, :b] = WS.T[:, -b:] = 1.; q = cv2.resize(s2[1], (s2[1].shape[1] // 2, hh // 2)).astype('f4')[..., None] / 255; x0, y0 = int(.25 * w - q.shape[1] / 2), int(.0575 * h - q.shape[0] / 2); T = WS.T[y0:y0 + q.shape[0], x0:x0 + q.shape[1]]; T[:] = 1 - (1 - T) * (1 - .9 * q)
    ink, _ = finish(S, None); pap = paper(h // 2, w // 2, S.seed + 60); wash = WS.rgba(); save(name, ink, wash, pap); f = ink.copy(); f[..., 3] = (f[..., 3] * .42).astype('u1'); W = wash.copy(); W[..., 3] = (W[..., 3] * .10).astype('u1'); cv2.imwrite(OUT + name + '_faint.jpg', compose(pap, f, W)[..., ::-1], [1, 95])
def blank():
    p = paper(4096, 3392, 405, stains=False).astype('u1'); cv2.imwrite(OUT + 'last.jpg', p[..., ::-1], [1, 95]); cv2.imwrite(OUT + 'last_2k.jpg', cv2.resize(p, (1696, 2048), interpolation=cv2.INTER_AREA)[..., ::-1], [1, 95])          # the last sheet, without a stain
    p = paper(4096, 3392, 404).astype('u1'); cv2.imwrite(OUT + 'blank.jpg', p[..., ::-1], [1, 95]); cv2.imwrite(OUT + 'blank_2k.jpg', cv2.resize(p, (1696, 2048), interpolation=cv2.INTER_AREA)[..., ::-1], [1, 95])
ORDER = [[None, 'blank', None], ['galecrest', 'starwatch-peak', 'meridian-vault'], ['amberfall', 'bramblewick', 'lantern-deep'], ['mirrormere', 'windmill-rise', 'conch-cove-1']]
def world(faint=True):
    """the ten sheets on one page, as the Atlas opens"""
    cw, ch, g = 1290, 1130, 26; W, H = 3 * cw + 4 * g + 60, 4 * ch + 5 * g + 60; k = 4096 / H; pg = paper(H, W, 77, .8) * np.array([.86, .80, .70], 'f4'); r = np.random.default_rng(3)
    for j, row in enumerate(ORDER):
        for i, n in enumerate(row):
            if n is None: continue
            f = OUT + (n + ('_faint.jpg' if n in FAR and faint else '_full.jpg') if n != 'blank' else 'blank.jpg'); im = cv2.imread(f)[..., ::-1]; s = min(cw / im.shape[1], ch / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype('f4'); h, w = im.shape[:2]; cx, cy = 30 + g + cw / 2 + i * (cw + g), 30 + g + ch / 2 + j * (ch + g); M = cv2.getRotationMatrix2D((w / 2, h / 2), r.uniform(-1.1, 1.1), 1); M[:, 2] += [cx - w / 2, cy - h / 2]; m = cv2.warpAffine(np.ones((h, w), 'f4'), M, (W, H), flags=cv2.INTER_LINEAR); sh = cv2.GaussianBlur(np.roll(m, (9, 7), (0, 1)), (0, 0), 11)[..., None]; pg = pg * (1 - .55 * sh); pg = pg * (1 - m[..., None]) + cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR) * m[..., None]
    pg = cv2.resize(np.clip(pg, 0, 255).astype('u1'), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); cv2.imwrite(OUT + ('atlas_world.jpg' if faint else 'atlas_world_whole.jpg'), pg[..., ::-1], [1, 95]); print('world', pg.shape)
if __name__ == '__main__':
    a = sys.argv[1:] or list(LAND) + ['blank', 'far', 'world']
    for n in a:
        if n in LAND: land(n)
        elif n in FAR: far(n)
        elif n == 'far': [far(q) for q in FAR]
        elif n == 'blank': blank()
        elif n == 'world': world(); world(False)
