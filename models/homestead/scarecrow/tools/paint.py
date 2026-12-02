# Paint the dense scarecrow from the drawing (K3 farm kit, top row first). The drawing is projected onto the dense vertices it can see
# (depth-tested against the game shapes), blended by |n.d|^4. Every part reads its own cleaned copy of the sheet: only the pixels where
# that part is the front-most game shape in the drawing (an id buffer of the fitted shapes, eroded) AND that have colours the part can
# have (the red scarf never paints the shirt, the yellow straw never paints the head or the shirt, the teal band only the crown and
# the shirt), with those colours bled outward over everything else - so the green screen or a neighbour never paints a part.
# What the drawing does not show is filled in a second stage, only where the drawing saw nothing:
#   hat (crown, brim, fringe), rope, skirt: turned about their own axis (they are round); post: turned in 90 deg steps
#   shirt, sleeves, cuffs, glove, straw hand, scarf: their backs from their fronts (mirrored front-back) and left-right mirrored
#   head: mirrored left-right only (never turned: the face stays on the front); the back of the head = nearest painted burlap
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
def turn_about(axis, a, c):
    R = {'y': S.rot_y, 'x': S.rot_x}[axis](a).astype(F32); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def sheet_flip(thick):
    """the pennant's back face read through to its front face (same place, the normal turned to the front)"""
    def m(p, n):
        p = p.copy(); n = n.copy(); b = n[:, 2] < 0; p[b, 2] += thick; n[b, 2] *= -1; return p, n
    return m
def compose(*fs):
    def m(p, n):
        for f in fs: p, n = f(p, n)
        return p, n
    return m
def seg_mirror(C):
    """reflect across the nearest timber centre line (in the x-y plane): the hidden in-plane face of each timber from the drawn one"""
    C = np.asarray(C, np.float64)
    def m(p, n):
        p = p.astype(np.float64).copy(); n = n.astype(np.float64).copy(); best = np.full(len(p), np.inf); out_p = p.copy(); out_n = n.copy()
        for i in range(len(C) - 1):
            a, b = C[i], C[i + 1]; d = (b - a) / np.linalg.norm(b - a); nn = np.array([-d[1], d[0]])
            q = p[:, :2] - a; t = q @ d; t_ = np.clip(t, 0, np.linalg.norm(b - a)); dist = np.linalg.norm(q - t_[:, None] * d, axis=1)
            sel = dist < best; best[sel] = dist[sel]
            off = q @ nn; pp = p[sel].copy(); pp[:, :2] -= 2 * off[sel, None] * nn; out_p[sel] = pp
            k = n[sel, :2] @ nn; nq = n[sel].copy(); nq[:, :2] -= 2 * k[:, None] * nn; out_n[sel] = nq
        return out_p.astype(F32), out_n.astype(F32)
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
def turn_hat(a, c, R):
    """turn about the (tilted) hat axis through c"""
    M = (R @ S.rot_y(a) @ R.T).astype(F32); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ M.T + c, n @ M.T
    return m
def main():
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam); fit = json.load(open(ME + 'out/fit.json'))
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in names}; low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    rgb, fg, bgm = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    allv, allf = G.merge([low[n] for n in names]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best; best[b] = z[b]; ids[b] = i
    red = C['red'] | (((H < 24) | (H > 330)) & (Sa > .55)); straw = C['straw']; teal = C['teal']
    cloth = ~straw & ~red; wood = ~teal & ~red & ~(straw & (Vv > .9))
    rule = {'post': wood, 'rope': wood, 'skirt': ~red & ~teal, 'torso': cloth, 'sleevel': cloth, 'sleever': cloth, 'cuffl': wood, 'cuffr': wood,
            'strawl': ~red & ~teal, 'glove': wood & ~straw, 'head': ~straw & ~red & ~teal, 'crown': ~red, 'brim': ~red & ~teal, 'fringe': ~red & ~teal,
            'scarf': red, 'feather': ~teal}
    src = {}
    for i, n in enumerate(names):
        er = 1 if n in ('strawl', 'fringe', 'feather', 'cuffl', 'cuffr', 'scarf', 'skirt') else 2
        sel = ndi.binary_erosion(ids == i, iterations=er) & fg & rule[n]
        if ndi.binary_erosion(sel).sum() < 20: sel = ndi.binary_dilation(ids == i, iterations=3) & fg & rule[n]
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        if n == 'head': src[n][2] = bleed_reg(rgb, sel & ~C['dark'] & (Vv > .55), reg, erode=3)   # plain burlap (no eyes / smile) for the hidden back
        print('  source %-8s %5d px' % (n, int(sel.sum())))
    k = rig['scale']; hc, hR = S.hat_frame(fit['cam'], fit['P']); hc = hc * k
    hx = S.P(fit['cam'], fit['P']['head']['u'], fit['P']['head']['v'])[0] * k; tx = S.P(fit['cam'], fit['P']['torso']['u'], 200)[0] * k
    D = lambda st, prio, mir=None, parts=None: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts)
    HAT = {'crown', 'brim', 'fringe'}; ROUND = {'rope', 'skirt'}; CLOTH = {'torso', 'sleevel', 'sleever', 'cuffl', 'cuffr', 'glove', 'strawl', 'scarf', 'feather'}
    views = [D(1, 1.)]
    views += [D(2, .9 - .02 * min(j, 8 - j), turn_hat(np.radians(45 * j), hc, hR), HAT) for j in range(1, 8)]
    views += [D(2, .9 - .02 * min(j, 8 - j), turn_about('y', np.radians(45 * j), (0, 0, 0)), ROUND) for j in range(1, 8)]
    views += [D(2, .9 - .02 * j, turn_about('y', np.radians(90 * j), (0, 0, 0)), {'post'}) for j in (1, 2, 3)]
    views += [D(2, .95, mirror_ax(2), CLOTH), D(2, .8, mirror_ax(0, tx), {'torso', 'scarf'}), D(2, .9, mirror_ax(0, hx), {'head'})]
    views += [D(2, .7, turn_about('y', np.radians(a), (hx, 0, 0)), {'head'}) for a in (90, 180, 270)]
    paint(Gd, names, views, src, zb, reg)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, proj, rgb)
def views_img(Gd, proj, rgb):
    """the painted dense model splatted at the drawing's camera, beside the drawing, and from the back"""
    x0, y0, x1, y1 = V.REG; out = []
    for mir in (None, S.rot_y(np.pi).astype(F32)):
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
