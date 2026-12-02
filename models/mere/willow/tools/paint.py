# Paint the dense coconut palm from the drawing (K1 sheet, top row left). The drawing is projected onto the dense vertices it can see
# (depth-tested against the game shapes), blended by |n.d|^4 (|.| because the fronds are two-sided). Every part reads its own cleaned
# copy of the sheet: only pixels where that part is the front-most game shape in the drawing (an id buffer of the fitted shapes,
# eroded) AND that have the part's colour (leaf green / bark / coconut) AND that are clear of the magenta screen (views.clean_fg:
# eroded off the outline, no magenta tint) - those colours are then bled outward over everything else, so no magenta fringe, no bark
# on a frond and no frond on a coconut can be painted. What the drawing does not show is filled in a second stage:
#   trunk: turned about its axis in 1/7 turns (the rings and bark of the drawn front, carried round)
#   fronds: their own bled colours where another frond or a coconut hides them (no depth test), so a frond keeps its own greens
#   coconuts: turned about their own upright axis in 1/5 turns from a copy WITHOUT the dark eyes (so the eyes exist once, as drawn)
#   (the two back fronds f8 / f9 are not painted: they share the drawn f5 / f6 texture in the bake)
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4
SKIP = ()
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
def bleed_reg(rgb, m, reg, pad=150):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1]); return out
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def turn_about(a, c):
    R = rot_y(a); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def paint(Gd, names, views, src, zb):
    t = time.time()
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32); two = S.TWO(n)
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zb, u, vv) - .012).astype(F32) if vw.get('ztest', True) else np.ones(nv, F32)
                nd = nn @ vw['proj'].D; nd = np.abs(nd) if two else np.clip(nd, 0, 1)
                nd = np.maximum(nd, .05) if not vw.get('ztest', True) else nd
                img = src[n][vw.get('src', 1)]
                if vw.get('mind'): vis = vis * (nd >= vw['mind'])      # grazing views of a crown are skipped (stretched art); turned views fill them
                w = nd ** WEXP * vw['prio'] * vis * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
            seen = np.maximum(seen, seen_st)
        good = ws > 1e-4; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .08]); _, ix = cKDTree(key[good]).query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-6s painted from the art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def main():
    rig = json.load(open(ME + 'out/rig.json')); proj = V.make_proj(rig['cam'])
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    pn = [n for n in names if n not in SKIP]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in pn}; del d
    rgb, fg, mag = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    clean = V.clean_fg(fg, mag, 1)
    allv = np.concatenate([low[n][0] for n in names]); offs = np.cumsum([0] + [len(low[n][0]) for n in names])
    allf = np.concatenate([low[n][1] + offs[i] for i, n in enumerate(names)]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best; best[b] = z[b]; ids[b] = i
    leaf = C['leaf']; pink = C['pink']; bark = C['bark']
    rules = lambda n: leaf if n[0] in 'cib' else (bark if (n == 'trunk' or n[0] == 'l') else (~leaf if n.startswith('flow') else ~leaf & ~pink))
    src = {}
    for i, n in enumerate(names):
        rule = rules(n); own = ids == i
        sel = ndi.binary_erosion(own, iterations=1) & clean & rule
        if sel.sum() < 30: sel = ndi.binary_dilation(own, iterations=3) & clean & rule
        if sel.sum() < 30 and n[0] == 'l': sel = (ids == names.index('trunk')) & clean & rule      # hidden boughs: the trunk's bark
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        if n == 'trunk' or n[0] == 'l': src[n][1] = cv2.medianBlur(src[n][1], 3)     # thin dark facet lines alias into specks at game texel size
        print('  source %-6s %5d px' % (n, int(sel.sum())))
    gleaf = bleed_reg(rgb, ndi.binary_erosion(fg, iterations=1) & clean & leaf, reg)   # every drawn frond pixel (for unseen leaf areas)
    for n in src:
        if n[0] in 'cib': src[n][2] = gleaf
    D = lambda st, prio, mir=None, parts=None, **kw: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts, **kw)
    # trunk: turned about its own (leaning, twisting) axis in 1/7 turns: each vertex turns about the axis point at its height
    tv = low['trunk'][0]; ac = np.array([tv[i * 7:(i + 1) * 7].mean(0) for i in range(len(tv) // 7)])
    def axis_turn(a):
        R = rot_y(a)
        def m(p, nn):
            c = np.stack([np.interp(p[:, 1], ac[:, 1], ac[:, 0]), p[:, 1], np.interp(p[:, 1], ac[:, 1], ac[:, 2])], 1).astype(F32)
            return (p - c) @ R.T + c, nn @ R.T
        return m
    cr = {n for n in pn if n[0] == 'c'}
    views = [D(1, 1., None, set(pn) - cr), D(1, 1., None, cr, mind=.4)]
    views += [D(2, .9 - .02 * min(j, 7 - j), axis_turn(2 * np.pi * j / 7), {'trunk'}) for j in range(1, 7)]
    # crowns: the hidden back half takes the drawn front half mirrored front-to-back through the crown's axis (z-tested)
    for n in pn:
        if n[0] in 'ci':
            az = float(low['c' + n[1:]][0][0][2])
            def mirz(p, nn, az=az): q = p.copy(); q[:, 2] = 2 * az - q[:, 2]; m_ = nn.copy(); m_[:, 2] *= -1; return q, m_
            views += [D(2, .85, mirz, {n}, mind=.4 if n[0] == 'c' else 0)]
            ax = low['c' + n[1:]][0][0]          # still unseen: the crown turned about its own upright axis (z-tested), nearest turns first
            views += [D(3, .9 - .03 * min(j, 10 - j), turn_about(2 * np.pi * j / 10, (ax[0], 0, ax[2])), {n}) for j in (1, 2, 3, 7, 8, 9)]
    views += [D(4, .8, None, {n for n in pn if n[0] in 'cib'}, ztest=False, src=2)]
    views += [D(4, .8, None, {n for n in pn if n[0] in 'fl'}, ztest=False)]
    for n in ('rockL', 'rockR'):
        c = Gd[n]['v'].mean(0)
        views += [D(2, .9 - .02 * min(j, 6 - j), turn_about(2 * np.pi * j / 6, (c[0], 0, c[2])), {n}) for j in range(1, 6)]
    paint(Gd, pn, views, src, zb)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, proj, rgb)
def views_img(Gd, proj, rgb):
    """the painted dense model splatted at the drawing's camera, from the back, beside the drawing"""
    x0, y0, x1, y1 = V.REG; out = []
    P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
    for back in (False, True):
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140); P = P_
        if back: P = P_ @ rot_y(np.pi).T
        u, v, dep = proj(P); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(np.hstack(out), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
