# Paint the dense flume from the drawing (K2 sheet, middle row, middle object). The drawing is projected onto the dense vertices it can
# see (depth-tested against the game shapes, the water and the spill included), blended by |n.d|^4. Every part reads its own cleaned
# copy of the sheet: only the pixels where that part is the front-most game shape in the drawing (an id buffer of the fitted shapes,
# eroded) AND that have the part's colour (wood for the trough, legs and braces; not-wood-not-water for the iron straps; not-water for
# the stones; water for the water and the spill), with those colours bled outward over everything else - so the green screen, the
# water, an iron strap or a stone never paints the timber, and side-on faces near an outline get the part's own colours.
# What the drawing does not show is filled in a second stage, only where the drawing saw nothing:
#   trough + straps: the back wall from the front wall and back (outer face to outer face, inner to inner, top to top: a mirror that
#     also swaps the two walls' different thicknesses), the far (-z) end from the near end, the -z rims of the straps from the +z rims
#   legs, braces, stones: mirrored across x = 0 (front leg <-> back leg, one diagonal <-> the other) and across their trestle's own
#     plane (z), then copied over from the other trestles (the near one is the clearest drawn)
# Then the trough and the water are made to tile: within 0.3 m of each end their colours are blended half-and-half (at the very end)
# with the matching spot at the other end, so the colour at z = +2 is the colour at z = -2 and sections meet without a seam.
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
def wall_mirror(P):
    """x mirror of the trough that maps the front wall onto the back wall face for face (their thicknesses differ) and reverses the channel"""
    hw, tf, tb = P['hw'], P['tf'], P['tb']; xl, xr = -hw + tb, hw - tf
    def m(p, n):
        p = p.copy(); n = n.copy(); x = p[:, 0].astype(np.float64); y = x.copy()
        fr = x > xr - 1e-4; bk = x < xl + 1e-4; ch = ~fr & ~bk
        y[fr] = -hw + (hw - x[fr]) / tf * tb; y[bk] = hw - (x[bk] + hw) / tb * tf; y[ch] = xl + xr - x[ch]
        # outside the walls' faces (straps stand a few cm proud): keep the offset
        out_f = x > hw; out_b = x < -hw; y[out_f] = -hw - (x[out_f] - hw); y[out_b] = hw + (-hw - x[out_b])
        p[:, 0] = y; n[:, 0] *= -1; return p, n
    return m
def trestle_mirror_z(P):
    Z = np.array(S.trestle_z(P), F32)
    def m(p, n):
        j = np.argmin(np.abs(p[:, 2:3] - Z[None]), 1); p = p.copy(); n = n.copy(); p[:, 2] = 2 * Z[j] - p[:, 2]; n[:, 2] *= -1; return p, n
    return m
def trestle_copy(P, src):
    Z = np.array(S.trestle_z(P), F32)
    def m(p, n):
        j = np.argmin(np.abs(p[:, 2:3] - Z[None]), 1); p = p.copy(); p[:, 2] += Z[src] - Z[j]; return p, n
    return m
def strap_mirror_z(P):
    Z = np.array(S.strap_z(P), F32)
    def m(p, n):
        j = np.argmin(np.abs(p[:, 2:3] - Z[None]), 1); p = p.copy(); n = n.copy(); p[:, 2] = 2 * Z[j] - p[:, 2]; n[:, 2] *= -1; return p, n
    return m
def strap_copy(P, src):
    Z = np.array(S.strap_z(P), F32)
    def m(p, n):
        j = np.argmin(np.abs(p[:, 2:3] - Z[None]), 1); p = p.copy(); p[:, 2] += Z[src] - Z[j]; return p, n
    return m
def tile_blend(g, band=.3):
    """make a part's colours match across the section's two ends: near each end, blend with the same spot at the other end (z -> -z)"""
    v, nn, col = g['v'], g['n'], g['col'].astype(np.float32); az = np.abs(v[:, 2]); sel = az > S.ZE - band
    if not sel.any(): return
    key = lambda p, q: np.hstack([p, q * .05])
    vm = v.copy(); vm[:, 2] *= -1; nm = nn.copy(); nm[:, 2] *= -1
    tr = cKDTree(key(v, nn)); _, ix = tr.query(key(vm[sel], nm[sel]))
    t = np.clip((S.ZE - az[sel]) / band, 0, 1); w = .5 + .5 * (t * t * (3 - 2 * t))
    out = col.copy(); out[sel] = col[sel] * w[:, None] + col[ix] * (1 - w[:, None]); g['col'] = np.clip(out, 0, 255).astype(np.uint8)
def main():
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam); P = json.load(open(ME + 'out/fit.json'))['P']
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in names}; low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    rgb, fg, bgm = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    # the spill is a thin sheet: its depth counts from both sides
    lowz = dict(low); sv, sf = low['spill']; lowz['spill'] = (sv, np.vstack([sf, sf[:, ::-1]]))
    allv, allf = G.merge([lowz[n] for n in names]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*lowz[n], proj, shape, reg); b = z > best + 1e-4; best[b] = z[b]; ids[b] = i
    wood, water, grey = C['wood'], C['water'], C['grey']
    rule = {'trough': wood, 'legs': wood, 'braces': wood, 'straps': C['iron'], 'stones': ~water, 'water': water, 'spill': water}
    src = {}
    for i, n in enumerate(names):
        er = {'straps': 1, 'spill': 1, 'water': 1}.get(n, 2)
        sel = ndi.binary_erosion(ids == i, iterations=er) & fg & rule[n]
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        print('  source %-7s %5d px' % (n, int(sel.sum())))
    D = lambda st, prio, mir=None, parts=None: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts)
    TR = {'trough', 'straps'}; TS = {'legs', 'braces', 'stones'}
    views = [D(1, 1.)]
    views += [D(2, .9, wall_mirror(P), TR), D(2, .9, mirror_ax(2), {'trough'}), D(2, .8, compose(wall_mirror(P), mirror_ax(2)), {'trough'})]
    views += [D(2, .9, strap_mirror_z(P), {'straps'}), D(2, .8, compose(wall_mirror(P), strap_mirror_z(P)), {'straps'})]
    views += [D(2, .9, mirror_ax(0), TS), D(2, .9, trestle_mirror_z(P), TS), D(2, .8, compose(mirror_ax(0), trestle_mirror_z(P)), TS)]
    for j, pr in ((0, .9), (1, .85), (2, .8)):
        views += [D(3, pr, trestle_copy(P, j), TS), D(3, pr * .9, compose(trestle_copy(P, j), mirror_ax(0)), TS),
                  D(3, pr * .9, compose(trestle_copy(P, j), trestle_mirror_z(P)), TS)]
    for j, pr in ((1, .9), (2, .85), (3, .8)):
        views += [D(3, pr, strap_copy(P, j), {'straps'}), D(3, pr * .9, compose(strap_copy(P, j), wall_mirror(P)), {'straps'})]
    paint(Gd, names, views, src, zb, reg)
    for n in ('trough', 'water'): tile_blend(Gd[n]); print('tiling blend', n)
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
