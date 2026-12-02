# Paint the dense belfry (both states) from the four drawings. Each state is painted ONLY from its own two drawings (whole: wf, ws;
# sunk: sf, ss). Every dense vertex is projected into the drawings that face it (depth-tested against the game shapes, plants left
# out of the depth test because their drawn pixels are rejected below).
#  - Stone (walls, ledges, arches, ruin blocks, rocks): each low facet takes the ONE drawing that faces it most squarely (no averaging),
#    from that drawing's own accepted stone pixels; drawn leaves, grass and the flower in front of the wall (7 px round where our
#    plants stand) and other materials are rejected and filled from the nearest accepted stone pixel (the moss on the stones is kept).
#  - Other parts (door, bell, roof, glass, leaves...) blend the drawings by |n.d|^4 and only take their own drawn colours (each part's
#    colours spread outward from where the drawing shows them, so a part seen side-on never picks up the background or a neighbour).
#  - Surfaces no drawing shows: the -x side takes its mirror image on the +x side (the side drawing); the back (-z) takes the +x side
#    squeezed to the back's width (the front has the door and window, the back has none); the roof, rafters, ledges and sill backs mirror
#    their fronts; the belfry's inner faces are the same, darkened like the drawn shade inside. What is left: nearest painted point.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, protos as PR, shapes as S
ME = V.ME; WEXP = 4
CAMS = json.load(open(ME + 'out/cams.json')); RIG = json.load(open(ME + 'out/rig.json'))
VIEWS = {'whole': ('wf', 'ws'), 'sunk': ('sf', 'ss')}
PRIO = {'wf': 1.0, 'ws': .9, 'sf': 1.0, 'ss': .9}
STONE = ('stone', 'ruin', 'rock')
ALLOW = {'wood': ('wood', 'interior'), 'iron': ('wood', 'interior'), 'gold': ('gold',), 'bronze': ('gold', 'wood', 'interior'),
         'slate': ('slate', 'darkglass'), 'glass': ('glass', 'gold'), 'darkglass': ('darkglass', 'slate'), 'leaf': ('leaf', 'moss'),
         'flower': ('flower',), 'grass': ('leaf', 'moss')}
# where the drawings show the vines and the hibiscus (x0, y0, x1, y1): no green or pink there may paint a wall; where they show the
# boulders: the rocks take only these pixels; where they show the flowers: (centre u, v, radius px)
VINEBOX = {'wf': [(236, 815, 338, 952), (405, 850, 515, 1045)], 'ws': [(795, 822, 935, 1080)],
           'sf': [(262, 140, 398, 268), (422, 240, 508, 385)], 'ss': [(832, 150, 938, 392)]}
ROCKBOX = {'wf': [(185, 1112, 278, 1171), (452, 1110, 545, 1171)], 'ws': [(900, 1095, 1010, 1171)],
           'sf': [(160, 370, 235, 450), (218, 425, 268, 450), (482, 410, 558, 450)], 'ss': [(902, 412, 982, 450), (966, 390, 1042, 450)]}
FLOWER = {'wf': (467, 945, 22), 'ws': (873, 973, 22), 'sf': (477, 307, 21), 'ss': (863, 300, 20)}
MIRROR_Z = ('roof', 'roofunder', 'rafters', 'ledge', 'sill', 'axle', 'finial', 'belarch', 'belwall', 'ruin', 'cap')   # their backs mirror their fronts
def zbuffer(parts, proj, shape):
    """exact depth of the game shapes per picture pixel (max depth = nearest)"""
    H, W = shape; zb = np.full((H, W), -1e9, np.float32)
    for v, f in parts:
        u, vv, d = proj(v)
        for t in f:
            A = np.array((u[t[0]], vv[t[0]])); B = np.array((u[t[1]], vv[t[1]])); C = np.array((u[t[2]], vv[t[2]]))
            x0 = max(int(np.floor(min(A[0], B[0], C[0]))), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]))), W - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]))), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]))), H - 1)
            if x1 < x0 or y1 < y0: continue
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            l0 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            m = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
            if not m.any(): continue
            dd = l0 * d[t[0]] + l1 * d[t[1]] + l2 * d[t[2]]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], dd[m])
    return zb
def sample(img, u, v):
    H, W = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, W - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); l = np.load(ME + 'out/low.npz'); meta = RIG['meta']
    L = {n: (l[n + '_v'], l[n + '_f']) for n in meta}
    G = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], p=d[n + '_p'], kind=meta[n]['kind'], piece=meta[n]['piece'], state=meta[n]['state']) for n in meta}
    return L, G
def short(n): return n[2:] if n[:2] in ('w_', 's_') else n
def to_local(st, p, nr):
    if st == 'whole': return p.astype(np.float64), nr.astype(np.float64)
    M = np.array(RIG['M']); return (p - np.array((0, RIG['lift'], 0))) @ M, nr @ M
def to_state(st, p, nr):
    if st == 'whole': return p, nr
    M = np.array(RIG['M']); return p @ M.T + np.array((0, RIG['lift'], 0)), nr @ M.T
def proxy(name, q, qn):
    """where a point no drawing shows takes its colour from (tower frame): -x side -> its mirror on +x; back -> the +x side squeezed to
    the back's width (walls) or the mirrored front (roof, rafters, ledges...). Returns proxy points, normals, a darkening factor"""
    q = q.copy(); qn = qn.copy(); dark = np.ones(len(q), np.float32); n = short(name)
    bw, bd, by0, by1, bt = S.D['bel']
    inner = (np.abs(q[:, 0]) < bw - bt + .02) & (np.abs(q[:, 2]) < bd - bt + .02) & (q[:, 1] > by0 - .01) & (q[:, 1] < S.D['rafters'][1][2] + .05)
    dark[inner] = .55
    mx = qn[:, 0] < -.35; q[mx, 0] *= -1; qn[mx, 0] *= -1
    bk = qn[:, 2] < -.35
    if n in MIRROR_Z: q[bk, 2] *= -1; qn[bk, 2] *= -1
    else:
        hwq = np.where(q[bk, 1] < S.D['cap'][3], S.D['plinth'][0], S.hd_at(np.clip(q[bk, 1], 3.0, 6.0))[0]); hdq = np.where(q[bk, 1] < S.D['cap'][3], S.D['plinth'][1], S.hd_at(np.clip(q[bk, 1], 3.0, 6.0))[1])
        z2 = q[bk, 0] / hwq * hdq; q[bk, 0] = hwq; q[bk, 2] = -z2; qn[bk] = (1, 0, 0)
    return q, qn, dark
def paint(L, G):
    t = time.time(); rgb, fg, bg = V.sheet(); idx, dist = PR.label(rgb); inner = ndi.binary_erosion(fg, iterations=2)
    regm = {k: V.region(np.ones_like(fg), r) for k, r in V.REG.items()}
    Hh, Ss, Vv = V.hsv(rgb); cls = lambda *a: np.isin(idx, [PR.NAMES.index(x) for x in a])
    imgs = {}; okm = {}
    for kind, al in ALLOW.items():
        okm[kind] = cls(*al) & inner; imgs[kind] = V.bleed(rgb, okm[kind], 0)
    lum = rgb.astype(np.float32) @ np.array((.299, .587, .114))
    stone_base = (cls('stone', 'moss') | (cls('gold') & (Ss < .45))) & inner & ~((lum > 226) & (Ss < .25))     # no near-white glints
    flowerm = ndi.binary_dilation(cls('flower') | (((Hh > 300) | (Hh < 12)) & (Ss > .3) & (Vv > .5)), iterations=3)
    print('kind images', round(time.time() - t, 1), flush=True)
    views = {}
    for st, ks in VIEWS.items():
        solid = [L[n] for n in L if RIG['meta'][n]['state'] == st and not RIG['meta'][n]['piece'].endswith('plant')]
        plants = [L[n] for n in L if RIG['meta'][n]['state'] == st and RIG['meta'][n]['piece'].endswith('plant')]
        for k in ks:
            P = V.make_proj(CAMS[k]); zb = zbuffer(solid, P, fg.shape)
            thin = np.zeros(fg.shape, np.uint8)
            for v, f in plants:
                u, vv, _ = P(v); pts = np.round(np.stack([u, vv], 1)[f] * 4).astype(np.int32)
                for tri in pts: cv2.fillConvexPoly(thin, tri, 1, shift=2)
            thin = ndi.binary_dilation(thin > 0, iterations=7)
            vb = np.zeros(fg.shape, bool)
            for x0, y0, x1, y1 in VINEBOX[k]: vb[y0:y1, x0:x1] = True
            rb = np.zeros(fg.shape, bool)
            for x0, y0, x1, y1 in ROCKBOX[k]: rb[y0:y1, x0:x1] = True
            green = cls('leaf') | ((Hh > 50) & (Hh < 170) & (Ss > .3))
            fu, fv, fr = FLOWER[k]; yy_, xx_ = np.ogrid[:fg.shape[0], :fg.shape[1]]; vb |= (xx_ - fu) ** 2 + (yy_ - fv) ** 2 <= (fr + 8) ** 2   # the whole flower
            acc = {'stone': stone_base & ~(thin & cls('leaf', 'moss')) & ~flowerm & ~(vb & (green | cls('moss'))) & ~rb & ~((xx_ - fu) ** 2 + (yy_ - fv) ** 2 <= (fr + 8) ** 2)}
            if st == 'sunk': acc['stone'] |= cls('slate') & inner & ~thin
            acc['ruin'] = (acc['stone'] | (cls('interior', 'wood', 'slate', 'darkglass') & inner)) & ~flowerm
            acc['rock'] = rb & inner & (cls('stone', 'moss', 'slate') | (cls('gold') & (Ss < .45))) & ~cls('water')
            simg = {}
            for g, a in acc.items():
                _, (iy, ix) = ndi.distance_transform_edt(~a, return_indices=True); simg[g] = rgb[iy, ix]
            views[k] = (P, zb, simg); print('zbuffer', k, round(time.time() - t, 1), flush=True)
    for n, g in G.items():
        st = g['state']; kind = g['kind']
        if kind in STONE: stone(g, [(k, views[k]) for k in VIEWS[st]], regm); continue
        vtx = g['v']; nr = g['n']; N = len(vtx); acc = np.zeros((N, 3), np.float32); ws = np.zeros(N, np.float32); img = imgs[kind]; ok = okm[kind]
        for k in VIEWS[st]:
            P, zb, simg = views[k]; u, vv, d = P(vtx); nd = nr @ P.D
            nd = np.abs(nd) if g['piece'].endswith('plant') else np.clip(nd, 0, 1)
            vis = sample(regm[k], u, vv) & (nd > .05) & ((d >= sample(zb, u, vv) - .045) | g['piece'].endswith('plant'))
            c = sample(img, u, vv).astype(np.float32); here = sample(ok, u, vv)
            w = nd ** WEXP * PRIO[k] * vis * np.where(here, 1., .04)
            acc += c * w[:, None]; ws += w
        good = ws > .02; col = np.zeros((N, 3), np.float32); col[good] = acc[good] / ws[good][:, None]
        g['col'] = col; g['good'] = good
    pinkok = ((cls('flower') | (((Hh > 300) | (Hh < 15)) & (Ss > .2))) & (Vv > .62)) | (cls('gold', 'glass') & (Vv > .7))
    for n, g in G.items():
        if g['kind'] != 'flower': continue
        k = 'wf' if g['state'] == 'whole' else 'sf'; cu, cv, R = FLOWER[k]; J = json.load(open(os.path.join(S.HERE, 'vines.json')))['flowers'][0]
        c, nn = to_state(g['state'], np.array([J[0]], np.float64), np.array([J[1]], np.float64)); c = c[0]; nn = nn[0] / np.linalg.norm(nn[0])
        e1 = np.cross(nn, (0, 1., 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(nn, e1); r = J[2]
        disc_ = np.zeros(fg.shape, bool); yy, xx = np.ogrid[:fg.shape[0], :fg.shape[1]]; disc_ = ((xx - cu) ** 2 + (yy - cv) ** 2 <= (R + 2) ** 2) & pinkok
        _, (iy, ix) = ndi.distance_transform_edt(~disc_, return_indices=True); fimg = rgb[iy, ix]
        q = g['v'] - c; a = q @ e1; b = q @ (-e2 if e2[1] < 0 else e2)
        g['col'] = sample(fimg, cu - a / r * R, cv - b / r * R).astype(np.float32); g['good'][:] = True
    print('projected', round(time.time() - t, 1), flush=True)
    # what no drawing shows: proxies (mirror / turned side), then the nearest painted point of the same part
    for n, g in G.items():
        st = g['state']; dst = ~g['good']
        if dst.any() and n != 's_rocks':
            q, qn = to_local(st, g['v'][dst], g['n'][dst]); pq, pn, dark = proxy(n, q, qn)
            if st == 'sunk' and short(n) != 'ruin':      # keep the height above the water (the moss band follows the lake, not the tower)
                M = np.array(RIG['M']); yw = (q @ M.T)[:, 1]; pq[:, 1] = (yw - M[1, 0] * pq[:, 0] - M[1, 2] * pq[:, 2]) / M[1, 1]
            wq, wn = to_state(st, pq, pn)
            best = np.zeros(len(wq), np.float32); col = np.zeros((len(wq), 3), np.float32)
            for k in VIEWS[st]:
                P, zb, simg = views[k]; u, vv, d = P(wq); nd = np.clip(wn @ P.D, 0, 1)
                vis = sample(regm[k], u, vv) & (nd > .08) & (d >= sample(zb, u, vv) - .06)
                src = simg[g['kind']] if g['kind'] in STONE else imgs[g['kind']]
                w = nd ** WEXP * PRIO[k] * vis; c = sample(src, u, vv).astype(np.float32)
                take = w > best; col[take] = c[take]; best = np.maximum(best, w)
            okp = best > .01; sel = np.nonzero(dst)[0][okp]
            g['col'][sel] = col[okp] * dark[okp, None]; g['good'][sel] = True
    bw, bd, by0, by1, bt = S.D['bel']
    for n, g in G.items():
        dst = ~g['good']; inside = None
        if dst.any() and not g['piece'].endswith('plant') and n != 's_rocks':      # the shade inside the belfry (floor, inner walls)
            q, _ = to_local(g['state'], g['v'], g['n'])
            inside = dst & (np.abs(q[:, 0]) < bw - bt + .02) & (np.abs(q[:, 2]) < bd - bt + .02) & (q[:, 1] > S.D['ledge'][3] - .05) & (q[:, 1] < S.D['rafters'][1][2] + .05)
        if dst.any() and g['good'].any():
            key = np.hstack([g['v'], g['n'] * .4]); tr = cKDTree(key[g['good']]); dd, ix = tr.query(key[dst]); g['col'][dst] = g['col'][g['good']][ix]
            if inside is not None and g['state'] == 'whole': g['col'][inside] *= .55
        elif dst.any():
            src = okm.get(g['kind'], stone_base); g['col'][:] = np.median(rgb[src], 0)
        g['col'] = np.clip(g['col'], 0, 255).astype(np.uint8)
        print('%-12s %-9s painted from the art %5.1f%%' % (n, g['kind'], 100 * g['good'].mean()))
    print('paint done', round(time.time() - t, 1), flush=True)
def stone(g, views, regm):
    """each low facet takes the ONE drawing that faces it most squarely (no averaging); a point that drawing cannot see falls back to
    the other drawing; the drawing's own accepted pixels, holes filled from the nearest accepted pixel. Under the drawn water (sunk
    state) a point takes the stones as far above the waterline as it is below it (up the tower's axis; rocks straight up), a little darker"""
    vtx = g['v']; nr = g['n']; N = len(vtx); par = g['p']; npar = par.max() + 1; kind = g['kind']; dim = np.ones(N, np.float32)
    if g['state'] == 'sunk':
        W = RIG['water']; low = vtx[:, 1] < W - .05
        if low.any():
            ax = np.array((0, 1., 0)) if kind == 'rock' else np.array(RIG['M'])[:, 1]
            vtx = vtx.copy(); d = (W - vtx[low, 1]) * 2 + .12; vtx[low] = vtx[low] + d[:, None] * ax[None] / ax[1]; dim[low] = .8
    score = []; cols = []; viss = []
    for k, (P, zb, simg) in views:
        u, vv, d = P(vtx); nd = np.clip(nr @ P.D, 0, 1)
        vis = sample(regm[k], u, vv) & (nd > .08) & (d >= sample(zb, u, vv) - .045)
        w = nd ** WEXP * PRIO[k] * vis
        sc = np.bincount(par, w, npar) / np.maximum(np.bincount(par, None, npar), 1)
        score.append(sc[par]); cols.append(sample(simg[kind], u, vv).astype(np.float32)); viss.append(vis & (w > .01))
    score = np.stack(score, 1); order = np.argsort(-score, 1); col = np.zeros((N, 3), np.float32); good = np.zeros(N, bool)
    for r in range(len(views)):
        vi = order[:, r]; ok = ~good & np.stack(viss, 1)[np.arange(N), vi] & (score[np.arange(N), vi] > .005)
        C = np.stack(cols, 1)[np.arange(N), vi]; col[ok] = C[ok]; good |= ok
    g['col'] = col * dim[:, None]; g['good'] = good
def views_img(G, path):
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (225, 179, 139)
    for k in V.ORDER:
        st = V.STATE[k]; allv = np.concatenate([g['v'] for g in G.values() if g['state'] == st]); allc = np.concatenate([g['col'] for g in G.values() if g['state'] == st])
        P = V.make_proj(CAMS[k]); u, v, d = P(allv); o = np.argsort(d); x0, y0, x1, y1 = V.REG[k]
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= x0) & (ui < x1) & (vi >= y0) & (vi < y1)
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    L, G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()), flush=True)
    paint(L, G); views_img(G, ME + 'dbg/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'p')})
