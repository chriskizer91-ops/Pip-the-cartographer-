# Paint the dense Inkwell Quill from the three drawn views (I1 sheet, row 4: front, edge, back): each view is projected onto the dense
# vertices it can see (depth-tested against the game shapes at that view's fitted camera), blended by |n.d|^4 so the most face-on view
# wins. Every part reads its own cleaned copy of the sheet: only the pixels where that part is the front-most game shape in that view
# (id buffer, eroded) AND that have the part's colour (cream feather / gold-and-teal collar / gold nib / golden drop), with those colours
# bled outward - so the tan sheet and the nib's soft halo never paint the model ("clean colours").
# Second stage, only where no drawing saw the surface: the collar, nib and drop turned about the quill's axis in 45 deg steps.
# The collar's top cap (round the feather's root, never drawn face-on) takes the gold of the top ring next to it.
# Glow (per vertex, from the shape - the art draws the lower nib and the drop as lit gold with a halo): the nib from its shoulders
# (full at the point) and the whole drop.
# Output: out/dense_painted.npz (v, n, col, glow per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, fit as FT
ME = V.ME; F32 = np.float32; WEXP = 4
from paint_util import zbuf_tris, sample, bleed_reg
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def turn(R, c=(0, 0, 0)):
    c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
NAMES = ['feather', 'collar', 'nib', 'drop']
def main():
    fit = json.load(open(ME + 'out/fit.json')); d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in NAMES}; low = {n: (L[n + '_v'], L[n + '_f']) for n in NAMES}
    del d
    rgb, fg, _ = V.sheet(); H, Sa, Vv = V.hsv(rgb); shape = rgb.shape[:2]
    teal = (H >= 140) & (H < 210) & (Sa > .2)
    gold = (H >= 10) & (H < 65) & (Sa > .45) & (Vv > .2)
    nibc = (H >= 10) & (H < 65) & (Sa > .28) & (Vv > .2)
    cream = (Sa < .55) & (Vv > .5) & ~teal
    rule = {'feather': cream, 'collar': gold | teal, 'nib': nibc, 'drop': nibc}
    allv, allf = G.merge([low[n] for n in NAMES])
    src = {n: {} for n in NAMES}; views = []; zbs = {}
    for k in ('f', 'e', 'b'):
        reg = V.REG[k]; proj = FT.make_proj(fit[k]['cam']); zbs[k] = zbuf_tris(allv, allf, proj, shape, reg)
        best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
        for i, n in enumerate(NAMES):
            z = zbuf_tris(*low[n], proj, shape, reg); b = z > best + 1e-6; best[b] = z[b]; ids[b] = i
        for i, n in enumerate(NAMES):
            er = 1 if n in ('nib', 'drop', 'collar') else 2
            fin = ndi.binary_erosion(fg[k], iterations=2) if n == 'feather' else fg[k]   # the feather's rim pixels are half tan: skip them
            sel = ndi.binary_erosion(ids == i, iterations=er) & fin & rule[n]
            if sel.sum() < 15: sel = ndi.binary_dilation(ids == i, iterations=1) & fg[k] & rule[n]
            if sel.sum() < 15: continue
            src[n][k] = bleed_reg(rgb, sel, reg)
            print('  source %-8s %s %5d px' % (n, k, int(sel.sum())))
        views.append(dict(k=k, proj=proj))
    t = time.time()
    y0, y1 = -.052, -.082                     # nib glow: none above its shoulders, full from here down to the point (game y, metres)
    for n in NAMES:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); acc2 = acc.copy(); ws2 = ws.copy(); seen = np.zeros(nv, F32)
        stages = [[(vw, None, 1.0) for vw in views]]
        if n in ('collar', 'nib', 'drop'):
            ax = (rig['drop'][0], 0, 0) if n == 'drop' else (0, 0, 0)
            stages.append([(vw, turn(rot_y(np.radians(45 * j)), ax), .85) for vw in views for j in range(1, 8)])
        for st in stages:
            seen_st = np.zeros(nv, F32)
            for vw, mir, prio in st:
                k = vw['k']
                if k not in src[n]: continue
                p, nn = g['v'], g['n']
                if mir is not None: p, nn = mir(p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zbs[k], u, vv) - .003).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][k]
                w = nd ** WEXP * prio * vis * (1 - seen); seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
                w2 = nd * prio * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good = good | fb
        if n == 'collar': good &= g['n'][:, 1] < .9      # the top cap (no drawing sees it face-on): from the gold top ring round it
        dst = ~good
        if dst.any() and good.any():      # nothing saw these: nearest painted surface of the part facing the same way
            key = np.hstack([g['v'], g['n'] * .02]); _, ix = cKDTree(key[good]).query(key[dst]); col[dst] = col[good][ix]
        if n == 'nib': y = g['v'][:, 1]; s = np.clip((y - y0) / (y1 - y0), 0, 1); glow = s * s * (3 - 2 * s)
        elif n == 'drop': glow = np.ones(nv, F32)
        else: glow = np.zeros(nv, F32)
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = glow.astype(F32)
        print('%-8s painted from the art %.1f%% (the rest from the nearest painted surface)' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col', 'glow')})
    views_img(Gd, fit, rgb)
def views_img(Gd, fit, rgb):
    """the painted dense model splatted at each view's camera beside the drawing"""
    out = []
    P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
    for k in ('f', 'e', 'b'):
        x0, y0, x1, y1 = V.REG[k]; proj = FT.make_proj(fit[k]['cam'])
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        u, v, dep = proj(P_); o = np.argsort(dep)
        ui = (u[o] - x0).astype(int); vi = (v[o] - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out += [can, rgb[y0:y1, x0:x1]]
    im = np.hstack(out)
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
