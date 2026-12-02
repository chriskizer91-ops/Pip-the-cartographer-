# Paint the dense arch bridge from the one drawing: every dense vertex is projected into the drawing through the fitted camera
# (depth-tested against the game shapes) and takes the colour there. Each material only reads its own drawn colours: stone the
# pink-grey stone, wood the orange timber (and its sunlit post tops), grass the yellow-greens; each material's colours are spread outward
# from where the drawing shows them, so a part seen side-on, or hidden behind a post or a grass tuft in the drawing, never picks up the
# green screen or a neighbouring part's colour.
# Sides no drawing shows: the back of the bridge (-x) takes the front's paint (mirror through the middle of the deck), a hidden face of
# a post, rail or block takes its own opposite face (mirror through the block's centre), the arch's underside on the left half takes the
# drawn right half (mirror across the crown), and anything else is filled from the nearest painted vertex of the same part, or, far
# from any, tiled from a clean drawn patch of the same material.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(__file__))
import views as V, model, grass as GR
ME = V.ME
RIG = json.load(open(ME + 'out/rig.json')); OFF = np.array(RIG['off'], np.float32)
Q, CAM = model.params(); PROJ = V.make_proj(CAM)
def zbuffer(L, names, shape):
    H, W = shape; zb = np.full((H, W), -1e9, np.float32)
    for n in names:
        v = L[n + '_v'] + OFF; f = L[n + '_f']; u, vv, d = PROJ(v)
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
    L = {'names': list(meta), 'meta': meta}
    for n in meta: L[n + '_v'] = l[n + '_v']; L[n + '_f'] = l[n + '_f']
    G = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], p=d[n + '_p'], kind=meta[n]['kind'], piece=meta[n]['piece']) for n in meta}
    return L, G
SWATCH = {'stone': (954, 184, 979, 202), 'wood': (690, 72, 711, 100), 'grass': (925, 228, 975, 238)}
def swatch(rgb, kind, p, nr):
    """tile a clean drawn patch of this material over points p (build frame) in their face's plane, mirrored at the patch edges"""
    x0, y0, x1, y1 = SWATCH[kind]; W = x1 - x0; H = y1 - y0; ax = np.abs(nr).argmax(1); s = CAM['s']
    a = np.where(ax == 0, p[:, 2], p[:, 0]); b = np.where(ax == 1, p[:, 2], p[:, 1])
    def mir(t, L): t = np.mod(t, 2 * L); return np.where(t < L, t, 2 * L - 1 - t)
    uu = x0 + mir(np.round(a * s).astype(int), W); vv = y0 + mir(np.round(-b * s).astype(int), H)
    return rgb[vv, uu].astype(np.float32)
DECK = ('spanL', 'spanR', 'voussoirs', 'landing')
def deck_fill(G, cell=.02):
    """the walking surface, seen from above as one map (x across, z along): where the drawing hides it (behind posts and rails) the
    paving is copied from the nearest drawn paving a stone-course or two along or across the deck, so it keeps the drawn stone pattern"""
    xs = np.arange(-2.3, 2.3, cell); zs = np.arange(-4.6, 4.6, cell); H, W = len(zs), len(xs)
    acc = np.zeros((H, W, 3)); cnt = np.zeros((H, W))
    def cellof(p): return np.clip(((p[:, 2] + 4.6) / cell).astype(int), 0, H - 1), np.clip(((p[:, 0] + 2.3) / cell).astype(int), 0, W - 1)
    for n in DECK:
        g = G[n]; p = g['v'] + OFF; top = (g['n'][:, 1] > .5) & g['good']; r, c = cellof(p[top])
        np.add.at(acc, (r, c), g['col'][top]); np.add.at(cnt, (r, c), 1)
    has = cnt > 0; img = np.zeros((H, W, 3)); img[has] = acc[has] / cnt[has][:, None]; filled = has.copy()
    offs = []
    for k in (1, 2, 3, 4, 5, 6):
        for dz, dx in ((.45, 0), (-.45, 0), (0, .55), (0, -.55), (.45, .55), (-.45, -.55), (.45, -.55), (-.45, .55)):
            offs.append((int(round(dz * k / cell)), int(round(dx * k / cell))))
    for dr, dc in offs:
        need = ~filled
        if not need.any(): break
        rr, cc = np.nonzero(need); r2 = rr + dr; c2 = cc + dc; okk = (r2 >= 0) & (r2 < H) & (c2 >= 0) & (c2 < W)
        rr, cc, r2, c2 = rr[okk], cc[okk], r2[okk], c2[okk]; src = has[r2, c2]
        img[rr[src], cc[src]] = img[r2[src], c2[src]]; filled[rr[src], cc[src]] = True
    if (~filled).any():
        _, (iy, ix) = ndi.distance_transform_edt(~filled, return_indices=True); img = img[iy, ix]
    for n in DECK:
        g = G[n]; p = g['v'] + OFF; dst = (g['n'][:, 1] > .5) & ~g['good']
        if dst.any():
            r, c = cellof(p[dst]); g['col'][dst] = img[r, c]; g['src'][dst] = 1; g['good'][dst] = True
def components(f, nv):
    A = coo_matrix((np.ones(f.size), (np.repeat(np.arange(len(f)), 3), f.ravel())), shape=(len(f), nv)).tocsr()
    _, comp = connected_components(A @ A.T, directed=False); return comp
def paint(L, G):
    t = time.time(); rgb, fg, gk = V.sheet(); C, (H, S, Vv) = V.classes(rgb, fg, gk)
    tb = np.zeros_like(fg)
    for (x0, y0, x1, y1) in GR.TUFTS.values(): tb[y0:y1, x0:x1] = True
    greenish = ndi.binary_dilation(((H > 55) & (H < 150) & (S > .4) & (Vv > .3)) | C['grass'], iterations=2)
    ok = {'stone': C['stone'] & ~greenish,
          'wood': C['wood'] | (ndi.binary_erosion(fg, iterations=1) & (gk <= 18) & (H >= 15) & (H < 50) & (S > .25) & (Vv >= .97)),
          'grass': C['grass'] & tb & ndi.binary_erosion(fg, iterations=1)}
    imgs = {k: V.bleed(rgb, m, 0) for k, m in ok.items()}
    print('kind images', round(time.time() - t, 1), flush=True)
    names = L['names']; meta = L['meta']
    zbs = {'stone': zbuffer(L, [n for n in names if meta[n]['kind'] == 'stone'], fg.shape),
           'wood': zbuffer(L, [n for n in names if meta[n]['kind'] != 'grass'], fg.shape)}
    zbs['grass'] = zbuffer(L, names, fg.shape)
    # the deck's paving is drawn in warm tones too (some read as timber colours): deck tops may take stone or warm colours, except
    # within 2 px of a post or rail standing in front of them in the drawing
    woodcover = ndi.binary_dilation(zbs['wood'] > zbs['stone'] + .02, iterations=2)
    deckok = (C['stone'] | ok['wood']) & ~greenish & ~woodcover & ndi.binary_erosion(fg, iterations=1) & (gk <= 18)
    stub = np.zeros_like(fg); stub[126:174, 895:937] = True; deckok &= ~(stub & ok['wood'])     # the drawn curled rail end
    deckimg = V.bleed(rgb, deckok, 0); deckok_e = deckok
    print('zbuffers', round(time.time() - t, 1), flush=True)
    for n, g in G.items():
        kind = g['kind']; vtx = g['v'] + OFF; nr = g['n']; N = len(vtx)
        u, vv, d = PROJ(vtx); nd = nr @ PROJ.D
        vis = (nd > .12) & (d >= sample(zbs[kind], u, vv) - .03)
        col = np.zeros((N, 3), np.float32); col[vis] = sample(imgs[kind], u[vis], vv[vis])
        here = sample(ndi.binary_erosion(ok[kind], iterations=1) if kind != 'grass' else ok[kind], u, vv)
        if kind == 'stone':
            top = nr[:, 1] > .5; tv = top & (nd > .12) & (d >= sample(zbs['wood'], u, vv) - .03)
            vis = np.where(top, tv, vis); col[tv] = sample(deckimg, u[tv], vv[tv]); here = np.where(top, sample(deckok_e, u, vv), here)
        # stone the drawing hides behind a post, rail or grass is not taken from the drawing (it is filled from its twin below)
        good = vis & (here | (kind != 'stone'))
        g['col'] = col; g['good'] = good; g['src'] = np.where(good, 0, 9).astype(np.uint8)
    print('projected', round(time.time() - t, 1), flush=True)
    deck_fill(G)
    # ---- hidden sides
    for n, g in G.items():
        kind = g['kind']; p = g['v'] + OFF; nr = g['n']; good = g['good']; dst = ~good
        if not dst.any() or not good.any(): continue
        lf = L[n + '_f']; comp = components(lf, len(L[n + '_v'])); lv = L[n + '_v'] + OFF
        cc = np.zeros((comp.max() + 1, 3)); cnt = np.zeros(comp.max() + 1)
        np.add.at(cc, comp, lv[lf].mean(1)); np.add.at(cnt, comp, 1); cc /= np.maximum(cnt, 1)[:, None]
        if n in ('spanL', 'spanR', 'voussoirs', 'landing'): cc[:, 0] = 0.0          # the whole bridge mirrors through x = 0
        vc = comp[g['p']]; ctr = cc[vc]
        # arch underside, left half: copy the drawn right half across the crown
        if n == 'voussoirs':
            und = dst & (nr[:, 1] < .7) & (np.abs(nr[:, 0]) < .5) & (p[:, 2] > Q['zd'])
            src = good & (nr[:, 1] < .7) & (np.abs(nr[:, 0]) < .5) & (p[:, 2] < Q['zd'])
            if und.any() and src.any():
                key = lambda q_: np.stack([np.abs(q_[:, 2] - Q['zd']), q_[:, 1], q_[:, 0]], 1)
                tr = cKDTree(key(p[src])); _, ix = tr.query(key(p[und])); g['col'][und] = g['col'][src][ix]; g['good'] = good = good | und; g['src'][und] = 2; dst = ~good
        # mirror through the block's centre onto its own opposite face (same part, opposite normal)
        mp = p - 2 * ((p - ctr) * nr).sum(1, keepdims=True) * nr
        K = .6; gi_ = np.nonzero(good)[0]; gi_ = gi_[::len(gi_) // 300000 + 1]; tr = cKDTree(np.hstack([p[gi_], nr[gi_] * K]))
        dd, ix = tr.query(np.hstack([mp[dst], -nr[dst] * K])); hit = dd < .12
        di = np.nonzero(dst)[0]; g['col'][di[hit]] = g['col'][gi_][ix[hit]]; g['src'][di[hit]] = 3; g['good'][di[hit]] = True
        good = g['good']; dst = ~good
        if not dst.any(): continue
        # nearest painted vertex of the same part (with the same facing); far from any: a clean drawn patch of the material
        gi_ = np.nonzero(good)[0]; gi_ = gi_[::len(gi_) // 300000 + 1]
        tr = cKDTree(np.hstack([p[gi_], nr[gi_] * .3])); dd, ix = tr.query(np.hstack([p[dst], nr[dst] * .3]))
        di = np.nonzero(dst)[0]; near = dd < .35
        g['col'][di[near]] = g['col'][gi_][ix[near]]; g['src'][di[near]] = 4
        far = di[~near]
        if len(far): g['col'][far] = swatch(rgb, kind, p[far], nr[far]); g['src'][far] = 6
        g['good'][:] = True
    for n, g in G.items():
        g['col'] = np.clip(g['col'], 0, 255).astype(np.uint8)
        print('%-11s %-6s painted straight from the drawing %5.1f%%' % (n, g['kind'], 100 * (g['src'] == 0).mean()))
    print('paint done', round(time.time() - t, 1), flush=True)
def views_img(G, path, key='col'):
    """the painted dense sculpt splatted at the drawing's camera, beside the drawing"""
    rgb = V.sheet()[0]; x0, y0, x1, y1 = V.REG; canvas = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); canvas[:] = (227, 184, 140)
    allv = np.concatenate([g['v'] for g in G.values()]) + OFF; allc = np.concatenate([g[key] for g in G.values()])
    u, v, d = PROJ(allv); o = np.argsort(d)
    for dx in range(2):
        for dy in range(2):
            ui = (u[o] + dx).astype(int) - x0; vi = (v[o] + dy).astype(int) - y0; okk = (ui >= 0) & (ui < x1 - x0) & (vi >= 0) & (vi < y1 - y0)
            canvas[vi[okk], ui[okk]] = allc[o][okk]
    out = np.hstack([canvas, rgb[y0:y1, x0:x1]]); out = cv2.resize(out, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(path, cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
def other_views(G, path):
    """the painted dense sculpt from four other directions (back, other end, low front, top) to check the hidden sides"""
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g['col'] for g in G.values()]); tiles = []
    for th, ph in ((np.radians(180 + 65), .3), (np.radians(-60), .35), (np.radians(90), -.05), (np.radians(30), 1.2)):
        P = V.make_proj(dict(th=th, ph=ph, s=60, u0=300, v0=230)); u, v, d = P(allv); o = np.argsort(d); img = np.zeros((420, 600, 3), np.uint8); img[:] = (227, 184, 140)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); okk = (ui >= 0) & (ui < 600) & (vi >= 0) & (vi < 420); img[vi[okk], ui[okk]] = allc[o][okk]
        tiles.append(img)
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    L, G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()), flush=True)
    paint(L, G); views_img(G, ME + 'dbg/dense_view.png'); other_views(G, ME + 'dbg/dense_other.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'p', 'src')})
