# Paint the dense well from the drawing (K3 farm kit, top row, second object). The drawing is projected onto the dense vertices it can
# see (depth-tested against the game shapes), blended by |n.d|^4. Every part reads its own cleaned copy of the sheet: only the pixels
# where that part is the front-most game shape in the drawing (a depth-tested id buffer of the fitted shapes, eroded) AND that have the
# part's kind of colour (pale stone for the wall, saturated timber for the posts, beams, roof and pail, grey iron for the hoops and
# bail, rope yellow for the rope, leaf green for the bushes), with those colours bled outward - so the green screen or a neighbouring
# part never paints a part.
# What the drawing does not show is filled in a second stage, only where the drawing saw nothing:
#   wall and shaft: turned round the shaft's axis in 1/12 steps (the ring of stones repeats), so the back of the ring gets drawn stones
#   frame and roof: mirrored left-right across the well's centre (the right gable from the drawn left one) and front-back (backs)
#   roller: turned round its axle in 1/8 steps; bucket: pail and hoops turned round their own axis in 1/8 steps, the bail mirrored
#   front-back; rope: turned round itself; bushes: mirrored across their own centres
# The pit (the shaft below the drawn water line, never seen in the drawing) takes the drawn water's own colour, darkening with depth.
# The rest takes the nearest painted surface of the same part facing the same way.
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4
def zbuf_tris(v, f, proj, shape, reg):
    H, Wd = shape; zb = np.full((H, Wd), -1e9, F32); u, vv, d = proj(np.asarray(v, F32))
    for a, b, c in f:
        A, B, Cc = (u[a], vv[a]), (u[b], vv[b]), (u[c], vv[c])
        x0 = max(int(np.floor(min(A[0], B[0], Cc[0]))) - 1, reg[0]); x1 = min(int(np.ceil(max(A[0], B[0], Cc[0]))) + 1, reg[2] - 1)
        y0 = max(int(np.floor(min(A[1], B[1], Cc[1]))) - 1, reg[1]); y1 = min(int(np.ceil(max(A[1], B[1], Cc[1]))) + 1, reg[3] - 1)
        if x1 < x0 or y1 < y0: continue
        den = (B[1] - Cc[1]) * (A[0] - Cc[0]) + (Cc[0] - B[0]) * (A[1] - Cc[1])
        if abs(den) < 1e-9: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        l0 = ((B[1] - Cc[1]) * (xs - Cc[0]) + (Cc[0] - B[0]) * (ys - Cc[1])) / den; l1 = ((Cc[1] - A[1]) * (xs - Cc[0]) + (A[0] - Cc[0]) * (ys - Cc[1])) / den; l2 = 1 - l0 - l1
        e = -1.0 / max(1., np.sqrt(abs(den))); m = (l0 >= e) & (l1 >= e) & (l2 >= e)
        if not m.any(): continue
        z = l0 * d[a] + l1 * d[b] + l2 * d[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], z[m])
    return zb
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def bleed_reg(rgb, m, reg, pad=400, erode=1):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
# ---- symmetric copies: functions (p, n) -> (p, n)
def mirror_ax(ax, c=0.0):
    def m(p, n): p = p.copy(); n = n.copy(); p[:, ax] = 2 * c - p[:, ax]; n[:, ax] *= -1; return p, n
    return m
def mirror_plane(c, a):
    """reflect through the plane through c with normal a"""
    c = np.asarray(c, F32); a = np.asarray(a, F32) / np.linalg.norm(a)
    def m(p, n): k = (p - c) @ a; kn = n @ a; return p - 2 * k[:, None] * a, n - 2 * kn[:, None] * a
    return m
def turn_axis(c, a, ang):
    """turn about the line through c along a by ang (Rodrigues)"""
    a = np.asarray(a, np.float64) / np.linalg.norm(a); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = (np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K).astype(F32); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def compose(*fs):
    def m(p, n):
        for f in fs: p, n = f(p, n)
        return p, n
    return m
def paint(Gd, names, views, src, zb, reg):
    t = time.time()
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy()
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zb, u, vv) - .01).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][st] if st in src[n] else src[n][1]
                w = nd ** WEXP * vw['prio'] * vis * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
                w2 = nd * vw['prio'] * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good = good | fb
        dst = ~good
        if dst.any() and good.any():      # nothing saw these: the nearest painted surface of the same part facing the same way
            key = np.hstack([g['v'], g['n'] * .08]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['seen'] = good
        print('%-7s painted from the art %.1f%% (the rest from the nearest painted surface)' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def main():
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam)
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in names}; low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    rgb, fg, bgm = V.sheet(); H, Sa, Vv = V.hsv(rgb); reg = V.REG; shape = rgb.shape[:2]
    allv, allf = G.merge([low[n] for n in names]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best + 1e-4; best[b] = z[b]; ids[b] = i
    timber = (Sa > .5) & (H < 50); grey = ((Sa < .45) | (Vv < .3)) & ~((H > 60) & (Sa > .7)); leaf = (H > 62) & (Sa > .7)
    wood_ish = (Sa > .62) & (H < 45) & (H > 8); water = (H > 120) & (H < 220)
    rule = {'wall': ~wood_ish & ~leaf & ~water, 'shaft': ~wood_ish & ~leaf, 'posts': timber, 'beams': timber, 'braces': timber, 'roof': timber,
            'drum': (Sa > .35) & (H < 55), 'axle': timber, 'tassel': (H > 38) & (H < 70) & (Sa > .45), 'pail': timber & ~grey, 'hoops': grey,
            'bail': grey, 'rope': (H > 30) & (H < 56) & (Sa > .3), 'grass': leaf}
    ERODE = {'bail': 0, 'tassel': 0, 'rope': 0, 'hoops': 1, 'braces': 1, 'axle': 1, 'grass': 1, 'shaft': 1}
    src = {}
    for i, n in enumerate(names):
        er = ERODE.get(n, 2); sel = (ndi.binary_erosion(ids == i, iterations=er) if er else ids == i) & fg & rule.get(n, True)
        if sel.sum() < 30: sel = (ids == i) & fg & rule.get(n, True)
        if sel.sum() < 30: sel = (ids == i) & fg          # tiny parts: take what is there
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        if n == 'bail': src[n] = None             # filled from the hoops below
        print('  source %-7s %6d px' % (n, int(sel.sum())))
    src['bail'] = src['hoops']      # the bail is too thin in the drawing (2-3 px, mixed with the green): it takes the drawn iron of the hoops
    D = lambda st, prio, mir=None, parts=None: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts)
    k = rig['scale']; fit = json.load(open(ME + 'out/fit.json'))['P']; pz = fit['pz'] * k
    bc = np.array([fit['bx'] * k, 0, fit['bz'] * k], F32); ax = np.array(rig['axle'], F32); Y = (0, 1, 0)
    WALL = {'wall', 'shaft'}; FRAME = {'posts', 'beams', 'braces', 'roof', 'tassel'}
    views = [D(1, 1.)]
    views += [D(2, .95 - .04 * abs(j), turn_axis((0, 0, 0), Y, j * np.pi / 6), WALL) for j in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6)]
    views += [D(2, .9, mirror_ax(0, 0.), FRAME), D(2, .8, mirror_ax(2, pz), FRAME), D(2, .7, compose(mirror_ax(0, 0.), mirror_ax(2, pz)), FRAME)]
    views += [D(2, .9 - .05 * abs(j), turn_axis(ax, (1, 0, 0), j * np.pi / 4), {'drum', 'axle'}) for j in (1, -1, 2, -2, 3, -3, 4)]
    views += [D(2, .9 - .05 * abs(j), turn_axis(bc, Y, j * np.pi / 4), {'pail', 'hoops'}) for j in (1, -1, 2, -2, 3, -3, 4)]
    views += [D(2, .9, mirror_ax(2, float(bc[2])), {'bail'})]
    rt = np.array(rig['ropeTop'], F32); views += [D(2, .9, turn_axis(rt, Y, j * np.pi / 2), {'rope'}) for j in (1, -1, 2)]
    gr = Gd['grass']['v']; gc = [gr[gr[:, 0] < 0].mean(0), gr[gr[:, 0] > 0].mean(0)]
    views += [D(2, .8, turn_axis(c, Y, np.pi), {'grass'}) for c in gc]
    paint(Gd, names, views, src, zb, reg)
    # the pit: the drawn water's colour (median of the drawn water pixels), darker with depth (as drawn at the water line, 0.3 of it at the bottom)
    wc = np.median(rgb[water & fg].reshape(-1, 3), 0).astype(F32); g = Gd['pit']; y = g['v'][:, 1]; yw = rig['shaft']['water']; yb = rig['shaft']['bottom']
    t = np.clip((yw - y) / (yw - yb), 0, 1); g['col'] = np.clip(wc[None] * (1. - .7 * t)[:, None], 0, 255).astype(np.uint8)
    print('pit: drawn water colour', wc.round(), 'darkened with depth')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, proj, rgb)
def views_img(Gd, proj, rgb):
    """the painted dense model splatted at the drawing's camera, beside the drawing, and from the back"""
    x0, y0, x1, y1 = V.REG; out = []
    for mir in (None, np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], F32)):
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
        if mir is not None: P_ = P_ @ mir.T
        u, v, dep = proj(P_); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    im = np.hstack(out); cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
