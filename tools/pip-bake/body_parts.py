# Dense body parts as implicit fields (positive inside), fitted to the body turnaround's measured silhouettes. World/bind coords.
import numpy as np, sys, os, time
from skimage.measure import marching_cubes
sys.path.insert(0, os.path.dirname(__file__))
F32 = np.float32
def length(q): return np.sqrt(np.einsum('...i,...i->...', q, q))
def rcone(p, a, b, r1, r2):
    """round cone from a (radius r1) to b (radius r2); returns inside-positive distance"""
    a = np.asarray(a, F32); b = np.asarray(b, F32); ba = b - a; L = np.linalg.norm(ba); u = ba / L
    pa = p - a; t = np.clip(pa @ u / L, 0, 1); r = r1 + (r2 - r1) * t
    return r - length(pa - t[..., None] * ba)
def rbox(p, c, h, r, yaw=0.):
    q = p - np.asarray(c, F32)
    if yaw:
        cs, sn = np.cos(yaw), np.sin(yaw); q = np.stack([cs * q[..., 0] - sn * q[..., 2], q[..., 1], sn * q[..., 0] + cs * q[..., 2]], -1)
    q = np.abs(q) - (np.asarray(h, F32) - r)
    return -(length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r)
def polyn(a, b, n, rot=0.):
    """polygon 'radius' of (a, b): 1 on a regular n-gon with circumradius 1 and a corner at angle rot"""
    out = None
    for k in range(n):
        th = rot + np.pi / n + 2 * np.pi * k / n; d = a * np.cos(th) + b * np.sin(th); out = d if out is None else np.maximum(out, d)
    return out / np.cos(np.pi / n)
def pcone(p, a, b, r1, r2, n=6, cap=.0, rot=0.):
    """faceted limb: n-sided prism from a (radius r1) to b (radius r2), flat ends"""
    a = np.asarray(a, F32); b = np.asarray(b, F32); ba = b - a; L = np.linalg.norm(ba); u = ba / L
    e1 = np.cross(u, (0, 0, 1.)); e1 = e1 / np.linalg.norm(e1); e2 = np.cross(u, e1)
    pa = p - a; t = pa @ u.astype(F32) / L; r = r1 + (r2 - r1) * np.clip(t, 0, 1)
    rad = polyn(pa @ e1.astype(F32), pa @ e2.astype(F32), n, rot)
    return np.minimum(r - rad, np.minimum(t * L + cap, (1 - t) * L + cap))
def interp(y, pts):
    pts = np.asarray(pts, F32); return np.interp(y, pts[:, 0], pts[:, 1])

# ---------------- measured numbers (model units; 223 px = 1 unit on the body sheet) ----------------
TORSO = [(.455, 0), (.47, .13), (.50, .235), (.55, .315), (.62, .365), (.72, .39), (.85, .385), (1.0, .345), (1.15, .295), (1.25, .25), (1.33, .19), (1.42, .12), (1.46, 0)]
TORSO_ZR = .625; TORSO_ZC = -.01
def torso(p):
    hx = interp(p[..., 1], TORSO); hx = np.maximum(hx, 1e-4); hz = hx * TORSO_ZR
    e = polyn(p[..., 0] / hx, (p[..., 2] - TORSO_ZC) / hz, 8)
    d = (1 - e) * hz
    return np.minimum(d, np.minimum(p[..., 1] - .455, 1.46 - p[..., 1]))
SCARF_C = (0, 1.345, .035); SCARF_R = (.25, .215); SCARF_r = (.125, .122)
def scarf(p):
    x = p[..., 0]; z = p[..., 2] - SCARF_C[2]; y = p[..., 1] - SCARF_C[1]
    rr = polyn(x / SCARF_R[0], z / SCARF_R[1], 10, np.pi / 2)            # 10-sided ring
    dpl = (rr - 1) * SCARF_R[1]
    return SCARF_r[0] * (1 - polyn(dpl / SCARF_r[0], y / SCARF_r[1], 6, 0.))   # six-sided tube
def scarf_tail(p): return rbox(p, (.225, 1.085, .25), (.135, .175, .04), .012, yaw=.7)
# strap: a band on the torso surface, in the plane through four points read off the front and back views
_pts = np.array([(-.08, 1.04, .2), (.12, .816, .22), (-.32, 1.265, -.15), (.04, .726, -.24)], F32)
_c = _pts.mean(0); _, _, _vt = np.linalg.svd(_pts - _c); STRAP_N = _vt[2] / np.linalg.norm(_vt[2]); STRAP_D = float(STRAP_N @ _c)
def strap(p):
    return np.minimum(np.minimum(.05 - np.abs(p @ STRAP_N.astype(F32) - STRAP_D), torso(p) + .028), 1.3 - p[..., 1])
def satchel(p): return rbox(p, (.255, .735, .265), (.165, .185, .075), .02, yaw=.7)
def arm_pts(sx): return (sx * .30, 1.225, -.04), (sx * .385, 1.075, -.04), (sx * .47, .925, -.04), (sx * .492, .79, -.03)
def upper_arm(p, sx): S, E, Wp, M = arm_pts(sx); return pcone(p, S, E, .105, .112, 6, cap=.06)
def mitt(p, sx):
    M = arm_pts(sx)[3]; q = np.abs(p - np.asarray(M, F32)); h = np.array((.128, .152, .136), F32)
    return np.minimum(rbox(p, M, h, .02), (2.1 - (q / h).sum(-1)) * .06)      # chamfered block
def fore_arm(p, sx):
    S, E, Wp, M = arm_pts(sx)
    return np.maximum(rcone(p, E, Wp, .115, .112), rbox(p, M, (.128, .162, .138), .07))
LEGX = .19
def thigh(p, sx): return pcone(p, (sx * LEGX, .66, 0), (sx * LEGX, .40, 0), .145, .14, 8)
def boot(p, sx):
    y = p[..., 1]
    shin = pcone(p, (sx * LEGX, .45, 0), (sx * LEGX, .3, 0), .13, .13, 8)
    # cuff: boxy ring
    e = polyn((p[..., 0] - sx * .205) / .178, (p[..., 2] + .005) / .203, 8, np.pi / 8)
    cuff = np.minimum((1 - e) * .172, np.minimum(y - .268, .412 - y))
    # lower boot: flares out and forward to the sole
    t = np.clip((.27 - y) / (.27 - .08), 0, 1)
    cx = sx * (.193 + .047 * t); hw = .135 + .058 * t; cz = .005 + .055 * t; hd = .16 + .10 * t
    e = polyn((p[..., 0] - cx) / (hw * 1.04), (p[..., 2] - cz) / (hd * 1.04), 8, np.pi / 8)
    low = np.minimum((1 - e) * hw, np.minimum(y - .0, .29 - y))
    return np.maximum(np.maximum(shin, cuff), low)
TAIL_B = np.array((.2, .65, -.25), F32); TAIL_T = np.array((.585, 1.42, -.61), F32)
TAIL_R = [(-.08, 0), (0, .10), (.12, .17), (.3, .25), (.5, .30), (.68, .295), (.82, .24), (.93, .15), (1.0, .05), (1.03, 0)]
def tail(p):
    ax = TAIL_T - TAIL_B; L = np.linalg.norm(ax); u = ax / L
    e1 = np.cross(u, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1)
    q = p - TAIL_B; t = (q @ u) / L; r = np.maximum(interp(t, TAIL_R), 1e-4)
    a = (q @ e1.astype(F32)) / 1.08; b = (q @ e2.astype(F32)) / .9
    return np.minimum(r * (1 - polyn(a / r, b / r, 8)), np.minimum(t + .08, 1.03 - t) * L)

# joint pivots (bind pose)
PIV = {'body': (0, .6, 0), 'head': (0, 1.444, 0), 'tail': (.18, .66, -.22)}
for S, sx in (('L', -1), ('R', 1)):
    s, e, w, m = arm_pts(sx)
    PIV['arm' + S] = s; PIV['elbow' + S] = e; PIV['hand' + S] = m
    PIV['leg' + S] = (sx * LEGX, .6, 0); PIV['knee' + S] = (sx * LEGX, .43, 0)
# groups: name -> (list of (sublabel, field), bbox lo, hi)
SUB = ['torso', 'strap', 'scarf', 'scarftail', 'satchel', 'arm', 'mitt', 'leg', 'boot', 'tail', 'head', 'earL', 'earR', 'forelock', 'fluff']
def groups():
    G = {'body': ([('torso', torso), ('strap', strap), ('scarf', scarf), ('scarftail', scarf_tail), ('satchel', satchel)], (-.46, .43, -.36), (.5, 1.5, .46)),
         'tail': ([('tail', tail)], (-.25, .45, -.95), (.95, 1.55, .05))}
    for S, sx in (('L', -1), ('R', 1)):
        lo = (-.72, .55, -.25) if sx < 0 else (.15, .55, -.25); hi = (-.15, 1.4, .2) if sx < 0 else (.72, 1.4, .2)
        G['arm' + S] = ([('arm', lambda p, sx=sx: upper_arm(p, sx))], lo, hi)
        G['elbow' + S] = ([('arm', lambda p, sx=sx: pcone(p, arm_pts(sx)[1], arm_pts(sx)[2], .112, .112, 6, cap=.05)), ('mitt', lambda p, sx=sx: mitt(p, sx))], lo, hi)
        lo = (-.5, -.02, -.3) if sx < 0 else (0, -.02, -.3); hi = (0, .82, .4) if sx < 0 else (.5, .82, .4)
        G['leg' + S] = ([('leg', lambda p, sx=sx: thigh(p, sx))], lo, hi)
        G['knee' + S] = ([('boot', lambda p, sx=sx: boot(p, sx))], lo, hi)
    return G
def mesh_group(parts, lo, hi, h=.004):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    fmax = None; lab = None
    for i, (nm, fn) in enumerate(parts):
        f = np.empty(n, F32)
        for k in range(n[0]):   # slab by slab to bound memory
            P = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1)
            f[k] = fn(P)[0]
        if fmax is None: fmax = f; lab = np.zeros(n, np.uint8)
        else: m = f > fmax; lab[m] = i; fmax = np.maximum(fmax, f)
    v, fc, _, _ = marching_cubes(fmax, 0, spacing=(h, h, h))
    vi = np.clip(np.round(v / h).astype(int), 0, n - 1); vl = lab[vi[:, 0], vi[:, 1], vi[:, 2]]
    v = (v + lo).astype(F32)
    # marching_cubes on an inside-positive field gives inward faces: flip
    fc = fc[:, ::-1].astype(np.int32)
    sub = np.array([SUB.index(parts[i][0]) for i in vl], np.uint8)
    return v, fc, sub
if __name__ == '__main__':
    t = time.time(); out = {}; tot = 0
    for name, (parts, lo, hi) in groups().items():
        v, f, sub = mesh_group(parts, lo, hi)
        vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
        if vol < 0: f = f[:, ::-1].copy()
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_s'] = sub; tot += len(f)
        print(name, 'tris', len(f), 'bbox', v.min(0).round(3), v.max(0).round(3), 'vol', round(float(abs(vol)), 4), round(time.time() - t, 1), flush=True)
    np.savez('/home/claude/work/out2/body_dense.npz', **out); print('body dense tris', tot)
