# Paint the dense Shellback from the C3 sheet. Each drawing (front, three-quarter, side, top; the side and three-quarter drawings
# also mirrored for the turtle's right side, on the parts that are the same on both sides) is projected onto the vertices it can
# see (depth-tested), weighted by |n.d|^4. A piece only takes pixels inside its own outline as the model sees it in that view
# (a piece-ID render, eroded so no neighbouring part or background colour is caught at the edges) that also pass the piece's colour
# guard. Pieces the drawings place differently (crate, lantern arm, pennant: see mismatches) only take the drawings that agree with
# the model. The face comes from the front drawing (the other drawings' eyes, brows and blush are retouched out first).
# Output: out/dense_painted.npz, out/paint.json, dbg/dense_turn.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32; WEXP = 4
RIG = json.load(open(V.D + 'out/rig.json')); PIECES = list(RIG['pieces']); CAMS = V.cams()
SYM = {'shell', 'body', 'tail', 'head', 'fflL', 'fflR', 'rflL', 'rflR', 'deck', 'posts', 'rail', 'straps', 'buckles'}
# views each piece may take (default: all, mirrored ones only for SYM)
ALLOW = {'crate': {'top', 'side', 'q'}, 'blanket': {'top', 'side', 'front', 'q'}, 'mast': {'top', 'side', 'q'}, 'lash': {'top', 'side', 'q'},
         'lamp': {'side', 'q'}, 'glass': {'side', 'q'}, 'pennant': {'side', 'top'}, 'straps': {'top', 'front', 'q', 'qM'}, 'buckles': {'top', 'front', 'q', 'qM'},
         'deck': {'top', 'side', 'sideM'}, 'shell': {'front', 'side', 'sideM', 'top'}, 'posts': {'top', 'side', 'sideM'}, 'rail': {'top'}}
ERODE = {'rail': 1, 'lash': 0, 'buckles': 1, 'posts': 1, 'pennant': 1, 'lamp': 1, 'glass': 1, 'straps': 1, 'mast': 1}
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
def classes(c):
    H, S, Vv = hsv_n(c)
    teal = (H > 150) & (H < 230) & (S > .2)
    green = (H > 55) & (H <= 150) & (S > .25)
    cream = (H > 22) & (H < 60) & (S < .55) & (Vv > .55)
    wood = (H > 8) & (H < 42) & (S > .4) & (Vv > .22) & (Vv < .85)
    strap = (H > 2) & (H < 32) & (S > .45) & (Vv > .15) & (Vv < .6)
    gold = (H > 32) & (H < 56) & (S > .55) & (Vv > .55)
    red = ((H < 22) | (H > 340)) & (S > .45) & (Vv > .35)
    dark = Vv < .35
    return dict(H=H, S=S, V=Vv, teal=teal, green=green, cream=cream, wood=wood, strap=strap, gold=gold, red=red, dark=dark)
def guard(piece, c):
    k = classes(c)
    if piece == 'shell': return (k['teal'] | k['green']) & ~k['strap'] & ~k['gold']
    if piece == 'body': return (k['cream'] | ((k['H'] > 25) & (k['H'] < 60) & (k['S'] < .62) & (k['V'] > .42))) & ~(k['green'] & (k['S'] > .4))
    if piece == 'head': return ~k['teal'] & ~(k['wood'] & (k['S'] > .6) & (k['V'] > .45) & (k['H'] < 30)) & ~k['gold']
    if piece in ('fflL', 'fflR', 'rflL', 'rflR', 'tail'): return (k['green'] | k['cream'] | ((k['H'] > 25) & (k['H'] < 70) & (k['V'] > .4))) & ~k['teal']
    if piece in ('deck', 'posts', 'mast', 'crate'): return k['wood'] & ~k['teal'] & ~k['green']
    if piece in ('rail', 'lash'): return ((k['H'] > 22) & (k['H'] < 55) & (k['S'] > .15) & (k['S'] < .62) & (k['V'] > .5)) | (k['wood'] & (k['V'] > .45))
    if piece == 'straps': return k['strap'] | (k['wood'] & (k['V'] < .62))
    if piece == 'buckles': return k['gold'] | (k['strap'] & (k['V'] > .3))
    if piece == 'blanket': return k['red'] | k['cream'] | ((k['H'] < 40) & (k['S'] > .35) & (k['V'] > .45))
    if piece == 'lamp': return (k['S'] < .45) & (k['V'] < .6) | (k['wood'] & (k['V'] < .5))
    if piece == 'glass': return (k['H'] > 25) & (k['H'] < 62) & (k['S'] > .45) & (k['V'] > .6)
    if piece == 'pennant': return k['red'] | k['cream'] | ((k['H'] < 45) & (k['S'] > .4) & (k['V'] > .6))
    return np.ones(len(c), bool)
FALLBACK = {'shell': (40, 150, 140), 'body': (225, 200, 140), 'deck': (170, 105, 55), 'posts': (175, 110, 55), 'rail': (230, 205, 150),
            'mast': (150, 90, 45), 'lash': (220, 190, 130), 'straps': (110, 58, 35), 'buckles': (225, 170, 45), 'crate': (150, 95, 50),
            'blanket': (200, 70, 45), 'lamp': (70, 62, 55), 'glass': (255, 200, 70), 'pennant': (235, 110, 50)}
# drawn eyes / brows / blush / mouth outside the front drawing (they would double the face)
RETOUCH = {'side': [[(146, 752), (198, 752), (200, 820), (146, 820)], [(155, 736), (195, 736), (195, 750), (155, 750)], [(166, 808), (196, 808), (196, 830), (166, 830)]],
           'q': [[(872, 262), (908, 262), (908, 304), (872, 304)], [(940, 262), (992, 262), (992, 318), (940, 318)],
                 [(872, 245), (905, 245), (905, 262), (872, 262)], [(940, 245), (985, 245), (985, 262), (940, 262)], [(955, 318), (985, 318), (985, 335), (955, 335)]]}
# the top-down drawing with the lantern arm and the pennant painted out (they would print onto the deck's planks)
DECK_RETOUCH = [[(996, 700), (1102, 700), (1102, 738), (996, 738)], [(1100, 718), (1224, 735), (1224, 750), (1100, 768)]]
# art crops (sheet pixels) for the cargo and the lantern, mapped straight onto their faces
CRATE_TOP = (1172, 645, 1234, 708); CRATE_SIDE = (502, 622, 580, 686)
BLANKET_SIDE = (576, 648, 648, 690); SPIRAL = (496, 146, 16)            # side-drawing stripes; the front drawing's spiral end (centre, radius)
LAMP_U = 312.; LAMP_ROWS = [(0., 632.), (.05, 622.), (.19, 595.), (.275, 578.), (.33, 565.)]    # height above the lantern's foot -> sheet row
LIGHT = np.array([-.4, .8, .45], F32) / np.linalg.norm([-.4, .8, .45])   # the sheet's key light: upper left
def soft(base, nr, amb=.8, k=.3):
    return np.clip(np.asarray(base, F32)[None] * (amb + k * np.clip(nr @ LIGHT, 0, 1))[:, None], 0, 255)
def art_median(g, piece, fallback, test=None, lit=50):
    """the piece's drawn colour: the median of its painted texels that pass the test, taken from the lit half (lit = brightness percentile)"""
    c = g['col'][g['painted']].astype(F32)
    if len(c) < 50: return np.array(fallback, F32)
    ok = (test or (lambda c_: guard(piece, c_)))(c); c = c[ok]
    if len(c) < 50: return np.array(fallback, F32)
    L = c.sum(1); c = c[L >= np.percentile(L, lit)]; return np.median(c, 0)
GOLD = lambda c: classes(c)['gold']
ROPE = lambda c: (lambda k: (k['H'] > 25) & (k['H'] < 52) & (k['S'] > .18) & (k['S'] < .5) & (k['V'] > .72))(classes(c))
def finish(G, q):
    """clean colours where the drawings can't be lined up well enough: flat art colours with soft facet light on the small wooden
    parts, the rope and the buckles; the crate, blanket roll and lantern mapped straight from their drawn crops; the belly and the
    flippers' undersides cleaned to the drawn cream"""
    rgb, fg, _ = V.sheet(); img = V.bleed(rgb, fg, 1)
    rope = art_median(G['rail'], 'rail', FALLBACK['rail'], ROPE, 30); wood = art_median(G['posts'], 'posts', FALLBACK['posts'])
    for n, base, amb in (('rail', rope, .82), ('lash', rope, .82), ('posts', wood, .78), ('mast', art_median(G['mast'], 'mast', FALLBACK['mast']), .78),
                         ('buckles', art_median(G['buckles'], 'buckles', FALLBACK['buckles'], GOLD, 30), .8), ('straps', art_median(G['straps'], 'straps', FALLBACK['straps']), .85)):
        g = G[n]; c = soft(base, g['n'], amb)
        if n in ('rail', 'lash'):        # the rope's twist: light and dark bands along it
            a = np.arctan2(g['v'][:, 0], g['v'][:, 2]) if n == 'rail' else g['v'][:, 1] * 6 + g['v'][:, 2] * 6
            c = c * (.95 + .07 * np.sin(a * (70 if n == 'rail' else 60)))[:, None]
        if n == 'straps':                # keep the drawn stitching / wear where the strap was painted, else the clean strap colour
            keep = g['painted'] & guard('straps', g['col']); c[keep] = g['col'][keep]
        g['col'] = np.clip(c, 0, 255).astype(np.uint8)
    # deck: planks from the top-down drawing (retouched), the rim from the flat wood colour
    g = G['deck']; top = g['n'][:, 1] > .7; dimg = V.bleed(retouched_poly(rgb, DECK_RETOUCH), fg, 1)
    u, vv, _ = V.make_proj(CAMS['top'])(g['v'][top]); ct = sample(dimg, u, vv)
    bad = ~(classes(ct.astype(F32))['wood'] | ROPE(ct.astype(F32)))        # the drawn deck is a little smaller: no shell teal on its edge
    if bad.any() and (~bad).any():
        tv = g['v'][top]; tr = cKDTree(tv[~bad][:, [0, 2]] * .95); _, j = tr.query(tv[bad][:, [0, 2]]); ct[bad] = ct[~bad][j]
    g['col'][top] = ct
    plank = np.median(ct.astype(F32), 0)        # the edge in the same plank brown as the drawn planks
    g['col'][~top] = np.clip(soft(plank, g['n'][~top], .8, .25), 0, 255).astype(np.uint8)
    # shell: clean plates. The drawn teal (dome) and the lighter green rim band, each its median drawn colour, a small per-plate tone
    # step (plates = rings x sectors, like the drawn scutes) and soft facet light; no streaks from views that disagree
    g = G['shell']; v = g['v']; k = classes(g['col'][g['painted']].astype(F32)); pc = g['col'][g['painted']].astype(F32)
    def lit_med(m, pct):
        c = pc[m]; L = c.sum(1); return np.median(c[L >= np.percentile(L, pct)], 0)
    teal = lit_med(k['teal'], 40); green = lit_med(k['green'] & ~k['teal'] & (k['H'] < 110), 70)      # the rim band: the drawn light lime green
    import shape as SH
    band = v[:, 1] < SH.shell_rim(q, v[:, 2]) + .2
    rho = SH.shell_rho(q, v[:, 0], v[:, 2]); ang = np.arctan2(v[:, 0], v[:, 2] - q['zc'])
    ring = np.digitize(rho, [.5, .78, .93]); sec = np.floor((ang / (2 * np.pi) + .5) * np.array([6, 9, 12, 16])[ring] + ring * .5).astype(int)
    tone = 1 + .08 * np.sin(sec * 12.9898 + ring * 78.233)
    fs = (ang / (2 * np.pi) + .5) * np.array([6, 9, 12, 16])[ring] + ring * .5; fs = np.abs(fs - np.round(fs))
    fr = np.min(np.abs(rho[:, None] - np.array([.5, .78, .93])[None]), 1)
    seam = ((fs < .035) | (fr < .012)) & ~band                     # thin darker lines between the plates, as drawn
    tone = tone * np.where(seam, .86, 1.)
    base = np.where(band[:, None], green[None], teal[None]) * tone[:, None]
    g['col'] = np.clip(base * (.72 + .45 * np.clip(g['n'] @ LIGHT, 0, 1))[:, None], 0, 255).astype(np.uint8)
    # crate: the drawn lid (top-down crop) on top, the drawn side with its X brace on every side
    g = G['crate']; v = g['v']; nr = g['n']; x0, z0, cs, ch, dT = q['cx'] - q['cs'] / 2, q['cz'] - q['cs'] / 2, q['cs'], q['ch'], q['dT']
    a = np.clip((v[:, 0] - x0) / cs, 0, 1); b = np.clip((z0 + cs - v[:, 2]) / cs, 0, 1); hgt = np.clip((dT + ch - v[:, 1]) / ch, 0, 1)
    t = CRATE_TOP; ct = sample(img, t[0] + b * (t[2] - t[0]), t[1] + a * (t[3] - t[1]))
    hz = np.where(np.abs(nr[:, 0]) > np.abs(nr[:, 2]), b, a); t = CRATE_SIDE; cside = sample(img, t[0] + hz * (t[2] - t[0]), t[1] + hgt * (t[3] - t[1]))
    up = nr[:, 1] > .7; g['col'] = np.where(up[:, None], ct, cside).astype(np.uint8)
    # blanket roll: the drawn stripes along it, the drawn spiral on both ends
    g = G['blanket']; v = g['v']; nr = g['n']; ax = np.array((np.sin(q['bka']), 0, np.cos(q['bka'])), F32); c0 = np.array((q['bkx'], dT + q['bkr'], q['bkz']), F32)
    d = v - c0; t_ = np.clip(d @ ax / q['bkl'] + .5, 0, 1); e1 = np.cross(ax, (0, 1., 0)); e1 /= np.linalg.norm(e1)
    t = BLANKET_SIDE; body = sample(img, t[0] + t_ * (t[2] - t[0]), (t[1] + t[3]) / 2 - nr[:, 1] * (t[3] - t[1]) * .45)
    cx_, cy_, r_ = SPIRAL; endc = sample(img, cx_ + (d @ e1) / q['bkr'] * r_, cy_ - d[:, 1] / q['bkr'] * r_)
    endm = np.abs(nr @ ax) > .6; g['col'] = np.where(endm[:, None], endc, body).astype(np.uint8)
    # lantern: the side drawing's lantern mapped onto all four sides (frame, glass, cap, base) by height and across
    hy = np.array([r[0] for r in LAMP_ROWS]); hv = np.array([r[1] for r in LAMP_ROWS])
    for n in ('lamp', 'glass'):
        g = G[n]; v = g['v']; nr = g['n']; h = v[:, 1] - q['ly0']
        across = np.where(np.abs(nr[:, 0]) > np.abs(nr[:, 2]), q['lz'] - v[:, 2], v[:, 0] - q['mx'])
        rows = np.interp(h, hy, hv); px = np.where((h > .05) & (h < .19), 230., 200.)
        c = sample(img, LAMP_U + across * px, rows).astype(F32)
        top = nr[:, 1] > .7
        if top.any(): c[top] = np.array((80, 68, 58), F32)
        if n == 'lamp': c = np.where((h > .33)[:, None], np.array((70, 62, 55), F32)[None], c)     # ring + hook: the drawn dark iron
        g['col'] = np.clip(c, 0, 255).astype(np.uint8)
    # belly and flipper / tail undersides: the drawn cream, cleaned of streaks, with soft facet light
    cream = art_median(G['body'], 'body', FALLBACK['body'], None, 55); G['body']['col'] = soft(cream, G['body']['n'], .82, .22).astype(np.uint8)
    for n in ('fflL', 'fflR', 'rflL', 'rflR', 'tail'):
        g = G[n]; dn = g['n'][:, 1] < -.15; g['col'][dn] = soft(cream * .97, g['n'][dn], .84, .2).astype(np.uint8)
def retouched_poly(rgb, polys):
    m = np.zeros(rgb.shape[:2], np.uint8)
    for pts in polys: cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return cv2.inpaint(rgb.copy(), m, 6, cv2.INPAINT_TELEA)
def smooth_normals(v, f, iters):
    n = R.vnormals(v, f); N = len(v)
    ii = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); jj = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(2 * len(ii), F32), (np.r_[ii, jj], np.r_[jj, ii])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(F32)
def load_dense():
    d = np.load(V.D + 'out/dense.npz'); G = {}
    for n in PIECES:
        v = d[n + '_v']; f = d[n + '_f']; kind = RIG['pieces'][n]['kind']
        G[n] = dict(v=v, f=f, n=smooth_normals(v, f, 6 if n == 'head' else 3) if kind == 'field' else d[n + '_n'])
    return G
def make_views():
    L = []
    for name, src, m, prio in (('front', 'front', 1, 1.), ('q', 'q', 1, .6), ('qM', 'q', -1, .45), ('side', 'side', 1, 1.), ('sideM', 'side', -1, .9), ('top', 'top', 1, 1.)):
        c = CAMS[src]; L.append(dict(name=name, src=src, m=m, prio=prio, proj=V.make_proj(c)))
    return L
def project(p, vw): return vw['proj'](p * np.array([vw['m'], 1, 1], F32))
def vdir(vw): return (vw['proj'].D * np.array([vw['m'], 1, 1], F32)).astype(F32)
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def idmap(u, v, depth, ids, zb, shape, k=2):
    H, Wd = shape; out = np.full(H * Wd, -1, np.int32); zf = zb.ravel()
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            pix = vi[ok] * Wd + ui[ok]; top = depth[ok] >= zf[pix] - 1e-6; out[pix[top]] = ids[ok][top]
    return out.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def retouched(rgb, src):
    img = rgb.copy()
    if src in RETOUCH:
        m = np.zeros(rgb.shape[:2], np.uint8)
        for pts in RETOUCH[src]: cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
        img = cv2.inpaint(img, m, 6, cv2.INPAINT_TELEA)
    return img
def paint(G, views):
    rgb, fg, _ = V.sheet(); okfg = ndi.binary_erosion(fg, iterations=2)
    img0 = V.bleed(rgb, fg); imgR = {s: V.bleed(retouched(rgb, s), fg) for s in RETOUCH}
    names = PIECES; allv = np.concatenate([G[n]['v'] for n in names]); allid = np.concatenate([np.full(len(G[n]['v']), i, np.int32) for i, n in enumerate(names)])
    VW = {}
    for vw in views:
        u, v, d = project(allv, vw); zb = zbuf(u, v, d, fg.shape, 2); im = idmap(u, v, d, allid, zb, fg.shape, 2)
        inter = np.full(fg.shape, -1, np.int32)
        for i, p in enumerate(names):
            mk = im == i
            if not mk.any(): continue
            e = ERODE.get(p, 2); mk = ndi.binary_erosion(mk, iterations=e) if e else mk; inter[mk] = i
        VW[vw['name']] = dict(zb=zb, inter=inter)
    stats = {}
    for pi, n in enumerate(names):
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        for vw in views:
            if n in ALLOW and vw['name'] not in ALLOW[n]: continue
            if vw['m'] < 0 and n not in SYM: continue
            u, vv, dep = project(v, vw); X = VW[vw['name']]
            vis = dep >= sample(X['zb'], u, vv) - .02
            w = np.clip(nr @ vdir(vw), 0, 1) ** WEXP * vw['prio'] * vis * (sample(X['inter'], u, vv) == pi) * sample(okfg, u, vv)
            img = imgR[vw['src']] if (n == 'head' and vw['src'] in imgR) else img0
            c = sample(img, u, vv).astype(F32)
            if n == 'head':
                if vw['name'] == 'front': w = w * (1 + 40 * np.clip((nr[:, 2] - .2) / .3, 0, 1))
                elif vw['src'] == 'q': w = w * np.clip((.55 - nr[:, 2]) / .3, 0, 1)
            elif vw['name'] == 'top': w = w * (1 + 6 * np.clip((nr[:, 1] - .5) / .3, 0, 1))
            if n == 'shell':     # each drawing paints the slopes that face it squarely (no ring / band ghosts from the others)
                if vw['name'] == 'top': w = w * np.clip((nr[:, 1] - .78) / .12, 0, 1)
                if vw['name'] == 'front': w = w * np.clip((nr[:, 2] - .35) / .2, 0, 1)
            w = w * guard(n, c); w = w * w
            acc += c * w[:, None]; wsum += w
        good = wsum > 1e-4
        col = np.zeros((N, 3), F32); col[good] = acc[good] / wsum[good][:, None]
        dst = ~good
        if dst.any():
            if not good.any(): col[dst] = FALLBACK.get(n, (128, 128, 128))
            else:
                si = np.nonzero(good)[0]; di = np.nonzero(dst)[0]; tr = cKDTree(v[si]); kk = min(24, len(si)); _, j = tr.query(v[di], k=kk)
                if kk == 1: j = j[:, None]
                dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .5, 1); pick[~(dots > .5).any(1)] = 0
                col[di] = col[si[j[np.arange(len(di)), pick]]]
                Ld = np.array([.3, .62, .72], F32); Ld /= np.linalg.norm(Ld); col[di] *= np.clip(.86 + .2 * (nr[di] @ Ld), .7, 1.06)[:, None]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-8s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
def turn(G, path):
    allv = np.concatenate([G[n]['v'] for n in PIECES]); allc = np.concatenate([G[n]['col'] for n in PIECES])
    ims = []
    for yaw, pitch in ((0, .15), (.7, .1), (np.pi / 2, .07), (np.pi, .2), (-np.pi / 2, .07), (np.pi / 2, 1.5707)):
        ims.append(R.splat(allv, allc, yaw, ppu=150, size=(420, 600), center=(0, 1.0), k=2, pitch=pitch)[0])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(ims[:3]), np.hstack(ims[3:])]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, round(time.time() - t, 1), flush=True)
    stats = paint(G, make_views())
    import shape as SH; finish(G, SH.params()); turn(G, V.D + 'dbg/dense_turn.png')
    json.dump({'dense_tris': dense, 'painted': stats}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'f', 'col', 'n')})
    print('done', round(time.time() - t, 1))
