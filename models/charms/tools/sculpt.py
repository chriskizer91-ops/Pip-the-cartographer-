# Charms sculpt: exact faceted game shapes fitted to the measured outlines, then densely subdivided (flat facets kept) so the art can be
# painted onto ~1 million triangles and baked back onto the game shapes.
#  Ember Acorn: shell (14-sided staggered rings, elliptical cross-section from the front + side outlines), cap (11-sided zigzag rings), stem (bent hex prism)
#  Gale Feather: vane (the front outline triangulated, cupped/twisted in depth to the edge-on side view) + quill (tapered diamond prism along the shaft)
#  Ribbons (3 wind bands) and shards (6 diamonds) for the feather, flame flecks for the acorn: built in charms.js / lowbake (colours from the art)
# Output: out/dense.npz (per part: v, f, n), out/low_exact.npz (per part: v, f), out/rig.json, out/sculpt_fit.png
import numpy as np, json, sys, os, cv2
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
sys.path.insert(0, os.path.dirname(__file__))
import views as V
F32 = np.float32; RNG = np.random.default_rng(7)
ND = {'acShell': 34, 'acCap': 34, 'acStem': 30, 'fVane': 40, 'fQuill': 30}     # dense subdivision per game triangle (n*n)
# ---------------- acorn outline measurements ----------------
def rows(m, c, v0, v1):
    out = {}
    for v in range(v0, v1 + 1):
        xs = np.nonzero(m[v])[0]
        if len(xs): out[v] = (c - xs.min(), xs.max() - c)
    return out
def ring_r(R, v, k=2):
    vals = [R[w] for w in range(v - k, v + k + 1) if w in R]; return np.median(np.array(vals), 0)
def ellipse_r(th, a_pos, a_neg, b_pos, b_neg):
    s, c = np.sin(th), np.cos(th); a = np.where(s >= 0, a_pos, a_neg); b = np.where(c >= 0, b_pos, b_neg)
    return 1 / np.sqrt((s / a) ** 2 + (c / b) ** 2)
def band(i0, i1, N, flip=False):
    """triangles between ring i0 (offset 0) and ring i1 (offset +half step), both N vertices, ring index bases i0, i1"""
    F = []
    for k in range(N):
        a0, a1, b0, bm = i0 + k, i0 + (k + 1) % N, i1 + k, i1 + (k - 1) % N
        F += [(a0, a1, b0), (a0, b0, bm)] if not flip else [(a0, b0, a1), (a0, bm, b0)]
    return F
def lathe(rings, N, tipb=None, tipt=None, stag=True, jit=(0.12, .022, .0025)):
    """rings: list of (y, a_pos, a_neg, b_pos, b_neg) top->bottom. tipt/tipb = (y) apex points. returns v, f (outward)"""
    V_, F = [], []
    base = []
    for i, (y, ap, an, bp, bn) in enumerate(rings):
        off = (i % 2) * .5 if stag else 0
        th = 2 * np.pi * (np.arange(N) + off + RNG.uniform(-jit[0], jit[0], N)) / N
        r = ellipse_r(th, ap, an, bp, bn) * (1 + RNG.uniform(-jit[1], jit[1], N))
        yy = y + RNG.uniform(-jit[2], jit[2], N)
        base.append(len(V_)); V_ += list(zip(r * np.sin(th), yy, r * np.cos(th)))
    for i in range(len(rings) - 1):
        # ring i+1 is offset +half from ring i when i even, -half when i odd: re-index so the formula holds
        if i % 2 == 0: F += band(base[i], base[i + 1], N)
        else:
            for k in range(N):
                a0, a1, b0, b1 = base[i] + k, base[i] + (k + 1) % N, base[i + 1] + k, base[i + 1] + (k + 1) % N
                F += [(a0, a1, b1), (a0, b1, b0)]
    if tipt is not None:
        t = len(V_); V_.append((0, tipt, 0)); F += [(t, base[0] + (k + 1) % N, base[0] + k) for k in range(N)]
    if tipb is not None:
        t = len(V_); V_.append(tipb); L = base[-1]; F += [(t, L + k, L + (k + 1) % N) for k in range(N)]
    v = np.array(V_, F32); f = np.array(F, np.int64)
    # make every triangle face away from the axis
    c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); out = c.copy(); out[:, 1] = 0
    yc = np.array([r[0] for r in rings]); bad = (n * out).sum(1) < 0
    # apex fans: compare with the vertical direction instead
    for i in range(len(f)):
        if np.hypot(c[i, 0], c[i, 2]) < 1e-9: continue
    f[bad] = f[bad][:, ::-1]
    return v, f
def acorn_low(scale=None):
    rgb, fg, body, crack, _ = V.acorn(); S = V.AS
    RF = rows(body['front'], V.A_CX, 80, 613); RS = rows(body['side'], V.A_SZ, 80, 613)
    def R4(v, k=2):
        fl, fr = ring_r(RF, v, k); sf, sb = ring_r(RS, v, k)     # front: left/right of the axis, side: +z (picture left) / -z
        return np.array([fr, fl, sf, sb], F32) / S
    y = lambda v: (V.A_V0 - v) / S
    sc = scale or {}
    # cap: outer rings top -> lip, then the underside ring tucked against the shell
    capv = [192, 214, 248, 306, 337]
    cap_rings = [(y(v), *(R4(v) * sc.get(('cap', v), 1.))) for v in capv]
    lip = R4(352) * .93
    cap_rings.append((y(345), *lip))
    cv_, cf = lathe(cap_rings, 11, tipt=y(185), tipb=(0, y(338), 0))
    # shell: hidden top ring inside the cap, then down to the tip
    shv = [352, 392, 432, 472, 512, 548, 578, 600]
    sh_rings = [(y(325), *(R4(352) * .9))] + [(y(v), *(R4(v) * sc.get(('sh', v), 1.))) for v in shv]
    tipx = (np.mean([np.mean(np.nonzero(body['front'][w])[0]) for w in range(606, 612)]) - V.A_CX) / S
    tipz = -(np.mean([np.mean(np.nonzero(body['side'][w])[0]) for w in range(606, 612)]) - V.A_SZ) / S
    sv, sf = lathe(sh_rings, 14, tipt=None, tipb=(tipx, y(613), tipz))     # open top: it sits inside the closed cap
    # stem: bent hex prism through the measured centre line
    pts = []
    for v in (178, 160, 136, 110, 92):
        fl, fr = ring_r(RF, v, 3); sF, sB = ring_r(RS, v, 3)
        cx = (fr - fl) / 2 / S; cz = (sF - sB) / 2 / S; pts.append([cx, y(v), cz, (fl + fr) / 2 / S, (sF + sB) / 2 / S])
    P = np.array(pts, F32); P = np.vstack([P[:1] + (P[:1] - P[1:2]) * np.array([[1.2, 1.2, 1.2, 0, 0]]) * np.array([[1, 1, 1, 0, 0]]) + P[:1] * np.array([[0, 0, 0, 1, 1]]), P]); C = P[:, :3]
    tang = np.gradient(C, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    V_, F = [], []
    for i in range(len(C)):
        t = tang[i]; e1 = np.cross(t, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(t, e1)
        cosx = np.sqrt(max(1e-3, 1 - t[0] ** 2)); cosz = np.sqrt(max(1e-3, 1 - t[2] ** 2))
        r = .5 * (P[i, 3] * cosx + P[i, 4] * cosz) * (1.04 if i < len(C) - 1 else .98)
        for k in range(6):
            a = 2 * np.pi * (k + .5 * (i % 2)) / 6; V_.append(C[i] + r * (np.cos(a) * e1 + np.sin(a) * e2))
    for i in range(len(C) - 1):
        b0, b1 = 6 * i, 6 * (i + 1)
        if i % 2 == 0: F += band(b0, b1, 6)
        else:
            for k in range(6): F += [(b0 + k, b0 + (k + 1) % 6, b1 + (k + 1) % 6), (b0 + k, b1 + (k + 1) % 6, b1 + k)]
    top = C[-1] + tang[-1] * .012; t_ = len(V_); V_.append(top); L = 6 * (len(C) - 1); F += [(t_, L + k, L + (k + 1) % 6) for k in range(6)]
    stv = np.array(V_, F32); stf = np.array(F, np.int64)
    # orient stem faces outward from its centre line
    c = stv[stf].mean(1); n = np.cross(stv[stf[:, 1]] - stv[stf[:, 0]], stv[stf[:, 2]] - stv[stf[:, 0]])
    near = C[np.argmin(((c[:, None] - C[None]) ** 2).sum(-1), 1)]; bad = (n * (c - near)).sum(1) < 0; stf[bad] = stf[bad][:, ::-1]
    return {'acShell': (sv, sf), 'acCap': (cv_, cf), 'acStem': (stv, stf)}
# ---------------- feather ----------------
def shaft_dense(n=400):
    P = V.F_SHAFT_PX; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1), s / d[-1]
def feather_low():
    rgb, fg, M, C, _ = V.feather(); m = M['front'].copy(); S = V.FS
    SH, sN = shaft_dense()
    # the bare quill below the lowest barbs belongs to the quill, not the vane
    H, Wd = m.shape; yy, xx = np.mgrid[0:H, 0:Wd]
    qm = np.zeros_like(m, np.uint8); cv2.polylines(qm, [SH.astype(np.int32)], False, 1, 26); qm = qm.astype(bool) & (yy > 566)
    vane = largest_open(m & ~qm)
    cs, _ = cv2.findContours(vane.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)
    poly = cv2.approxPolyDP(c, 1.6, True)[:, 0].astype(np.float64)
    # densify long straight runs so the unconstrained triangulation keeps to the outline
    dp = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; k = max(1, int(np.linalg.norm(b - a) // 16))
        dp += [a + (b - a) * j / k for j in range(k)]
    poly = np.array(dp)
    # interior points: along the shaft (a ridge) and a loose grid
    inner = ndi.binary_erosion(vane, iterations=9)
    sh_pts = SH[::14]; sh_pts = sh_pts[inner[sh_pts[:, 1].astype(int), sh_pts[:, 0].astype(int)]]
    g = []; st = 30
    for vv in range(40, 690, st):
        for uu in range(80, 700, st):
            u2 = uu + (st / 2 if (vv // st) % 2 else 0) + RNG.uniform(-5, 5); v2 = vv + RNG.uniform(-5, 5)
            if 0 <= int(v2) < H and 0 <= int(u2) < Wd and inner[int(v2), int(u2)] and np.min(np.hypot(*(sh_pts - (u2, v2)).T)) > 14: g.append((u2, v2))
    pts = np.vstack([poly, sh_pts, np.array(g)])
    tri = Delaunay(pts); T = tri.simplices
    vd = ndi.binary_dilation(vane, iterations=1)
    def inside(p): return vd[np.clip(p[:, 1].round().astype(int), 0, H - 1), np.clip(p[:, 0].round().astype(int), 0, Wd - 1)]
    cnt = np.zeros(len(T)); tot = 0
    for w in [(1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]:
        cnt += inside(np.einsum('k,tkd->td', np.array(w), pts[T])); tot += 1
    keep = (cnt / tot >= .7) & inside(pts[T].mean(1))
    T = T[keep]
    used = np.unique(T); rm = -np.ones(len(pts), int); rm[used] = np.arange(len(used)); pts = pts[used]; T = rm[T]
    # depth: side A (upper-left of the shaft) cups toward -z, side B toward +z, each scaled per height to the edge-on outline
    side = M['side']; RS = {}
    for v in range(55, 645):
        xs = np.nonzero(side[v])[0]
        if len(xs): RS[v] = (V.F_QSIDE_U - xs.min(), xs.max() - V.F_QSIDE_U)
    zF = np.array([RS.get(v, (0, 0))[0] for v in range(0, 700)], F32); zB = np.array([RS.get(v, (0, 0))[1] for v in range(0, 700)], F32)
    zF = ndi.uniform_filter1d(ndi.maximum_filter1d(zF, 9), 9); zB = ndi.uniform_filter1d(ndi.maximum_filter1d(zB, 9), 9)
    def signed(p):
        d2 = ((p[:, None] - SH[None]) ** 2).sum(-1); j = np.argmin(d2, 1); jj = np.clip(j, 1, len(SH) - 2)
        t = SH[jj + 1] - SH[jj - 1]; dv = p - SH[j]; cr = t[:, 0] * dv[:, 1] - t[:, 1] * dv[:, 0]
        return np.sqrt(d2[np.arange(len(p)), j]) * np.where(cr < 0, -1, 1), sN[j]
    sd, sp = signed(pts)
    # the extreme distance on each side, per height band (from a dense sample of the vane)
    ys, xs = np.nonzero(vane[::2, ::2]); smp = np.stack([xs * 2., ys * 2.], 1); sds, _ = signed(smp)
    dA = np.zeros(700, F32); dB = np.zeros(700, F32)
    for v in range(0, 700, 4):
        sel = np.abs(smp[:, 1] - v) < 8
        if sel.any():
            a = -sds[sel & (sds < 0)] if (sel & (sds < 0)).any() else np.array([1.]); b = sds[sel & (sds > 0)] if (sel & (sds > 0)).any() else np.array([1.])
            dA[v:v + 4] = a.max(); dB[v:v + 4] = b.max()
    dA = np.maximum(ndi.uniform_filter1d(dA, 13), 8); dB = np.maximum(ndi.uniform_filter1d(dB, 13), 8)
    vi = np.clip(pts[:, 1].round().astype(int), 0, 699)
    tA = np.clip(-sd / dA[vi] * 1.12, 0, 1); tB = np.clip(sd / dB[vi] * 1.12, 0, 1)
    z_px = np.where(sd < 0, -(zB[vi] - 2) * tA ** 1.35, (zF[vi] - 2) * tB ** 1.35) + 4 * (1 - np.clip(np.abs(sd) / 40, 0, 1))
    vv = np.c_[(pts[:, 0] - V.F_CX) / S, (V.F_V0 - pts[:, 1]) / S, z_px / S].astype(F32)
    # all triangles face +z (single sheet, drawn double-sided)
    n = np.cross(vv[T[:, 1]] - vv[T[:, 0]], vv[T[:, 2]] - vv[T[:, 0]]); T[n[:, 2] < 0] = T[n[:, 2] < 0][:, ::-1]
    # quill: tapered diamond prism along the shaft from the base to where the vane covers it
    rings = []; ss = np.linspace(0, .62, 11)
    for i, s in enumerate(ss):
        j = int(round(s * (len(SH) - 1))); j0 = max(j - 2, 0); j1 = min(j + 2, len(SH) - 1)
        p = SH[j]; t = SH[j1] - SH[j0]; t /= np.linalg.norm(t); nrm = np.array([-t[1], t[0]])          # in-picture normal
        w = np.interp(s, [0, .03, .12, .45, .62], [5, 11, 10.5, 6.5, 1.5])
        hz = np.interp(s, [0, .03, .45, .62], [3, 7.5, 6, 2])
        zc = np.interp(p[1], np.arange(700), np.zeros(700)) + 5.5
        if i == 0: p = p + t * 4
        ring = [(p + nrm * w, zc), (p, zc + hz), (p - nrm * w, zc), (p, zc - hz)]
        rings.append([((q[0] - V.F_CX) / S, (V.F_V0 - q[1]) / S, z / S) for q, z in ring])
    qv = np.array([x for r in rings for x in r], F32); QF = []
    for i in range(len(rings) - 1):
        for k in range(4):
            a0, a1, b0, b1 = 4 * i + k, 4 * i + (k + 1) % 4, 4 * (i + 1) + k, 4 * (i + 1) + (k + 1) % 4; QF += [(a0, a1, b1), (a0, b1, b0)]
    # base end: pointed cap; top end: closed fan
    tb = len(qv); base_tip = SH[0] - (SH[3] - SH[0]) / np.linalg.norm(SH[3] - SH[0]) * 6
    qv = np.vstack([qv, [((base_tip[0] - V.F_CX) / S, (V.F_V0 - base_tip[1]) / S, 5.5 / S)]]).astype(F32); QF += [(tb, (k + 1) % 4, k) for k in range(4)]
    L = 4 * (len(rings) - 1); tt = len(qv); qv = np.vstack([qv, qv[L:L + 4].mean(0)]).astype(F32); QF += [(tt, L + k, L + (k + 1) % 4) for k in range(4)]
    qf = np.array(QF, np.int64)
    c = qv[qf].mean(1); nq = np.cross(qv[qf[:, 1]] - qv[qf[:, 0]], qv[qf[:, 2]] - qv[qf[:, 0]])
    axis = np.array([x for r in rings for x in [np.mean(r, 0)] * 4] + [qv[tb], qv[tt]], F32)
    cen = np.array([np.mean(rings[min(i // 4, len(rings) - 1)], 0) for i in range(len(rings) * 4)] + [qv[tb], qv[tt]], F32)
    near = cen[qf].mean(1); bad = (nq * (c - near)).sum(1) < 0; qf[bad] = qf[bad][:, ::-1]
    return {'fVane': (vv, T.astype(np.int64)), 'fQuill': (qv, qf)}
def largest_open(m):
    return V.largest(m)
# ---------------- dense subdivision ----------------
def subdivide(v, f, n):
    """each triangle -> n*n flat sub-triangles (vertices not shared between parents). returns v, f, per-vertex face normal, parent id"""
    ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]; idx = {p: k for k, p in enumerate(ij)}
    B = np.array([(1 - (i + j) / n, i / n, j / n) for i, j in ij], F32)
    sub = []
    for i in range(n):
        for j in range(n - i):
            sub.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
            if i + j < n - 1: sub.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
    sub = np.array(sub, np.int64); nb = len(B)
    P = np.einsum('kb,tbd->tkd', B, v[f]).reshape(-1, 3).astype(F32)
    F = (sub[None] + (np.arange(len(f)) * nb)[:, None, None]).reshape(-1, 3)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    N = np.repeat(fn, nb, 0).astype(F32); par = np.repeat(np.arange(len(f)), nb)
    return P, F.astype(np.int32), N, par
def raster(v, f, proj, shape):
    u, vv, _ = proj(v); m = np.zeros(shape, np.uint8); P = np.stack([u, vv], 1)
    for t in f: cv2.fillPoly(m, [np.round(P[t] * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def main():
    ra = V.acorn(); rf = V.feather()
    # acorn: two passes of per-ring radius correction against the front outline width
    sc = {}
    for it in range(3):
        A = acorn_low(sc); globals()['RNG'] = np.random.default_rng(7)
        mF = np.zeros(ra[0].shape[:2], bool)
        for n, (v, f) in A.items(): mF |= raster(v, f, V.a_front, mF.shape)
        for key, v in [(('cap', w), w) for w in (214, 248, 306)] + [(('sh', w), w) for w in (392, 432, 472, 512, 548, 578)]:
            mw = mF[v - 2:v + 3].sum(1).mean(); rw = ra[2]['front'][v - 2:v + 3].sum(1).mean(); sc[key] = sc.get(key, 1.) * (rw / max(mw, 1)) ** .8
    A = acorn_low(sc); Fe = feather_low()
    low = {**A, **Fe}
    out = {}; lo = {}; tot = 0
    for n, (v, f) in low.items():
        P, F, N, par = subdivide(v, f, ND[n]); out[n + '_v'] = P; out[n + '_f'] = F; out[n + '_n'] = N; out[n + '_p'] = par
        lo[n + '_v'] = v.astype(F32); lo[n + '_f'] = f.astype(np.int32); tot += len(F)
        print('%-8s game %4d tris  dense %7d' % (n, len(f), len(F)))
    np.savez(V.ME + 'out/dense.npz', **out); np.savez(V.ME + 'out/low_exact.npz', **lo)
    rig = {'parts': {'acShell': 'acorn', 'acCap': 'acorn', 'acStem': 'acorn', 'fVane': 'feather', 'fQuill': 'feather'}, 'ring_scale': {str(k): round(float(s), 3) for k, s in sc.items()}}
    json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1)
    # outline overlap of the game shapes with the art
    res = {}; vis = (ra[0] * .5).astype(np.uint8)
    for nm, proj, key in (('front', V.a_front, 'front'), ('side', V.a_side, 'side')):
        m = np.zeros(ra[0].shape[:2], bool)
        for n in ('acShell', 'acCap', 'acStem'): m |= raster(*A[n], proj, m.shape)
        ref = ra[2][key]; res['acorn_' + nm] = round(iou(m, ref), 3)
        vis[ref & ~m] = (255, 0, 0); vis[m & ~ref] = (0, 120, 255); e = m & ~ndi.binary_erosion(m); vis[e] = (255, 255, 0)
    visf = (rf[0] * .5).astype(np.uint8)
    for nm, proj in (('front', V.f_front), ('side', V.f_side)):
        m = np.zeros(rf[0].shape[:2], bool)
        for n in ('fVane', 'fQuill'): m |= raster(*Fe[n], proj, m.shape)
        ref = rf[2][nm]; res['feather_' + nm] = round(iou(m, ref), 3)
        visf[ref & ~m] = (255, 0, 0); visf[m & ~ref] = (0, 120, 255); e = m & ~ndi.binary_erosion(m); visf[e] = (255, 255, 0)
    cv2.imwrite(V.ME + 'out/sculpt_fit.png', cv2.cvtColor(np.vstack([vis, visf]), cv2.COLOR_RGB2BGR))
    print('game-shape outline IoU', res, '| dense total', tot)
if __name__ == '__main__': main()
