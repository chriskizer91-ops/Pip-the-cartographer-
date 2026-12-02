# Paint the dense Wind Lens from the three drawn views (I1 sheet, row 3): each view is projected onto the dense vertices it can see
# (depth-tested against the game shapes at that view's fitted camera), blended by |n.d|^4 so the most face-on view wins.
# Every part reads its own cleaned copy of the sheet: only the pixels where that part is the front-most game shape in that view (id
# buffer, eroded) AND that have the part's colour (gold rim and loop / cream-and-teal feathers / blue glass with its pale curls), with
# those colours bled outward - so the tan sheet and the dark outlines never paint the model ("clean colours").
# The glass reads the front view only: the front three-quarter drawing paints the curls mirrored (it does not agree with the front).
# Second stage, only where no drawing saw the surface: the model turned 180 deg about y (the back from the drawn front: the back of the
# glass shows the curls mirrored, as you would see them through it); third stage for the rim and loop: turned about the lens axis in
# 22.5 deg steps (the outer band all round from the edge view's band).
# Glow: the curls (pale mint strokes on the glass, the front view's highlight square and the rim's reflection left out) -> per-vertex glow.
# Output: out/dense_painted.npz (v, n, col, glow per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, fit as FT
ME = V.ME; F32 = np.float32; WEXP = 4
from paint_util import zbuf_tris, sample, bleed_reg
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def rot_z(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F32)
def turn(R, c=(0, 0, 0)):
    c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
NAMES = ['rim', 'loop', 'wings', 'disc']
def mirror_z(p, n): q = p.copy(); q[:, 2] *= -1; m = n.copy(); m[:, 2] *= -1; return q, m
def curl_mask(rgb, H, Sa, Vv, cx, cy):
    yy, xx = np.mgrid[:rgb.shape[0], :rgb.shape[1]]; inl = (xx - cx) ** 2 + (yy - cy) ** 2 < 57 ** 2
    w = inl & (Sa < .4) & (Vv > .76) & (H > 110) & (H < 210); lab, n = ndi.label(w); keep = np.zeros(n + 1, bool)
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < 40: continue
        if xs.mean() < cx - 10 and ys.mean() < cy - 25: continue          # the glass's highlight square (top left)
        if ys.mean() > cy + 40: continue                                   # the rim's pale reflection along the bottom
        keep[i] = True
    m = keep[lab].astype(F32); return cv2.GaussianBlur(m, (0, 0), .7)
def main():
    fit = json.load(open(ME + 'out/fit.json')); d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in NAMES}; low = {n: (L[n + '_v'], L[n + '_f']) for n in NAMES}
    del d
    rgb, fg = V.sheet(); H, Sa, Vv = V.hsv(rgb); shape = rgb.shape[:2]
    gold = (H >= 12) & (H < 62) & (Sa > .4) & (Vv > .2)
    glass = (H > 150) & (H < 230) & (Sa > .1) | ((Sa < .4) & (Vv > .7) & (H > 100) & (H < 230))
    feath = ~gold & (((Sa < .45) & (Vv > .45)) | ((H > 150) & (H < 235) & (Sa > .1)))
    rule = {'rim': gold, 'loop': gold, 'wings': feath, 'disc': glass}
    allv, allf = G.merge([low[n] for n in NAMES])
    src = {n: {} for n in NAMES}; views = []; zbs = {}
    for k in ('f', 'q', 'e'):
        reg = V.REG[k]; proj = FT.make_proj(fit[k]['cam']); zbs[k] = zbuf_tris(allv, allf, proj, shape, reg)
        best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
        for i, n in enumerate(NAMES):
            z = zbuf_tris(*low[n], proj, shape, reg); b = z > best + 1e-6; best[b] = z[b]; ids[b] = i
        for i, n in enumerate(NAMES):
            if n == 'disc' and k != 'f': continue
            er = 1 if n in ('loop', 'wings') else 2
            sel = ndi.binary_erosion(ids == i, iterations=er) & fg[k] & rule[n]
            if sel.sum() < 15: sel = ndi.binary_dilation(ids == i, iterations=1) & fg[k] & rule[n]
            if sel.sum() < 15: continue
            src[n][k] = bleed_reg(rgb, sel, reg)
            print('  source %-5s %s %5d px' % (n, k, int(sel.sum())))
        views.append(dict(k=k, proj=proj))
    cf = fit['f']['cam']; glow_img = curl_mask(rgb, H, Sa, Vv, cf['u0'], cf['v0'])
    t = time.time()
    for n in NAMES:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); acc2 = acc.copy(); ws2 = ws.copy(); seen = np.zeros(nv, F32)
        gacc = np.zeros(nv, F32)
        back = mirror_z if n == 'disc' else turn(rot_y(np.pi))    # the glass's back shows the curls mirrored (seen through the glass)
        stages = [[(vw, None, 1.0) for vw in views], [(vw, back, .9) for vw in views]]
        if n == 'rim': stages.append([(vw, turn(rot_z(np.radians(22.5 * j))), .85) for vw in views for j in range(1, 16)])
        if n == 'loop': stages.append([(vw, turn(rot_z(np.radians(45 * j)), (0, float(low['loop'][0][:, 1].mean()), 0)), .85) for vw in views for j in range(1, 8)])
        for st in stages:
            seen_st = np.zeros(nv, F32)
            for vw, mir, prio in st:
                k = vw['k']
                if k not in src[n]: continue
                p, nn = g['v'], g['n']
                if mir is not None: p, nn = mir(p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zbs[k], u, vv) - .004).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][k]
                w = nd ** WEXP * prio * vis * (1 - seen); seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
                if n == 'disc': gacc += sample(glow_img, u, vv) * w
                w2 = nd * prio * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        glow = np.zeros(nv, F32); glow[good] = gacc[good] / ws[good]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good = good | fb
        dst = ~good
        if dst.any() and good.any():      # nothing saw these: nearest painted surface of the part facing the same way
            key = np.hstack([g['v'], g['n'] * .02]); _, ix = cKDTree(key[good]).query(key[dst]); col[dst] = col[good][ix]; glow[dst] = glow[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = np.clip(glow, 0, 1).astype(F32)
        print('%-6s painted from the art %.1f%% (the rest from the nearest painted surface)' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col', 'glow')})
    views_img(Gd, fit, rgb)
def views_img(Gd, fit, rgb):
    """the painted dense model splatted at each view's camera beside the drawing, plus the back (turned 180 deg)"""
    rows = []
    for k in ('f', 'e', 'q'):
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
