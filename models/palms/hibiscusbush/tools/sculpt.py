# Hibiscus bush sculpt (K1 tropical plant kit, middle row, third), built straight from the ONE three-quarter drawing.
#  Camera: orthographic, yaw 0, pitch 15 deg (as the palms of this sheet), u0 = the drawing's middle, v0 = the bush's foot on the ground.
#  Body (the leafy dome): a carved volume - every voxel (7 mm) above the ground whose picture point lies inside the drawn outline AND
#    that lies inside the smallest dome (an ellipsoid, round in plan) whose picture covers the drawn outline (so the bush is as deep as
#    it is wide and its top is a round crown). Its picture outline is therefore the drawn outline. Dense = marching cubes of the (lightly smoothed) volume; game body = the same surface
#    decimated (quadric) to the budget, with the hidden flat bottom removed.
#  Flowers placed ONCE in 3D where drawn: the three open hibiscus flowers (5 broad petals, 3 triangles each, cupped, + a stamen spike and
#    an anther tuft) sit on the game body under their drawn centres (a ray from the drawing's camera), facing mostly the viewer; the
#    pink bud is a small six-sided spindle along its drawn direction. The unseen back gets two turned copies (of the left and the right
#    flower) set on the body's back surface; they reuse the front flowers' texture islands.
# Output: out/low_exact.npz (game shapes per part + t = sway weight 0 ground .. 1 top), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import fast_simplification as FS
sys.path.insert(0, os.path.dirname(__file__))
import views as V
F32 = np.float32; ME = V.ME; HEIGHT = 1.5; H_VOX = .007; BODY_TRIS = int(os.environ.get('BODY_TRIS', 170)); DENSE_EDGE = .0045
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=150.0, u0=962.5, v0=702.0)
# drawn flowers: petal-ring centre (pink centroid), radius px, stamen base -> anther tip (picture)
FLOWERS = {'1': dict(c=(989.2, 528.3), r=46, st=((993, 524), (998, 480))),       # top
           '2': dict(c=(902.8, 601.1), r=46, st=((902, 598), (884, 570))),       # left
           '3': dict(c=(1033.8, 631.8), r=45, st=((1033, 627), (1042, 592)))}    # right, low
BUD = dict(a=(1061, 574), b=(1087, 551), r=9)                                     # bud: base -> tip, half-thickness px
GAP = .03 + .008 * (np.arange(25) // 5)                                          # petal k lies (3 + 0.8 k) cm above the leaves
BACK = {'4': ('2', np.radians(195)), '5': ('3', np.radians(160))}                 # back copies: (front flower, turn about the axis)
def subdivide(v, f, n):
    ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]; idx = {p: k for k, p in enumerate(ij)}
    B = np.array([(1 - (i + j) / n, i / n, j / n) for i, j in ij], F32); sub = []
    for i in range(n):
        for j in range(n - i):
            sub.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
            if i + j < n - 1: sub.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
    sub = np.array(sub, np.int64); nb = len(B)
    P = np.einsum('kb,tbd->tkd', B, v[f]).reshape(-1, 3).astype(F32); Fo = (sub[None] + (np.arange(len(f)) * nb)[:, None, None]).reshape(-1, 3)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    return P, Fo.astype(np.int32), np.repeat(fn, nb, 0).astype(F32)
def dense_of(v, f):
    v = v.astype(F32); e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 400).astype(int)
    Vs, Fs, Ns = [], [], []; off = 0
    for m in np.unique(m_):
        P_, F_, N_ = subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3): np.add.at(n, f[:, k], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
def ellipsoid_fit(cam, fg):
    """the smallest dome (ellipsoid, round in plan, centre on the axis) whose picture covers the drawn outline (99.7% of its pixels)"""
    ys, xs = np.nonzero(fg); sel = np.arange(0, len(xs), 7); u, v = xs[sel].astype(float), ys[sel].astype(float)
    o = np.stack([V.pic_point(cam, uu, vv, 0.) for uu, vv in zip(u, v)]); D = V.make_proj(cam).D.astype(np.float64); best = None
    for a in np.arange(.9, 1.5, .02):
        for ay in np.arange(.8, 2.0, .04):
            for yc in np.arange(0., .9, .05):
                A = np.array([a, ay, a]); qo = (o - [0, yc, 0]) / A; qd = D / A
                B = qo @ qd; Cq = (qo * qo).sum(1) - 1; Aq = qd @ qd; disc = B * B - Aq * Cq
                tf = (-B + np.sqrt(np.maximum(disc, 0))) / Aq; ok = (disc >= 0) & ((o + np.outer(tf, D))[:, 1] >= 0)
                if ok.mean() >= .997:
                    vol = a * a * ay
                    if best is None or vol < best[0]: best = (vol, a, ay, yc)
                    break
    print('dome a %.2f  ay %.2f  yc %.2f' % best[1:]); return best[1:]
def body(cam, fg):
    """carved volume (inside the drawn outline AND inside the dome) -> dense (marching cubes) and game body (decimated)"""
    import trimesh
    proj = V.make_proj(cam); a, ay, yc = ellipsoid_fit(cam, fg)
    lo = np.array([-a - .02, 0., -a - .02]); hi = np.array([a + .02, yc + ay + .02, a + .02])
    X = np.arange(lo[0], hi[0], H_VOX); Y = np.arange(-2 * H_VOX, hi[1], H_VOX); Z = np.arange(lo[2], hi[2], H_VOX)
    occ = np.zeros((len(X), len(Y), len(Z)), F32)
    gx, gy = np.meshgrid(X, Y, indexing='ij')
    for k, z in enumerate(Z):
        P = np.stack([gx, gy, np.full_like(gx, z)], -1).reshape(-1, 3); u, v, _ = proj(P)
        ui = np.round(u).astype(int); vi = np.round(v).astype(int); ok = (ui >= 0) & (ui < fg.shape[1]) & (vi >= 0) & (vi < fg.shape[0])
        ins = np.zeros(len(P), bool); ins[ok] = fg[vi[ok], ui[ok]]
        ins &= ((P[:, 0] / a) ** 2 + ((P[:, 1] - yc) / ay) ** 2 + (z / a) ** 2 <= 1) & (P[:, 1] >= 0)
        occ[:, :, k] = ins.reshape(gx.shape)
    occ = ndi.gaussian_filter(occ, .7); occ[:, :2, :] = 0                           # light smoothing; empty below the ground
    vv, ff, nn, _ = marching_cubes(np.pad(occ, 1), .5, spacing=(H_VOX,) * 3); del occ
    vv = (vv - H_VOX + np.array([lo[0], Y[0], lo[2]])).astype(F32); ff = ff[:, ::-1].astype(np.int64)      # outward normals
    tm = trimesh.Trimesh(vv, ff, process=True); parts = tm.split(only_watertight=False); tm = max(parts, key=lambda m: len(m.faces))
    vv = np.asarray(tm.vertices, F32); ff = np.asarray(tm.faces, np.int64)
    if np.einsum('ij,ij->i', vv[ff[:, 0]].astype(np.float64), np.cross(vv[ff[:, 1]], vv[ff[:, 2]]).astype(np.float64)).sum() < 0: ff = ff[:, ::-1]   # outward
    dn = vnormals(vv, ff); print('dense body', len(ff), 'pieces dropped', len(parts) - 1, flush=True)
    lv, lf = FS.simplify(vv.astype(np.float64), ff.astype(np.int32), target_count=20000, agg=7)          # in two steps (one big step breaks)
    lv, lf = FS.simplify(lv, lf.astype(np.int32), target_count=BODY_TRIS + 12, agg=7); lv = lv.astype(F32); lf = lf.astype(np.int64)
    lv[:, 1] = np.maximum(lv[:, 1], 0); lf = lf[lv[lf][:, :, 1].max(1) > .02]             # drop the hidden flat bottom
    ar = np.linalg.norm(np.cross(lv[lf[:, 1]] - lv[lf[:, 0]], lv[lf[:, 2]] - lv[lf[:, 0]]), axis=1); lf = lf[ar > 1e-7]
    used = np.unique(lf); rm = -np.ones(len(lv), int); rm[used] = np.arange(len(used)); lv = lv[used]; lf = rm[lf]
    vv[:, 1] = np.maximum(vv[:, 1], 0); df = ff[vv[ff][:, :, 1].max(1) > .01]
    print('game body', len(lf), flush=True)
    return (vv, df, dn), (lv, lf), (a, ay, yc)
def ray_hit(T0, T1, T2, o, d):
    e1, e2 = T1 - T0, T2 - T0; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    tv = o - T0; uu = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); vv_ = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
    good = ok & (uu >= 0) & (vv_ >= 0) & (uu + vv_ <= 1) & (t > 0); k = np.argmin(np.where(good, t, np.inf))
    fn = np.cross(e1[k], e2[k]); fn /= np.linalg.norm(fn); return o + d * t[k], fn
def hug(T0, T1, T2, v, d, gap=.04, skip=()):
    """pull each vertex along -d until it is at most gap above the body (so the flowers lie on the curved bush, not stand off it)"""
    v = np.asarray(v, np.float64).copy(); e1, e2 = T1 - T0, T2 - T0; pv = np.cross(-d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    for i in range(len(v)):
        if i in skip: continue
        tv = v[i] - T0; uu = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); vv_ = (qv @ -d) * inv; t = (e2 * qv).sum(1) * inv
        good = ok & (uu >= 0) & (vv_ >= 0) & (uu + vv_ <= 1) & (t > 0)
        if good.any():
            tm = t[good].min()
            g = gap[i] if np.ndim(gap) else gap
            if tm > g: v[i] -= d * (tm - g)
    return v.astype(F32)
def frame(nf):
    t = np.cross([0, 1, 0], nf); t /= np.linalg.norm(t); b = np.cross(nf, t); return t, b      # t = picture right, b = picture up (roughly)
def hibiscus(c, nf, R, twist):
    """5 broad cupped petals (3 triangles each) -> v, f"""
    t, b = frame(nf); Vf, Ff = [], []
    for k in range(5):
        a = twist + 2 * np.pi * k / 5; e = np.cos(a) * t + np.sin(a) * b; w = -np.sin(a) * t + np.cos(a) * b; lift = .012 * R * k
        P = [c + nf * (.02 * R + lift),
             c + e * R * .55 - w * R * .47 + nf * (R * .13 + lift), c + e * R * .98 - w * R * .27 + nf * (R * .2 + lift),
             c + e * R * .98 + w * R * .27 + nf * (R * .2 + lift), c + e * R * .55 + w * R * .47 + nf * (R * .13 + lift)]
        i = len(Vf); Vf += P; Ff += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i, i + 3, i + 4)]
    Vf = np.array(Vf, F32); Ff = np.array(Ff, np.int64); fn = np.cross(Vf[Ff[:, 1]] - Vf[Ff[:, 0]], Vf[Ff[:, 2]] - Vf[Ff[:, 0]])
    bad = fn @ nf < 0; Ff[bad] = Ff[bad][:, ::-1]; return Vf, Ff
def stamen(c, tip, nf, r0, ra):
    """a thin 3-sided spike from the flower's throat to the tip (3 triangles) + a tetrahedral anther tuft (4 triangles)"""
    ax = tip - c; ax /= np.linalg.norm(ax); t = np.cross(ax, nf); t /= max(np.linalg.norm(t), 1e-9); b = np.cross(ax, t)
    ring = [c + (np.cos(a) * t + np.sin(a) * b) * r0 for a in 2 * np.pi * np.arange(3) / 3 + .3]
    Vs = ring + [tip]; Fs = [(0, 1, 3), (1, 2, 3), (2, 0, 3)]
    tt = [tip + ax * ra * .9, tip + (-ax * .35 + t * .9) * ra, tip + (-ax * .35 - t * .45 + b * .8) * ra, tip + (-ax * .35 - t * .45 - b * .8) * ra]
    Vs += tt; Fs += [(4, 5, 6), (4, 6, 7), (4, 7, 5), (5, 7, 6)]
    Vs = np.array(Vs, F32); Fs = np.array(Fs, np.int64); fn = np.cross(Vs[Fs[:, 1]] - Vs[Fs[:, 0]], Vs[Fs[:, 2]] - Vs[Fs[:, 0]])
    mid = Vs[Fs].mean(1); rel = mid - c; ref = rel - np.outer(rel @ ax, ax); ref[3:] = mid[3:] - tip
    bad = (fn * ref).sum(1) < 0; Fs[bad] = Fs[bad][:, ::-1]; return Vs, Fs
def bud(a, b, r, nf):
    """six-sided spindle (triangular bipyramid) from base a to tip b"""
    ax = b - a; L = np.linalg.norm(ax); ax /= L; t = np.cross(ax, nf); t /= np.linalg.norm(t); q = np.cross(ax, t)
    m = a + ax * L * .45; ring = [m + (np.cos(x) * t + np.sin(x) * q) * r for x in 2 * np.pi * np.arange(3) / 3 + .4]
    Vb = np.array([a, b] + ring, F32); Fb = []
    for k in range(3): Fb += [(0, 2 + (k + 1) % 3, 2 + k), (1, 2 + k, 2 + (k + 1) % 3)]
    Fb = np.array(Fb, np.int64); fn = np.cross(Vb[Fb[:, 1]] - Vb[Fb[:, 0]], Vb[Fb[:, 2]] - Vb[Fb[:, 0]]); bad = (fn * (Vb[Fb].mean(1) - m)).sum(1) < 0
    Fb[bad] = Fb[bad][:, ::-1]; return Vb, Fb
def turn_y(p, a):
    c, s_ = np.cos(a), np.sin(a); return (np.asarray(p) @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]).T).astype(F32)
def main():
    t0 = time.time(); rgb, fg, mag = V.sheet(); cam = dict(CAM0); s = cam['s']; proj = V.make_proj(cam); D = proj.D.astype(np.float64)
    dense_body, (lv, lf), dome = body(cam, fg)
    k = HEIGHT / float(lv[:, 1].max())                                   # rescale to 1.5 m (the camera's px per metre follows)
    lv = lv * k; dv = dense_body[0] * k; cam['s'] = s / k; s = cam['s']; proj = V.make_proj(cam)
    T0, T1, T2 = (lv[lf[:, i]].astype(np.float64) for i in range(3))
    seen = lambda u, v, dep: V.pic_point(cam, u, v, dep)
    low = {'body': (lv, lf)}; dense = {'body': (dv, dense_body[1], dense_body[2])}; fmeta = {}
    for n, F in FLOWERS.items():
        p, nr = ray_hit(T0, T1, T2, seen(*F['c'], 5.), -D)
        nf = .6 * nr + D; nf /= np.linalg.norm(nf); R = F['r'] / s; c = p + nf * .06
        pv, pf = hibiscus(c, nf, R, .35 + .5 * int(n)); pv = hug(T0, T1, T2, pv, nf, GAP); low['p' + n] = (pv, pf)
        dc = float(c @ D); a3 = seen(*F['st'][0], dc + .01); tip = seen(*F['st'][1], dc + .4 * np.hypot(*np.subtract(F['st'][1], F['st'][0])) / s)
        av, af = stamen(a3, tip, nf, 3. / s, 11. / s); low['a' + n] = (av, af); fmeta[n] = dict(c=c.tolist(), n=nf.tolist(), r=R)
    pa, na = ray_hit(T0, T1, T2, seen(*BUD['a'], 5.), -D); dc = float(pa @ D)
    bv, bf = bud(pa + D * .01, seen(*BUD['b'], dc + .05), BUD['r'] / s, D); low['bud'] = (bv, bf)
    for n, (src, ang) in BACK.items():                                   # turned copies on the back surface (same vertex order)
        c = np.array(fmeta[src]['c']); cr = turn_y(c, ang); h = np.array([cr[0], 0, cr[2]]); h /= np.linalg.norm(h)
        o = np.array([0, cr[1], 0]) + h * 4; p, _ = ray_hit(T0, T1, T2, o, -h); sh = p + h * .06 - cr
        for pre in ('p', 'a'):
            v_, f_ = low[pre + src]; low[pre + n] = ((turn_y(v_, ang) + sh).astype(F32), f_.copy())
        pv = low['p' + n][0]; low['p' + n] = (hug(T0, T1, T2, pv, turn_y(np.array(fmeta[src]['n']), ang).astype(np.float64), GAP), low['p' + n][1])
    ymax = max(float(v[:, 1].max()) for v, _ in low.values())
    sv = {}
    for n, (v, f) in low.items(): sv[n + '_v'] = v.astype(F32); sv[n + '_f'] = f; sv[n + '_t'] = np.clip(v[:, 1] / ymax, 0, 1).astype(F32)
    np.savez(ME + 'out/low_exact.npz', **sv)
    tot = len(dense['body'][1])
    for n, (v, f) in low.items():
        if n == 'body' or n[1:] in BACK: continue
        dense[n] = dense_of(v, f); tot += len(dense[n][1])
    for n in low: print('%-5s low %4d  dense %8d' % (n, len(low[n][1]), len(dense[n][1]) if n in dense else 0))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = {kk: float(vv) for kk, vv in cam.items()}
    rig = {'scale': k, 'cam': cam, 'root': [0.0, 0.0, 0.0], 'low_tris': int(sum(len(f) for _, f in low.values())), 'dense_tris': int(tot), 'flowers': fmeta,
           'h': round(ymax, 3), 'dome': [round(float(x) * k, 3) for x in dome]}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m tall; game triangles %d, dense %d, %.0f s' % (k, ymax, rig['low_tris'], tot, time.time() - t0))
if __name__ == '__main__': main()
