# Paint the dense drawbridge from the two drawings (K3 sheet, bottom row: raised, lowered). Each drawing is projected onto the dense
# vertices it can see in its own pose (raised: the deck turned up to the fitted angle; lowered: flat), depth-tested against the game
# shapes (chain links included), blended by |n.d|^4.
# Clean colours: every face group (stone, plate, ring, rod, banner, deck top / sides / underside, braces, iron caps, chain link, leaves,
# flower) reads its own cleaned copy of the drawing: only pixels where that group is the front-most game shape in that drawing (an id
# buffer of the fitted shapes, eroded) AND that have the group's colours (stone: no banner / chain / green / pink; wood: no iron /
# green / pink / banner red; iron: grey only; banner: no grey or green; leaves: green; flower: pink), bled outward over everything else.
# The chain link is ONE piece copied along both chains: every dense point of it gathers the drawn chain from every copy that both
# drawings see (raised and lowered chains), so the link carries the drawn iron's average look.
# What neither drawing shows is filled only where nothing was painted: towers' right faces from their drawn left faces (mirrored
# about each tower's centre), towers' backs from their fronts, banner backs from their fronts, the deck's right side from its left,
# then the nearest painted surface of the same group facing the same way.
# Output: out/dense_painted.npz (v, n, col per piece), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4; GR = S.GR; gi = GR.index
def zbuf_tris(v, f, proj, shape, reg, val=None):
    H, Wd = shape; zb = np.full((H, Wd), -1e9, F32); ib = np.full((H, Wd), -1, np.int32); u, vv, d = proj(np.asarray(v, F32))
    for ti, (a, b, c) in enumerate(f):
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
        z = l0 * d[a] + l1 * d[b] + l2 * d[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; isub = ib[y0:y1 + 1, x0:x1 + 1]; w = m & (z > sub)
        sub[w] = z[w]; isub[w] = ti if val is None else val[ti]
    return zb, ib
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def bleed_reg(rgb, m, reg, pad=60):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], 0); return out
def rule(g, C, H, Sa, Va):
    no = lambda *k: ~np.isin(C, k)
    yellow = (H >= 30) & (H < 62) & (Sa > .45) & (Va > .55)
    if g == 'stone': return no(2, 3, 4, 5)
    if g in ('plate', 'rod', 'deck_top', 'deck_side', 'deck_under', 'brace'): return no(2, 3, 4, 5)
    if g == 'link': return (Sa < .2) & (Va > .12) & no(4)
    if g in ('ring', 'iron'): return C == 3
    if g == 'banner': return ((C == 2) | yellow | ((C == 1) & (Sa > .6))) & no(3, 4)
    if g == 'leaf': return C == 4
    if g == 'flower': return (C == 5) | (yellow & (Va > .7))
def main():
    t0 = time.time(); rig = json.load(open(ME + 'out/rig.json')); fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; sh = np.array(rig['shift'])
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz'); names = ['base', 'deck', 'link']
    low = {n: (L[n + '_v'].astype(np.float64), L[n + '_f'], L[n + '_g']) for n in names}
    Gd = {n: dict(v=d[n + '_v'], n=d[n + '_n'], p=d[n + '_p']) for n in names}
    for n in names: Gd[n]['grp'] = low[n][2][Gd[n]['p']]
    rgb, fgs, _ = V.sheet(); C = V.classes(rgb); H_, S_, V_ = V.hsv(rgb); shape = rgb.shape[:2]
    h = np.array(rig['hinge'])
    def dpose(a): R = S.rot_x(-a); return lambda p, nn: ((np.asarray(p, np.float64) - h) @ R.T + h, np.asarray(nn, np.float64) @ R.T)
    ang = {'raised': rig['up'], 'lowered': 0.0}
    def link_frames(a):
        Pq = dict(P); out = []
        for A, B in S.anchors(Pq, a): out += S.chain_frames(A + sh, B + sh, 99, S.LINK['ll'])
        return out
    views = {}
    for vw in V.VIEWS:
        proj = V.make_proj(rig['cams'][vw]); reg = V.REGS[vw]; dp = dpose(ang[vw])
        lv, lf, lg = low['link']; LV = []; LF = []; o = 0
        for c, R, _ in link_frames(ang[vw]): LV.append(c + lv @ R); LF.append(lf + o); o += len(lv)
        parts = [(low['base'][0], low['base'][1], low['base'][2]), (dp(low['deck'][0], low['deck'][0])[0], low['deck'][1], low['deck'][2]),
                 (np.concatenate(LV), np.concatenate(LF), np.full(len(LF) * len(lf), gi('link')))]
        allv, allf = G.merge([(v, f) for v, f, g in parts]); gval = np.concatenate([g for v, f, g in parts])
        zb, ib = zbuf_tris(allv, allf, proj, shape, reg, gval); fg = ndi.binary_erosion(fgs[vw], iterations=1); src = {}
        for g in GR:
            k = gi(g); er = 1 if g in ('link', 'ring', 'rod', 'iron', 'leaf', 'flower', 'brace', 'deck_side') else 2
            sel = ndi.binary_erosion(ib == k, iterations=er) & fg & rule(g, C, H_, S_, V_)
            if sel.sum() < 15: sel = ndi.binary_dilation(ib == k, iterations=2) & fg & rule(g, C, H_, S_, V_)
            if sel.sum() < 8: continue
            src[k] = bleed_reg(rgb, sel, reg); print('  %-8s source %-10s %6d px' % (vw, g, int(sel.sum())), flush=True)
        views[vw] = dict(proj=proj, zb=zb, src=src, dp=dp, frames=link_frames(ang[vw]))
    print('sources ready', round(time.time() - t0, 1), flush=True)
    def project(n, p, nn, gate, acc, ws, prio=1.0, seen=None):
        g = Gd[n]
        for vw, W_ in views.items():
            if n == 'link':
                for c, R, _ in W_['frames']:
                    pp = c + p @ R; qn = nn @ R; u, vv, dep = W_['proj'](pp)
                    vis = (dep >= sample(W_['zb'], u, vv) - .02).astype(F32); nd = np.abs(qn @ W_['proj'].D).astype(F32)
                    img = W_['src'].get(gi('link'))
                    if img is None: continue
                    w = (nd + .01) ** 2 * vis * gate; c_ = sample(img, u, vv).astype(F32); acc += c_ * w[:, None]; ws += w
                    np.maximum(seen, nd * vis * gate, out=seen)
                continue
            pp, qn = (W_['dp'](p, nn) if n == 'deck' else (p, nn)); u, vv, dep = W_['proj'](pp)
            vis = (dep >= sample(W_['zb'], u, vv) - .015).astype(F32); nd = np.clip(qn @ W_['proj'].D, 0, 1).astype(F32)
            for k, img in W_['src'].items():
                sel = (g['grp'] == k) & (gate > 0)
                if not sel.any(): continue
                w = (nd[sel] + .003) ** WEXP * vis[sel] * prio; c_ = sample(img, u[sel], vv[sel]).astype(F32); acc[sel] += c_ * w[:, None]; ws[sel] += w
                seen[sel] = np.maximum(seen[sel], nd[sel] * vis[sel])
    tc = [(-P['txL'], -P['hd'] + sh[2]), (P['txR'], -P['hd'] + sh[2])]
    def tower_mirror(axis):
        def m(p, nn):
            p = p.copy(); nn = nn.copy(); left = p[:, 0] < 0
            for side, (cx, cz) in zip((True, False), tc):
                s_ = left == side
                if axis == 0: p[s_, 0] = 2 * cx - p[s_, 0]; nn[s_, 0] *= -1
                else: p[s_, 2] = 2 * cz - p[s_, 2]; nn[s_, 2] *= -1
            return p, nn
        return m
    def flip_banner(p, nn):
        p = p.copy(); nn = nn.copy(); b = nn[:, 2] < -.5; p[b, 2] += .05; nn[b, 2] *= -1; return p, nn
    def mirror_x0(p, nn): p = p.copy(); nn = nn.copy(); p[:, 0] *= -1; nn[:, 0] *= -1; return p, nn
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32)
        seen = np.zeros(nv, F32); project(n, g['v'].astype(np.float64), g['n'].astype(np.float64), np.ones(nv, F32), acc, ws, seen=seen)
        good = seen > .04; s1 = good.mean()
        fills = []
        if n == 'base': fills = [(tower_mirror(0), np.isin(g['grp'], [gi('stone')])), (tower_mirror(2), np.isin(g['grp'], [gi('stone')])), (flip_banner, g['grp'] == gi('banner'))]
        if n == 'deck': fills = [(mirror_x0, np.ones(nv, bool))]
        for fn, allow in fills:
            m = ~good & allow
            if not m.any(): continue
            p2, n2 = fn(g['v'].astype(np.float64), g['n'].astype(np.float64)); a0 = acc.copy(); w0 = ws.copy(); acc[m] = 0; ws[m] = 0
            s0 = seen.copy(); seen[m] = 0; project(n, p2, n2, m.astype(F32), acc, ws, .9, seen=seen); acc[~m] = a0[~m]; ws[~m] = w0[~m]; seen[~m] = s0[~m]; good = seen > .04
        col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; s2 = good.mean(); dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .08, g['grp'][:, None] * 10.]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-5s painted from the drawings %.1f%%, + mirrored copies %.1f%%, rest nearest' % (n, 100 * s1, 100 * s2), round(time.time() - t0, 1), flush=True)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, rig, rgb, views)
def views_img(Gd, rig, rgb, views):
    """the painted dense model splatted at both drawings' cameras beside the drawings, and from behind"""
    rows = []
    for vw in V.VIEWS:
        x0, y0, x1, y1 = V.REGS[vw]; W_ = views[vw]; ims = []
        for back in (False, True):
            can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140); P_ = []; C_ = []
            for n, g in Gd.items():
                if n == 'link':
                    for c, R, _ in W_['frames']: P_.append(c + g['v'] @ R); C_.append(g['col'])
                else: P_.append(W_['dp'](g['v'], g['n'])[0] if n == 'deck' else g['v']); C_.append(g['col'])
            P_ = np.concatenate(P_); C_ = np.concatenate(C_)
            if back: P_ = P_ @ S.rot_y(np.pi).T
            u, v, dep = W_['proj'](P_); o = np.argsort(dep)
            for dx in range(2):
                for dy in range(2):
                    ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
            ims.append(can)
        rows.append(np.hstack([ims[0], rgb[y0:y1, x0:x1], ims[1]]))
    w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
