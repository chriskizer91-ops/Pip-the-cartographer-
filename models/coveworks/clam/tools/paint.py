# Paint the dense clam from the two drawings (K2 sheet, bottom row: closed, open with the pearl). Each drawing is projected onto the
# dense vertices it can see in its own pose (closed: the lid shut; open: the lid turned up about the hinge to the fitted open angle),
# depth-tested against the game shapes, blended by |n.d|^4.
# Clean colours: every face group (lid dome, lid rim band, lid lip, lid inside, bottom band, bottom outside, bottom lip, bottom inside,
# pearl) reads its own cleaned copy of the drawing: only the pixels where that group is the front-most game shape in that drawing (an id
# buffer of the fitted shapes, eroded) AND that have the group's colour (cream bands and lips: cream / white; pink outside: no dark gap;
# insides: no cream; pearl: inside the drawn pearl circle; nothing else may use the pearl's pixels), with those colours bled outward
# over everything else - so the green screen, the dark gap, the pearl or the next band never paints a face side-on.
# The insides, the lips and the pearl are painted from the open drawing only (in the closed one they are hidden or in the dark gap).
# What neither drawing shows is filled only where nothing was painted: 1. the left-right mirror (the clam is symmetric);
# 2. the same facet two scallops along the same ring (rib to rib, from the best-seen rib of the same kind); 3. nearest painted surface.
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4
GROUPS = {'lid': {0: 'lid_band', 1: 'lid_band', 2: 'lid_dome', 3: 'lid_dome', 4: 'lid_lip', 5: 'lid_in', 6: 'lid_in'},
          'bottom': {0: 'bot_band', 1: 'bot_band', 2: 'bot_ext', 3: 'bot_lip', 4: 'bot_in', 5: 'bot_in'}, 'pearl': {0: 'pearl'}}
GN = ['lid_band', 'lid_dome', 'lid_lip', 'lid_in', 'bot_band', 'bot_ext', 'bot_lip', 'bot_in', 'pearl']
OPEN_ONLY = {'lid_lip', 'lid_in', 'bot_lip', 'bot_in', 'pearl'}
CLOSED_ONLY = {'lid_band', 'lid_dome'}       # the open drawing sees the lid's outside only edge-on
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
def bleed_reg(rgb, m, reg, pad=120, erode=0):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
def lid_turn(rig, ang):
    """(p, n) -> (p, n) turning the stored (closed) lid up about the hinge by ang - closed"""
    h = np.asarray(rig['hinge'], F32); a = -(ang - rig['closed']); c, s = np.cos(a), np.sin(a); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F32)
    return lambda p, n: ((p - h) @ R.T + h, n @ R.T)
def main():
    t0 = time.time(); rig = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = ['lid', 'bottom', 'pearl']
    low = {n: (L[n + '_v'], L[n + '_f'], L[n + '_m']) for n in names}
    Gd = {n: dict(v=d[n + '_v'], n=d[n + '_n'], p=d[n + '_p']) for n in names}
    for n in names: Gd[n]['grp'] = np.array([GN.index(GROUPS[n][b]) for b in low[n][2][:, 0]])[Gd[n]['p']]
    rgb, fgs, _ = V.sheet(); C = V.classes(rgb); shape = rgb.shape[:2]
    pose = {'closed': lid_turn(rig, rig['closed']), 'open': lid_turn(rig, rig['open'])}
    PE = (1282.0, 876.0, 40.5); yy, xx = np.mgrid[0:shape[0], 0:shape[1]]; pc = (xx - PE[0]) ** 2 + (yy - PE[1]) ** 2 <= PE[2] ** 2
    views = {}
    for vw in ('closed', 'open'):
        proj = V.make_proj(rig['cams'][vw]); reg = V.REGS[vw]
        pv = {n: (pose[vw](low[n][0], low[n][0])[0] if n == 'lid' else low[n][0]) for n in names}
        allv, allf = G.merge([(pv[n], low[n][1]) for n in names]); gval = np.concatenate([[GN.index(GROUPS[n][b]) for b in low[n][2][:, 0]] for n in names])
        zb, ib = zbuf_tris(allv, allf, proj, shape, reg, gval); fg = ndi.binary_erosion(fgs[vw], iterations=1); src = {}
        for gi, g in enumerate(GN):
            if (vw == 'closed' and g in OPEN_ONLY) or (vw == 'open' and g in CLOSED_ONLY): continue
            if g == 'pearl': rule = pc
            elif g.endswith('band') or g.endswith('lip'): rule = (C == 1) | (C == 3)
            elif g.endswith('in'): rule = (C == 0) | (C == 2)
            else: rule = (C == 0) | (C == 1) | (C == 3)
            if g != 'pearl' and vw == 'open': rule = rule & ~ndi.binary_dilation(pc, iterations=2)
            er = 2
            sel = ndi.binary_erosion(ib == gi, iterations=er) & fg & rule
            if ndi.binary_erosion(sel).sum() < 30: sel = ndi.binary_dilation(ib == gi, iterations=2) & fg & rule
            if sel.sum() < 10: continue
            src[gi] = bleed_reg(rgb, sel, reg); print('  %-6s source %-8s %6d px' % (vw, g, int(sel.sum())), flush=True)
        views[vw] = dict(proj=proj, zb=zb, src=src)
    print('sources ready', round(time.time() - t0, 1), flush=True)
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32)
        def project(p, nn, prio_open=.9, gate=None):
            for vw in ('closed', 'open'):
                W_ = views[vw]; pp, qn = (pose[vw](p, nn) if n == 'lid' else (p, nn)); u, vv, dep = W_['proj'](pp)
                vis = (dep >= sample(W_['zb'], u, vv) - .012).astype(F32); nd = np.clip(qn @ W_['proj'].D, 0, 1)
                pr = 1.0 if vw == 'closed' else prio_open
                for gi, img in W_['src'].items():
                    sel = g['grp'] == gi
                    if gate is not None: sel &= gate
                    if not sel.any(): continue
                    w = nd[sel] ** WEXP * vis[sel] * pr; c = sample(img, u[sel], vv[sel]).astype(F32)
                    acc[sel] += c * w[:, None]; ws[sel] += w
        project(g['v'], g['n'])
        good = ws > .02; s1 = good.mean()
        # 1. the left-right mirror, where nothing was painted
        if (~good).any():
            m = ~good; p2 = g['v'].copy(); n2 = g['n'].copy(); p2[:, 0] *= -1; n2[:, 0] *= -1
            a0 = acc.copy(); w0 = ws.copy(); acc[m] = 0; ws[m] = 0; project(p2, n2, gate=m); acc[~m] = a0[~m]; ws[~m] = w0[~m]
            good = ws > .02
        if n == 'pearl' and (~good).any():        # the pearl's hidden back: turned copies about its upright axis
            c0 = g['v'].mean(0)
            for ang in (np.pi / 2, -np.pi / 2, np.pi):
                m = ~good
                if not m.any(): break
                R = S.rot_y(ang).astype(F32); p2 = (g['v'] - c0) @ R.T + c0; n2 = g['n'] @ R.T
                a0 = acc.copy(); w0 = ws.copy(); acc[m] = 0; ws[m] = 0; project(p2, n2, gate=m); acc[~m] = a0[~m]; ws[~m] = w0[~m]; good = ws > .02
        col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; s2 = good.mean()
        # 2. rib to rib: the same facet on the best-seen rib of the same kind (same band, same parity), same place on the facet
        if n != 'pearl' and (~good).any():
            lv, lf, lm = low[n]; par = g['p']; first = {}
            for fi, (b, k, nst) in enumerate(lm): first.setdefault((b, k), fi)
            frac = {}
            for (b, k) in first: sel = (lm[par, 0] == b) & (lm[par, 1] == k); frac[(b, k)] = good[sel].mean() if sel.any() else 0
            tree = cKDTree(np.hstack([g['v'][good], g['n'][good] * .05])); gc = col[good]; bad = np.nonzero(~good)[0]
            fb = par[bad]; Q = np.zeros((len(bad), 3), np.float64); ok = np.zeros(len(bad), bool)
            A = lv[lf[fb, 0]].astype(np.float64); B = lv[lf[fb, 1]].astype(np.float64); Cc = lv[lf[fb, 2]].astype(np.float64); p = g['v'][bad].astype(np.float64)
            v0_, v1_, v2_ = B - A, Cc - A, p - A; d00 = (v0_ * v0_).sum(1); d01 = (v0_ * v1_).sum(1); d11 = (v1_ * v1_).sum(1); d20 = (v2_ * v0_).sum(1); d21 = (v2_ * v1_).sum(1)
            den = d00 * d11 - d01 * d01; bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
            tgt = np.zeros(len(bad), int); nst_ = lm[fb, 2]; b_ = lm[fb, 0]; k_ = lm[fb, 1]
            for key in set(zip(b_.tolist(), k_.tolist())):
                b, k = key; nst = int(lm[first[key], 2]); per2 = 2 if nst == S.N else 4     # two scallops along: 2 steps on N rings, 4 on 2N rings
                cand = [(frac.get((b, kk), 0) - .002 * min((kk - k) % nst, (k - kk) % nst), kk) for kk in range(nst) if (kk - k) % per2 == 0 and kk != k]
                if not cand: continue
                sc, kk = max(cand)
                if sc < .5: continue
                sel = (b_ == b) & (k_ == k); tgt[sel] = first[(b, kk)] + (fb[sel] - first[key]); ok[sel] = True
            if ok.any():
                T = tgt[ok]; Q = bu[ok, None] * lv[lf[T, 0]] + bv[ok, None] * lv[lf[T, 1]] + bw[ok, None] * lv[lf[T, 2]]
                fnT = np.cross(lv[lf[T, 1]] - lv[lf[T, 0]], lv[lf[T, 2]] - lv[lf[T, 0]]); fnT /= np.linalg.norm(fnT, axis=1, keepdims=True)
                _, ix = tree.query(np.hstack([Q, fnT * .05])); col[bad[ok]] = gc[ix]; good[bad[ok]] = True
        s3 = good.mean(); dst = ~good
        if dst.any() and good.any():      # 3. nearest painted surface of the same group facing the same way
            key = np.hstack([g['v'], g['n'] * .08, g['grp'][:, None] * 10.]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-7s painted from the drawings %.1f%%, + mirror %.1f%%, + rib copy %.1f%%, rest nearest' % (n, 100 * s1, 100 * s2, 100 * s3), round(time.time() - t0, 1), flush=True)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, rig, rgb, pose)
def views_img(Gd, rig, rgb, pose):
    """the painted dense model splatted at both drawings' cameras (closed, open), beside the drawings, and from the back / below-left"""
    out = []
    for vw, yaw in (('closed', 0), ('open', 0), ('closed', np.pi), ('open', -1.2)):
        x0, y0, x1, y1 = V.REGS[vw]; cam = dict(rig['cams'][vw]); can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        P_ = []; C_ = []
        for n, g in Gd.items():
            p = pose[vw](g['v'], g['n'])[0] if n == 'lid' else g['v']; P_.append(p); C_.append(g['col'])
        P_ = np.concatenate(P_); C_ = np.concatenate(C_)
        if yaw: P_ = P_ @ S.rot_y(yaw).astype(F32).T
        proj = V.make_proj(cam); u, v, dep = proj(P_); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    row1 = np.hstack([out[0], rgb[slice(*V.REGS['closed'][1::2]), slice(*V.REGS['closed'][0::2])], out[2]])
    row2 = np.hstack([out[1], rgb[slice(*V.REGS['open'][1::2]), slice(*V.REGS['open'][0::2])], out[3][:, :]])
    w = max(row1.shape[1], row2.shape[1]); pad = lambda r: np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)))
    im = np.vstack([pad(row1), pad(row2)]); cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(im, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
