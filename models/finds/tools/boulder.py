# Cracked boulder: faceted convex boulder fitted to the drawn outline (one three-quarter view; the depth of each horizontal slice is
# taken as 0.9 x its drawn width, as for a round stone), then cut into 5 convex chunks along the drawn crack. The crack's glowing window
# is a four-sided pocket: the chunks on either side of the crack are split at the window's left and right corners and each piece is
# bevelled from the window's edge down to one deep point behind it (where the hidden light sits).
# Camera: the sheet's three-quarter angle (yaw 22 deg, pitch 12 deg, between the chest's and the pedestal's fits).
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32
TH, PH = np.radians(22.0), np.radians(12.0); K_DEPTH = .9; HEIGHT = 1.2
# crack and window, picture px (measured on the 2.5x zoom of the drawing)
CRACK = [(1364, 684), (1156, 896)]
WIN = dict(T=(1279, 745), L=(1208, 778), B=(1232, 826), R=(1287, 792))
SPLIT2 = [(1395, 820), (1300, 940)]      # the second split through the big lower-right piece (a hairline in the drawing at the same place)
def build(npts=74, seed=3):
    rgb, M, C, bg = V.masks(); m = M['boulder']; R_, U_, D_ = V.cam_vectors(TH, PH)
    ys = np.nonzero(m.any(1))[0]; vt, vb = ys.min(), ys.max(); pts = []
    for v in range(vt + 2, vb + 1, 3):
        xs = np.nonzero(m[v])[0]; uL, uR = xs.min(), xs.max(); a = (uR - uL) / 2 + .5; xc = (uL + uR) / 2
        for ps in np.linspace(0, 2 * np.pi, 36, endpoint=False):
            X, Z = xc + a * np.cos(ps), K_DEPTH * a * np.sin(ps); pts.append(X * R_ + (-v) * U_ + Z * D_)
    pts = np.array(pts); yg = -vb * np.cos(PH) + 2
    low = pts[:, 1] < yg; pts[low, 1] = yg
    # well-spread sample (farthest point), a little radial jitter for the faceted look
    rng = np.random.default_rng(seed); c = pts.mean(0); sel = [int(np.argmax(pts[:, 1]))]; d = np.linalg.norm(pts - pts[sel[0]], axis=1)
    for _ in range(npts - 1): i = int(np.argmax(d)); sel.append(i); d = np.minimum(d, np.linalg.norm(pts - pts[i], axis=1))
    P = pts[sel].copy(); top = P[:, 1] > yg + 1
    P[top] = c + (P[top] - c) * (1.015 + rng.uniform(-.025, .025, (top.sum(), 1)))
    P[~top, 1] = yg
    # px -> game units: height 1.2, origin under the middle of the footprint
    s = (P[:, 1].max() - yg) / HEIGHT; foot = P[~top].mean(0)
    org = np.array([foot[0], yg, foot[2]]); W = (P - org) / s
    cam = dict(th=float(TH), ph=float(PH), s=float(s), u0=float(org @ R_), v0=float(-(org @ U_)))
    return W.astype(F32), cam
def surf_point(hv, hf, proj, u, v):
    """the point of the boulder's front surface seen at picture (u, v)"""
    c = proj.cam; R_, U_, D_ = V.cam_vectors(c['th'], c['ph'])
    base = R_ * (u - c['u0']) / c['s'] + U_ * (c['v0'] - v) / c['s']      # on the plane through the origin facing the camera
    n = np.cross(hv[hf[:, 1]] - hv[hf[:, 0]], hv[hf[:, 2]] - hv[hf[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True); off = -(n * hv[hf[:, 0]]).sum(1)
    # ray base + t D, find the largest t still inside all planes (entry from the camera side)
    nd = n @ D_; nb = n @ base + off; t_hi = np.min(np.where(nd > 1e-9, -nb / np.where(nd > 1e-9, nd, 1), np.inf))
    return base + D_ * t_hi
def chunks(W, cam):
    proj = V.make_proj(cam); hv, hf = S.hull_tris(W); R_, U_, D_ = V.cam_vectors(cam['th'], cam['ph'])
    H = []
    n = np.cross(hv[hf[:, 1]] - hv[hf[:, 0]], hv[hf[:, 2]] - hv[hf[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    for k in range(len(hf)): H.append(np.r_[n[k], -np.dot(n[k], hv[hf[k, 0]])])
    H.append(np.r_[0, -1, 0, 0])                                              # y >= 0
    sp = lambda q: surf_point(hv, hf, proj, *q)
    # main crack plane: through the drawn crack line, seen edge-on
    a, b = sp(CRACK[0]), sp(CRACK[1]); t = b - a; t /= np.linalg.norm(t); nc = np.cross(t, D_); nc /= np.linalg.norm(nc)
    pR = sp(WIN['R']); ctr = (a + b) / 2
    if np.dot(nc, pR - ctr) < 0: nc = -nc                                    # nc points to the right-hand pieces
    # the cuts are seen edge-on in the drawing, so the pieces touch (no gap to see through); the drawn dark crack line is painted on
    g = 0.0
    Lc = sp(WIN['L']); Rc = sp(WIN['R']); Tw = sp(WIN['T']); Bw = sp(WIN['B'])
    # project T and B onto the crack plane (they are drawn on the crack)
    on = lambda p: p - nc * np.dot(nc, p - ctr)
    Tw, Bw = on(Tw), on(Bw); wc = (Tw + Bw) / 2; Q = on(wc) - D_ * .2              # the deep point behind the window
    left = S.plane_eq(nc, ctr - nc * g, -nc); right = S.plane_eq(nc, ctr + nc * g, nc)
    # split planes through the window's side corners, across the crack
    Lup, Llo = S.plane_eq(t, Lc, -t), S.plane_eq(t, Lc, t)
    Rup, Rlo = S.plane_eq(t, Rc, -t), S.plane_eq(t, Rc, t)
    # pocket bevels: each piece loses the wedge between the window edge and the deep point
    def bevel(p1, p2):       # keep what lies behind the bevel (away from the camera)
        nn, p0 = S.plane3(p1, p2, Q); return S.plane_eq(nn, p0, -D_)
    bLu = bevel(Tw, Lc); bLl = bevel(Lc, Bw); bRu = bevel(Tw, Rc); bRl = bevel(Rc, Bw)
    # second split of the big lower-right piece
    s2a, s2b = sp(SPLIT2[0]), sp(SPLIT2[1]); t2 = s2b - s2a; n2 = np.cross(t2, D_); n2 /= np.linalg.norm(n2)
    c2 = (s2a + s2b) / 2
    cells = {'c0': H + [left, Lup, bLu], 'c1': H + [left, Llo, bLl], 'c2': H + [right, Rup, bRu],
             'c3': H + [right, Rlo, bRl, S.plane_eq(n2, c2, -n2)], 'c4': H + [right, Rlo, bRl, S.plane_eq(n2, c2, n2)]}
    out = {}
    for k, eq in cells.items():
        try: out[k] = S.cell(eq)
        except Exception as e: print('cell', k, 'failed', e)
    meta = dict(Q=Q.tolist(), win=dict(T=Tw.tolist(), L=Lc.tolist(), B=Bw.tolist(), R=Rc.tolist()), core=(Q + D_ * .06).tolist(),
                crack_n=nc.tolist(), crack_t=t.tolist(), centres={k: np.asarray(v[0]).mean(0).tolist() for k, v in out.items()})
    return out, (hv, hf), meta
