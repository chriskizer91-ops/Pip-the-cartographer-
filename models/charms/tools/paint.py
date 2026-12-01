# Paint the dense charms from the reference art (sheets B). Each view is projected onto the vertices it can see (depth-tested),
# blended by |n.d|^4 and guarded by colour per part. What no drawing shows (the acorn's back and its -x side) takes the drawing
# that faces the same way through the object (front art seen from behind, side art seen from the other side) at lower priority.
#  acorn: front + side drawings (+ their see-through copies); glow mask = the glowing yellow-orange cracks on the shell
#  feather: vane from the front drawing (drawn double-sided, so the back shows the same pattern); quill from the front + side drawings
# Also fits the acorn's tumble pose to the throw drawing (out/throw_pose.json) for the comparison picture.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC
ME = V.ME; F32 = np.float32; WEXP = 4
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
    return G
def flipz(proj):
    def f(p): u, v, d = proj(p); return u, v, -d
    return f
def paint_group(G, names, views, img, guard, glowfn, dbg=True):
    """views: (name, dir, proj, prio, through). through views only fill what the direct views could not see"""
    t = time.time(); shape = img.shape[:2]
    zbs = {}
    allv = np.concatenate([G[n]['v'] for n in names])
    for vn, d, proj, prio, thr in views: u, v, dep = proj(allv); zbs[vn] = zbuf(u, v, dep, shape)
    for n in names:
        g = G[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); gl = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy(); gl2 = gl.copy()
        for vn, d, proj, prio, thr in sorted(views, key=lambda x: x[4]):
            u, vv, dep = proj(g['v']); vis = dep >= sample(zbs[vn], u, vv) - .004
            nd = np.clip(g['n'] @ d, 0, 1) if not n.startswith('fVane') else np.abs(g['n'] @ d)
            gd = sample(guard[n][vn] if isinstance(guard[n], dict) else guard[n], u, vv)
            w = nd ** WEXP * prio * vis * gd
            if thr: w = w * (1 - seen)
            else: seen = np.maximum(seen, np.clip((vis * gd * nd) / .25, 0, 1))
            c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w; gl += glowfn(n, c) * w
            w2 = nd * prio * vis * gd * ((1 - seen) if thr else 1); acc2 += c * w2[:, None]; ws2 += w2; gl2 += glowfn(n, c) * w2
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; glow = np.zeros(nv, F32); glow[good] = gl[good] / ws[good]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; glow[fb] = gl2[fb] / ws2[fb]; good = good | fb   # grazing views as a fallback
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .02]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]; glow[dst] = glow[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = glow.astype(F32)
        if dbg: print('%-8s painted from art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def paint_acorn(G):
    rgb, fg, body, crack, _ = V.acorn(); H, S, Vv = V.hsv(rgb); f = rgb.astype(np.int32)
    bgish = (S < .58) & (H > 16) & (H < 44)          # background tan and its shadow (between flame wisps, under the tip): never a source colour
    allb = (body['front'] | body['side']) & ~bgish; img = V.bleed(rgb, allb, 1)
    red = (H < 24) & (S > .72) & (f[..., 1] < 100) & (f[..., 0] > 80)
    low = {n: (np.load(ME + 'out/low_exact.npz')[n + '_v'], np.load(ME + 'out/low_exact.npz')[n + '_f']) for n in ('acShell', 'acCap', 'acStem')}
    gs = {}
    for vn, proj in (('front', V.a_front), ('side', V.a_side)):
        capm = SC.raster(*low['acCap'], proj, fg.shape) | SC.raster(*low['acStem'], proj, fg.shape)
        gs[vn] = ~ndi.binary_dilation(capm, iterations=3) & ~(~red & ~crack)
    guard = {'acShell': {'front': gs['front'], 'side': gs['side'], 'backF': gs['front'], 'backS': gs['side']}, 'acCap': ~red, 'acStem': ~red}
    views = [('front', np.array([0, 0, 1.], F32), V.a_front, 1., False), ('side', np.array([1., 0, 0], F32), V.a_side, 1., False),
             ('backF', np.array([0, 0, -1.], F32), flipz(V.a_front), .8, True), ('backS', np.array([-1., 0, 0], F32), flipz(V.a_side), .8, True)]
    def glowfn(n, c):
        if n != 'acShell': return np.zeros(len(c), F32)
        return (np.clip((c[:, 1] - 100) / 75, 0, 1) * (c[:, 0] > 200)).astype(F32)
    paint_group(G, ['acShell', 'acCap', 'acStem'], views, img, guard, glowfn)
def paint_feather(G):
    rgb, fg, M, C, _ = V.feather(); H, S, Vv = V.hsv(rgb)
    f = rgb.astype(np.int32)
    halo = ((S > .21) | (f[..., 2] < f[..., 1] - 14)) & (H > 18) & (H < 44) & (Vv < .97)   # the warm glow halo around the feather is background
    img = V.bleed(rgb, (M['front'] | M['side']) & ~halo, 2); quill = (S < .3) & (Vv > .7)
    views = [('front', np.array([0, 0, 1.], F32), V.f_front, 1., False), ('side', np.array([1., 0, 0], F32), V.f_side, .6, False),
             ('sideM', np.array([-1., 0, 0], F32), flipz(V.f_side), .5, True)]
    ones = np.ones(fg.shape, bool); none = np.zeros(fg.shape, bool)
    guard = {'fVane': {'front': ones, 'side': none, 'sideM': none}, 'fQuill': {'front': quill, 'side': quill, 'sideM': quill}}
    def glowfn(n, c):
        wh = np.clip((c.min(1) - 150) / 100, 0, 1); return (.35 + .45 * wh).astype(F32)
    paint_group(G, ['fVane', 'fQuill'], views, img, guard, glowfn)
def silhouettes(G):
    out = {}; ra = V.acorn(); rf = V.feather()
    for obj, names, vws, ref in (('acorn', ['acShell', 'acCap', 'acStem'], [('front', V.a_front), ('side', V.a_side)], ra[2]),
                                 ('feather', ['fVane', 'fQuill'], [('front', V.f_front), ('side', V.f_side)], rf[2])):
        allv = np.concatenate([G[n]['v'] for n in names])
        for vn, proj in vws:
            u, v, d = proj(allv); m = ndi.binary_closing(zbuf(u, v, d, ref[vn].shape) > -1e8, iterations=1)
            out[obj + '_' + vn] = round(float((m & ref[vn]).sum() / (m | ref[vn]).sum()), 3)
    return out
def rotm(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (Z @ X @ Y).astype(F32)      # three.js Euler order 'ZXY' : spin about the acorn's own axis first, then tip forward, then roll
def fit_throw():
    """tumble pose of the acorn in the throw drawing: spin (y), tip toward the camera (x), roll in the picture (z), seen from the front"""
    ra = V.acorn(); ref = ra[2]['throw'].copy(); ref[:, :1508] = False; ref = V.largest(ref)
    L = np.load(ME + 'out/low_exact.npz'); parts = [(L[n + '_v'], L[n + '_f']) for n in ('acShell', 'acCap', 'acStem')]
    ys, xs = np.nonzero(ref); cref = np.array([xs.mean(), ys.mean()])
    best = (0, None)
    def score(rx, ry, rz, s):
        R = rotm(rx, ry, rz); m = np.zeros(ref.shape, bool); cs = []
        allv = np.concatenate([v for v, f in parts]) @ R.T * s
        for v, f in parts:
            p = v @ R.T * s; m |= SC.raster(p, f, lambda q: (q[..., 0] * V.AS, -q[..., 1] * V.AS, q[..., 2]), ref.shape) if False else np.zeros(1, bool)
        return R
    # rasterise once per pose at the origin, then align centroids
    def render(rx, ry, rz, s):
        R = rotm(rx, ry, rz); m = np.zeros((900, 900), bool)
        for v, f in parts:
            p = v @ R.T * s
            m |= SC.raster(p, f, lambda q: (450 + q[..., 0] * V.AS, 450 - q[..., 1] * V.AS, q[..., 2]), m.shape)
        return m
    def iou_at(m):
        ys, xs = np.nonzero(m); c = np.array([xs.mean(), ys.mean()]); dx, dy = np.round(cref - c).astype(int)
        H, Wd = ref.shape; mm = np.zeros_like(ref)
        ys2, xs2 = ys + dy, xs + dx; ok = (ys2 >= 0) & (ys2 < H) & (xs2 >= 0) & (xs2 < Wd); mm[ys2[ok], xs2[ok]] = True
        return (mm & ref).sum() / (mm | ref).sum(), (dx, dy)
    for rz in np.radians(np.arange(-60, -9, 5)):
        for rx in np.radians(np.arange(0, 46, 9)):
            for s in (.95, 1.0, 1.05):
                sc_, sh = iou_at(render(rx, 0, rz, s))
                if sc_ > best[0]: best = (sc_, (rx, 0., rz, s, sh))
    rx, ry, rz, s, sh = best[1]
    for drz in np.radians([-3, -1.5, 0, 1.5, 3]):
        for drx in np.radians([-4, -2, 0, 2, 4]):
            for ds in (-.02, 0, .02):
                sc_, sh2 = iou_at(render(rx + drx, 0, rz + drz, s + ds))
                if sc_ > best[0]: best = (sc_, (rx + drx, 0., rz + drz, s + ds, sh2))
    rx, ry, rz, s, sh = best[1]
    # the centre of the acorn in the drawing (the origin's picture position)
    m = render(rx, ry, rz, s); ys, xs = np.nonzero(m); c = np.array([xs.mean(), ys.mean()])
    org = (450 + sh[0] + 0, 450 + sh[1]); org = (org[0] + (cref[0] - c[0] - sh[0]), org[1] + (cref[1] - c[1] - sh[1]))
    res = {'rx': float(rx), 'ry': 0., 'rz': float(rz), 'scale': float(s), 'iou': round(float(best[0]), 3), 'origin_px': [float(450 + sh[0]), float(450 + sh[1])]}
    json.dump(res, open(ME + 'out/throw_pose.json', 'w'), indent=1); print('throw pose', {k: (round(np.degrees(v), 1) if k[0] == 'r' else v) for k, v in res.items()})
def views_img(G, path):
    ra = V.acorn(); rf = V.feather(); rows = []
    for img, names, vws in ((ra[0], ['acShell', 'acCap', 'acStem'], [(V.a_front, V.A_FREG), (V.a_side, V.A_SREG)]), (rf[0], ['fVane', 'fQuill'], [(V.f_front, V.F_FREG), (V.f_side, V.F_SREG)])):
        can = np.zeros_like(img); can[:] = (227, 184, 140)
        allv = np.concatenate([G[n]['v'] for n in names]); allc = np.concatenate([G[n]['col'] for n in names])
        for proj, reg in vws:
            u, v, dep = proj(allv); o = np.argsort(dep)
            for dx in range(3):
                for dy in range(3):
                    ui = (u[o] + dx - 1).astype(int); vi = (v[o] + dy - 1).astype(int); ok = (ui >= reg[0]) & (ui < reg[2]) & (vi >= reg[1]) & (vi < reg[3]); can[vi[ok], ui[ok]] = allc[o][ok]
        rows.append(np.hstack([can[:, :1250], img[:, :1250]]))
    cv2.imwrite(path, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    print('dense outline IoU', silhouettes(G))
    paint_acorn(G); paint_feather(G); views_img(G, ME + 'out/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'glow')})
    fit_throw()
