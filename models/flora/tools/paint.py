# Paint the dense flora from the ONE drawing of each prop. The drawing is projected onto the dense vertices it can see (depth-tested
# against all the object's dense surfaces), weighted |n.d|^4; the hidden back takes the same drawing seen through the object (the
# nearest painted surface of the same part, facing the same way round), at lower priority; anything neither reaches takes its nearest
# painted neighbour of the same part. Each part reads its own cleaned copy of the drawing (other parts' colours bled over from its own
# pixels): leaves over a trunk are not painted onto the trunk, trunk seen between leaves is not painted onto the canopy, flowers are not
# painted onto the bush. The flowers themselves are solids placed once in 3D: each petal / centre facet takes a colour from the drawn
# flowers' own colours (darkest -> lightest), by how much it faces the drawing's light.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
ME = V.ME; F32 = np.float32; WEXP = 4
def splat_z(u, v, dep, shape, k=3):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = np.round(u + dx - (k - 1) / 2).astype(int); vi = np.round(v + dy - (k - 1) / 2).astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], dep[ok])
    return zb.reshape(H, Wd)
def zbuf_dense(P, F, proj, shape, nb=4):
    """depth buffer of the dense triangles: each triangle sampled at a barycentric grid (sub-pixel spacing), max depth per pixel"""
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32); u, v, d = proj(P)
    B = np.array([(i / nb, j / nb, 1 - (i + j) / nb) for i in range(nb + 1) for j in range(nb + 1 - i)], F32)
    for s0 in range(0, len(F), 200000):
        f = F[s0:s0 + 200000]
        uu = (B @ u[f].T).ravel(); vv = (B @ v[f].T).ravel(); dd = (B @ d[f].T).ravel()
        ui = np.round(uu).astype(int); vi = np.round(vv).astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
        np.maximum.at(zb, vi[ok] * Wd + ui[ok], dd[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); Gd = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; Gd[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
    return Gd
def paint_obj(Gd, name, pre, src, tol=.02, k=3):
    pr = V.proj(name); fr = V.flipz(pr); shape = V.sheet()[0].shape[:2]
    names = [n for n in Gd if n.startswith(pre + '_') and n in src]
    allv, allf = G.merge([(Gd[n]['v'], Gd[n]['f']) for n in Gd if n.startswith(pre + '_')])
    zf = zbuf_dense(allv, allf, pr, shape); zb = zbuf_dense(allv, allf, fr, shape)
    for n in names:
        g = Gd[n]; nv = len(g['v']); img = src[n]; acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy()
        for proj, zbuf, d, prio, thr in ((pr, zf, V.DIR, 1., False), (fr, zb, -V.DIR, .8, True)):
            u, vv, dep = proj(g['v']); vis = dep >= sample(zbuf, u, vv) - tol
            nd = np.clip(g['n'] @ d, 0, 1); w = nd ** WEXP * prio * vis
            if thr: w = w * (1 - seen)
            else: seen = np.clip(vis * nd / .2, 0, 1)
            c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
            w2 = nd * prio * vis * ((1 - seen) if thr else 1); acc2 += c * w2[:, None]; ws2 += w2     # grazing faces (tops seen edge-on)
        good = ws > .004; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good |= fb
        if (~good).any():
            key = np.hstack([g['v'], g['n'] * .03]); tr = cKDTree(key[good]); _, ix = tr.query(key[~good]); col[~good] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-10s painted from the drawing %.1f%% (rest from the nearest painted surface)' % (n, 100 * good.mean()), flush=True)
LIGHT = np.array([-.45, .75, .5], F32); LIGHT /= np.linalg.norm(LIGHT)
def art_palette(rgb, m, k=6):
    f = rgb[m].astype(F32); L = f @ np.array([.299, .587, .114], F32); o = np.argsort(L)
    return np.array([np.median(f[o[int(len(o) * a / k):max(int(len(o) * (a + 1) / k), int(len(o) * a / k) + 1)]], 0) for a in range(k)])
def palette_paint(g, cols, lo=0., hi=1.):
    s = np.clip(.5 + .5 * (g['n'] @ LIGHT), 0, 1); s = lo + (hi - lo) * s
    i = np.clip((s * (len(cols) - 1)).round().astype(int), 0, len(cols) - 1); g['col'] = cols[i].astype(np.uint8)
def main():
    t0 = time.time(); Gd = load(); rgb = V.sheet()[0]; pal = {}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    # ---- oak
    _, m, C = V.obj('oak'); green = C['green'] | (m & ndi.binary_dilation(C['green'], iterations=1) & ~C['bark'])
    bark = m & ~C['green'] & ~(C['orange'] & ~C['bark'])
    paint_obj(Gd, 'oak', 'o', {'o_canopy': V.bleed(rgb, green & m, 1), 'o_trunk': V.bleed(rgb, bark & ~ndi.binary_dilation(C['green'], iterations=1), 1)})
    # ---- birch: canopy = greens; trunk + branches = white bark, black marks, grey-brown branch bark
    _, m, C = V.obj('birch'); gz = ndi.binary_dilation(C['green'], iterations=1)
    paint_obj(Gd, 'birch', 'b', {'b_canopy': V.bleed(rgb, C['green'], 1), 'b_trunk': V.bleed(rgb, m & ~gz, 1)})
    # ---- pine
    _, m, C = V.obj('pine'); gz = ndi.binary_dilation(C['green'], iterations=1)
    paint_obj(Gd, 'pine', 'p', {'p_tiers': V.bleed(rgb, C['green'], 1), 'p_trunk': V.bleed(rgb, m & ~gz, 1)})
    # ---- mossy boulder: the big rock and the small rocks each read their own drawn pixels (rock and moss alike)
    import sculpt as SC
    _, m, C = V.obj('boulder'); sm = SC.boulder_masks(m); smalls = sm['left'] | sm['mid'] | sm['right']
    paint_obj(Gd, 'boulder', 'm', {'m_rock': V.bleed(rgb, m & ~ndi.binary_dilation(smalls, iterations=2), 1), 'm_small': V.bleed(rgb, smalls & m, 1)}, tol=.015)
    # ---- small rock
    _, m, C = V.obj('rock'); peb = SC.rock_masks(m)
    paint_obj(Gd, 'rock', 'r', {'r_main': V.bleed(rgb, m & ~ndi.binary_dilation(peb, iterations=2), 1), 'r_pebble': V.bleed(rgb, peb, 2)}, tol=.012)
    # ---- bush: leaves only (flower pixels bled over with leaf colours); flowers from the drawn flowers' colours
    _, m, C = V.obj('bush'); yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]; fl = np.zeros_like(m); flc = {'pink': np.zeros_like(m), 'white': np.zeros_like(m)}
    for (fu, fv), col in SC.FLOWERS:
        d = np.hypot(xx - fu, yy - fv) < 34; fl |= d; flc[col] |= d
    leaf = m & ~ndi.binary_dilation(fl & (C['pink'] | C['white'] | C['orange'] | ~C['green']), iterations=3) & C['green']
    paint_obj(Gd, 'bush', 'u', {'u_body': V.bleed(rgb, leaf, 1)}, tol=.012)
    H, S, Vv = V.hsv(rgb); cen = np.zeros_like(m)
    for (fu, fv), col in SC.FLOWERS: cen |= np.hypot(xx - fu, yy - fv) < 11
    pk = flc['pink'] & ~ndi.binary_dilation(cen, iterations=1) & (C['pink'] | ((H > 330) | (H < 20)) & (S > .15) & (Vv > .55))
    wt = flc['white'] & ~ndi.binary_dilation(cen, iterations=1) & (S < .35) & (Vv > .7)
    ce = cen & (H > 18) & (H < 55) & (S > .55)
    pal['pink'] = art_palette(rgb, pk); pal['white'] = art_palette(rgb, wt); pal['orange'] = art_palette(rgb, ce, 5)
    palette_paint(Gd['u_pink'], pal['pink'], 0., .85); palette_paint(Gd['u_white'], pal['white'], 0., .9); palette_paint(Gd['u_centre'], pal['orange'])
    for k in ('pink', 'white', 'orange'): print('flower palette', k, pal[k].round().astype(int).tolist())
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'n', 'col')})
    json.dump({k: v.tolist() for k, v in pal.items()}, open(ME + 'out/palettes.json', 'w'))
    views_img(Gd, ME + 'out/dense_views.png'); print('paint done', round(time.time() - t0, 1), 's')
def views_img(Gd, path):
    """dense painted models splatted at the art camera (top) above the drawings (bottom), plus a back view (middle)"""
    rgb = V.sheet()[0]; cols = []
    for name in V.NAMES:
        pre = {'oak': 'o', 'birch': 'b', 'pine': 'p', 'boulder': 'm', 'rock': 'r', 'bush': 'u'}[name]
        x0, y0, x1, y1 = V.OBJ[name]['box']; art = rgb[y0:y1, x0:x1]; out = []
        for back in (False, True):
            can = np.zeros_like(art); can[:] = (227, 184, 140); pr = V.proj(name)
            P = np.concatenate([g['v'] for n, g in Gd.items() if n.startswith(pre + '_')]); Cc = np.concatenate([g['col'] for n, g in Gd.items() if n.startswith(pre + '_')])
            if back: P = P * np.array([-1, 1, -1], F32)
            u, v, dep = pr(P); o = np.argsort(dep)
            for dx in range(2):
                for dy in range(2):
                    ui = (u[o] + dx).astype(int) - x0; vi = (v[o] + dy).astype(int) - y0; ok = (ui >= 0) & (ui < art.shape[1]) & (vi >= 0) & (vi < art.shape[0]); can[vi[ok], ui[ok]] = Cc[o][ok]
            out.append(can)
        cols.append(np.vstack(out + [art]))
    Hm = max(c.shape[0] for c in cols); img = np.hstack([np.pad(c, ((0, Hm - c.shape[0]), (0, 4), (0, 0)), constant_values=255) for c in cols])
    cv2.imwrite(path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
