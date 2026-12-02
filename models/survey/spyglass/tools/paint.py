# Paint the dense spyglass from the three drawn views (I1 sheet, row 1): each view is projected onto the dense vertices it can see
# (depth-tested against the closed game shapes at that view's fitted camera), blended by |n.d|^4 so the most face-on view wins.
# Every part reads its own cleaned copy of the sheet: only the pixels where that part is the front-most game shape in that view (id
# buffer, eroded) AND that have the part's colour (brass / teal wrap + its yellow X stitches / blue lens / teal end face / gold star),
# with those colours bled outward - so the tan sheet and the dark outlines never paint the model ("clean colours").
# Second stage, only where no drawing saw the surface: the glass turned about its own axis in 30 deg steps (the back of the tube from
# the drawn front); for the wrap that copy has the stitches removed (plain teal), so the X stitches stay only where the art puts them.
# The inner draw tube (hidden inside the body when closed) reads the drawn draw tube's brass, slid onto it along the axis.
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S, fit as FT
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
def bleed_reg(rgb, m, reg, pad=60, erode=0):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def turn(a):
    R = rot_y(a)
    def m(p, n): return p @ R.T, n @ R.T
    return m
def slide(dy):
    def m(p, n): q = p.copy(); q[:, 1] += dy; return q, n
    return m
NAMES = ['brass', 'wrap', 'lens', 'd1', 'd2', 'face', 'star']
def main():
    fit = json.load(open(ME + 'out/fit.json')); d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in NAMES}; low = {n: (L[n + '_v'], L[n + '_f']) for n in NAMES}
    rgb, fg = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); shape = rgb.shape[:2]
    blue = (H > 165) & (H < 240) & (Sa > .1) & (Vv > .45)
    teal = (H >= 140) & (H < 215) & (Sa > .25) & ~((Vv > .62) & (Sa < .55))
    brass = (H >= 18) & (H < 62) & (Sa > .4) & ~teal & ~blue
    rule = {'brass': brass, 'wrap': teal | brass, 'lens': blue | ((Sa < .3) & (Vv > .75)), 'd1': brass, 'd2': brass, 'face': teal, 'star': brass}
    allv, allf = G.merge([low[n] for n in NAMES])
    src = {n: {} for n in NAMES}; views = []; zbs = {}
    for k in ('s', 'q', 'e'):
        reg = V.REG[k]; proj = FT.make_proj(fit[k]['cam']); zbs[k] = zbuf_tris(allv, allf, proj, shape, reg)
        best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
        for i, n in enumerate(NAMES):
            z = zbuf_tris(*low[n], proj, shape, reg); b = z > best + 1e-6; best[b] = z[b]; ids[b] = i
        for i, n in enumerate(NAMES):
            er = 1 if n in ('star', 'face', 'lens') else 2
            sel = ndi.binary_erosion(ids == i, iterations=er) & fg[k] & rule[n]
            if sel.sum() < 15: sel = ndi.binary_dilation(ids == i, iterations=1) & fg[k] & rule[n]
            if sel.sum() < 15: continue
            src[n][k] = bleed_reg(rgb, sel, reg)
            if n == 'wrap': src[n][k + '_plain'] = bleed_reg(rgb, sel & teal, reg)       # stitches removed, for the turned copies
            print('  source %-5s %s %5d px' % (n, k, int(sel.sum())))
        views.append(dict(k=k, proj=proj))
    src['d1'] = dict(src['d2'])          # the inner draw tube is never drawn: it reads the drawn draw tube's brass (slid onto it below)
    t = time.time()
    for n in NAMES:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); acc2 = acc.copy(); ws2 = ws.copy(); seen = np.zeros(nv, F32)
        stages = [[(vw, None, 1.0, vw['k']) for vw in views]]
        if n == 'd1':      # slid along the axis onto the drawn draw tube (onto x 672 .. 726 px in the side view: its lit part)
            stages = [[(vw, slide(-78 * S.K), 1.0, vw['k']) for vw in views]]
        if n == 'd2':      # its base hides inside the inner tube when closed: slid out onto the drawn draw tube for what the views miss
            stages.append([(vw, slide(-78 * S.K), .95, vw['k']) for vw in views])
        stages.append([(vw, turn(np.radians(30 * j)), .9 - .02 * min(j, 12 - j), vw['k'] + ('_plain' if n == 'wrap' else '')) for vw in views for j in range(1, 12)])
        for st in stages:
            seen_st = np.zeros(nv, F32)
            for vw, mir, prio, key in st:
                if key not in src[n]: continue
                p, nn = g['v'], g['n']
                if mir is not None: p, nn = mir(p, nn)
                u, vv, dep = vw['proj'](p)
                # depth test against the closed glass (a turned copy only counts where that turned surface would itself be seen);
                # the slid inner tube has nothing in front of it there
                vis = np.ones(nv, F32) if (n == 'd1' or (n == 'd2' and prio == .95)) else (dep >= sample(zbs[vw['k']], u, vv) - .004).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][key]
                w = nd ** WEXP * prio * vis * (1 - seen); seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
                w2 = nd * prio * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good = good | fb
        dst = ~good
        if dst.any() and good.any():      # nothing saw these (the draw tube's hidden base): nearest painted surface of the part facing the same way
            key = np.hstack([g['v'], g['n'] * .02]); _, ix = cKDTree(key[good]).query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-6s painted from the art %.1f%% (the rest from the nearest painted surface)' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, fit, rgb)
def views_img(Gd, fit, rgb):
    """the painted dense model splatted at each view's camera beside the drawing, plus the back (turned 180 deg)"""
    rows = []
    for k in ('q', 's', 'e'):
        x0, y0, x1, y1 = V.REG[k]; proj = FT.make_proj(fit[k]['cam']); out = []
        for R in (None, rot_y(np.pi)):
            can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
            P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
            if R is not None: P_ = P_ @ R.T
            u, v, dep = proj(P_); o = np.argsort(dep)
            ui = (u[o] - x0).astype(int); vi = (v[o] - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
            out.append(can)
        out.append(rgb[y0:y1, x0:x1]); rows.append(np.hstack(out))
    w = max(r.shape[1] for r in rows); im = np.vstack([np.pad(r, ((0, 4), (0, w - r.shape[1]), (0, 0))) for r in rows])
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
