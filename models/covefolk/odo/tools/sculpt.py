# Dense Odo. Organic parts are implicit fields fitted to the turnaround's outlines (per-row visual hulls carved from two views, plus
# faceted limbs sized from the front and side views), meshed with marching cubes. The hat (a faceted straw hat, tilted back as drawn),
# the bow, the button, the rope and the little flag are exact faceted solids, split into small triangles so the art can be painted onto
# them; the game uses their exact low meshes.
# Output: out/dense.npz (per piece v, f, n, sub), out/low_exact.npz, out/rig.json (pieces -> group, kind; pivots)
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
F32 = np.float32
H = float(os.environ.get('OD_H', .0052))       # voxel size (m) of the organic parts (218 px = 1 m, so ~1.1 px)
fx, fy, sz, bx = V.fx, V.fy, V.sz, V.bx
M = V.masks()
def extents(mask, conv, smooth=2.0):
    rows = np.nonzero(mask.any(1))[0]; lo = []; hi = []
    for v in rows:
        xs = np.nonzero(mask[v])[0]; a, b = conv(xs.min() - .5), conv(xs.max() + .5); lo.append(min(a, b)); hi.append(max(a, b))
    lo = np.array(lo); hi = np.array(hi)
    if smooth:
        lo = ndi.gaussian_filter1d(ndi.median_filter(lo, 3, mode='nearest'), smooth, mode='nearest')
        hi = ndi.gaussian_filter1d(ndi.median_filter(hi, 3, mode='nearest'), smooth, mode='nearest')
    return rows, lo, hi
def rows2(mf, convf, ms, convs, smooth=2.0, zscale=1., zanchor=1.):
    r1, x0, x1 = extents(mf, convf, smooth); r2, z0, z1 = extents(ms, convs, smooth)
    common = np.intersect1d(r1, r2); i1 = np.searchsorted(r1, common); i2 = np.searchsorted(r2, common)
    X0, X1, Z0, Z1 = x0[i1], x1[i1], z0[i2], z1[i2]
    if zscale != 1:
        keep = Z0 + (Z1 - Z0) * zanchor; Z0 = keep - (keep - Z0) * zscale; Z1 = keep + (Z1 - keep) * zscale
    y = fy(common.astype(F32)); o = np.argsort(y)
    return dict(y=y[o], x0=X0[o], x1=X1[o], z0=Z0[o], z1=Z1[o])
R_HEAD = rows2(M['head_fu'], fx, M['head_su'], sz, 3.0)
R_EARR = rows2(M['ear_f'], fx, M['ear_s'], sz, 1.5, .55, .5)
R_EARL = dict(R_EARR, x0=-R_EARR['x1'], x1=-R_EARR['x0'])
R_TORSO = rows2(M['torso_f'], fx, M['torso_s'], sz, 2.5)
R_SACK = rows2(M['sack_b'], bx, M['sack_s'], sz, 2.0)
def head_core(p): return P.rowhull(p, R_HEAD, 'head', .92)
def ear(p, R): return np.minimum(P.rowhull(p, R, 'super', 2.0), 1.99 - p[..., 1])     # kept under the hat brim (the drawings hide the ear tops)
def torso(p): return P.rowhull(p, R_TORSO, 'super', 2.3)
def sack(p): return P.rowhull(p, R_SACK, 'super', 2.2)
def hips(p):      # the trousers' seat between the apron hem and the legs
    return P.eprism(p, (0, .62, -.02), (0, .40, -.02), (.40, .27), (.40, .27), 10, 0, np.pi / 10)
# ---------------- limbs ----------------
def armR(p):      # Odo's right arm (-x): hangs out a little, fist low (front view)
    up = P.eprism(p, (-.33, 1.42, -.04), (-.50, 1.17, -.04), (.13, .16), (.15, .18), 8)
    cuff = P.eprism(p, (-.47, 1.22, -.04), (-.545, 1.11, -.04), (.165, .195), (.165, .195), 8)
    fore = P.pcone(p, (-.53, 1.14, -.02), (-.60, .93, .0), .10, .11, 7)
    fist = P.chambox(p, (-.605, .89, .01), (.135, .14, .16), 2.1, .03)
    return np.maximum(up, cuff), np.maximum(fore, fist)
def armL(p):      # Odo's left arm (+x): sleeve down at the side, forearm up, fist on the rope at the shoulder front (front views)
    up = P.eprism(p, (.36, 1.42, -.02), (.53, 1.10, .02), (.135, .16), (.15, .175), 8)
    cuff = P.eprism(p, (.51, 1.15, .02), (.565, 1.03, .04), (.165, .19), (.165, .19), 8)
    fore = P.pcone(p, (.55, 1.06, .08), (.36, 1.24, .26), .12, .115, 8)
    fist = np.maximum(P.chambox(p, (.28, 1.29, .32), (.125, .15, .135), 1.75, .03), P.ellip(p, (.29, 1.28, .31), (.13, .155, .14)))
    return np.maximum(up, cuff), np.maximum(fore, fist)
def leg(p, sx):
    x0 = sx * .265; y = p[..., 1]
    thigh = P.eprism(p, (x0, .56, -.01), (x0, .35, -.01), (.205, .25), (.205, .25), 8)
    cuff = P.eprism(p, (x0, .375, -.02), (x0, .195, -.02), (.222, .272), (.222, .272), 8)
    t = np.clip((.2 - y) / .2, 0, 1)
    cx = sx * (.285 + .005 * t); hw = .215 + .025 * t; cz = .02 + .03 * t; hd = .255 + .045 * t
    e = P.polyn((p[..., 0] - cx) / hw, (p[..., 2] - cz) / hd, 8, np.pi / 8)
    boot = np.minimum((1 - e) * hw, np.minimum(y - .0, .205 - y))
    return np.maximum(np.maximum(thigh, cuff), boot)
TAIL = np.array([(.04, .48, -.20), (.17, .41, -.44), (.33, .41, -.64), (.48, .48, -.83), (.60, .57, -.965)], F32)
TAIL_R = [.20, .17, .13, .085, .03]
def tail(p):
    f = None
    for i in range(len(TAIL) - 1):
        g = P.pcone(p, TAIL[i], TAIL[i + 1], TAIL_R[i], TAIL_R[i + 1], 7, cap=TAIL_R[i] * .6)
        f = g if f is None else np.maximum(f, g)
    return f
# ---------------- meshing (as bramble) ----------------
def mesh_fields(parts, lo, hi, h=H, sigma=.8):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    fmax = np.full(n, -1., F32); lab = np.zeros(n, np.uint8); names = []
    for nm, fn in parts:
        if nm not in names: names.append(nm)
        li = names.index(nm)
        for k in range(n[0]):
            Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1)
            f = fn(Pp)[0].astype(F32); sub = fmax[k]; m = f > sub; sub[m] = f[m]; lab[k][m] = li
    if sigma: fmax = ndi.gaussian_filter(fmax, sigma)
    fmax[0] = fmax[-1] = fmax[:, 0] = fmax[:, -1] = fmax[:, :, 0] = fmax[:, :, -1] = -1
    v, fc, _, _ = marching_cubes(fmax, 0, spacing=(h, h, h)); del fmax
    vi = np.clip(np.round(v / h).astype(int), 0, n - 1); vl = lab[vi[:, 0], vi[:, 1], vi[:, 2]]
    v = (v + lo).astype(F32); fc = fc[:, ::-1].astype(np.int32)
    m = trimesh.Trimesh(v, fc, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fc))); big = [c for c in cc if len(c) > 2000]
    keep = np.concatenate(big) if big else max(cc, key=len); fc = fc[keep]
    used = np.unique(fc); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; vl = vl[used]; fc = rm[fc].astype(np.int32)
    vol = np.einsum('ij,ij->i', v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    return v, fc, np.array(names)[vl]
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
def surf_z(fn, x, y, front=True, z_from=1.4, z_to=-1.6):
    zs = np.linspace(z_from, z_to, 3001, dtype=F32) if front else np.linspace(z_to, z_from, 3001, dtype=F32)
    pts = np.stack([np.full_like(zs, x), np.full_like(zs, y), zs], -1); f = fn(pts); i = np.nonzero(f > 0)[0][0]; return float(zs[i])
# ---------------- hat: a faceted lathe in its own frame, tilted back (fitted by tools/hatfit.py -> out/hat.json) ----------------
HATP = json.load(open(V.D + 'out/hat.json'))['p'] if os.path.exists(V.D + 'out/hat.json') else None
HAT_N = 10
def hat_mesh(p=None, n=HAT_N):
    """returns (crown+brim mesh, band mesh) in model space. p = dict(cy, cz, tilt, rx, rz, droop, cr, ch)"""
    p = p or HATP
    rx, rz, dr, cr, ch = p['rx'], p['rz'], p['droop'], p['cr'], p['ch']; k = rz / rx
    th = .035      # brim thickness
    # brim (ring, top + bottom + rim) and crown (dome) as one lathe walked over the outside: underside rim -> top -> crown apex
    prof = [(-dr - th, rx), (-dr, rx), (-dr * .35, rx * .74), (0, cr * 1.04), (.012, cr), (ch * .62, cr * .985), (ch * .85, cr * .80), (ch * .97, cr * .42), (ch, 0)]
    cv, cf = P.lathe((0, 0, 0), (0, 1, 0), prof, n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    uv_, uf_ = P.lathe((0, 0, 0), (0, 1, 0), [(.0, cr * 1.0), (-dr * .35 - th, rx * .74), (-dr - th, rx)], n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    bv, bf = P.lathe((0, 0, 0), (0, 1, 0), [(ch * .12, cr * 1.03), (ch * .40, cr * 1.03)], n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    hv, hf = P.merge((cv, cf), (uv_, uf_))
    t = p['tilt']; c, s = np.cos(t), np.sin(t)
    Rx = np.array([[1, 0, 0], [0, c, s], [0, -s, c]], F32)       # tilt back: local +y leans towards -z, the front brim rises
    o = np.array((0, p['cy'], p['cz']), F32)
    return (hv @ Rx.T + o, hf), (bv @ Rx.T + o, bf)
# ---------------- flag (from the survey pin, K0 kit top-left): a stick with a knob and a swallow-tailed red pennant ----------------
FLAG_AT = np.array((-.605, .89, .07), F32)       # through the right fist (bind pose); it is only shown during the flag one-shot
FLAG_SL, FLAG_CL, FLAG_CH = 1.15, .55, .34      # stick length, pennant length and height (m): big enough to read over the hat brim
def flag_mesh():
    a = FLAG_AT + (0, -.12, 0); sl = FLAG_SL
    stick = P.lathe(a, (0, 1, 0), [(0, .022), (sl - .09, .022), (sl - .09, .038), (sl - .035, .048), (sl, 0)], 6)
    x0 = FLAG_AT[0]; y1 = a[1] + sl - .12; y0 = y1 - FLAG_CH; L = FLAG_CL
    v = np.array([(x0, y1, 0), (x0 - L, y1 - .02, 0), (x0 - L * .7, (y0 + y1) / 2, 0), (x0 - L, y0 + .02, 0), (x0, y0, 0)], F32) + (0, 0, FLAG_AT[2])
    f = np.array([(0, 4, 2), (0, 2, 1), (4, 3, 2)], np.int32)
    cloth = (v, np.concatenate([f, f[:, ::-1]]))
    return stick, cloth
# rig
PIV = {'body': (0, .52, 0), 'head': (0, 1.56, .02), 'hat': (0, HATP['cy'], HATP['cz']), 'armL': (.38, 1.42, -.02), 'armR': (-.36, 1.42, -.04),
       'legL': (.265, .52, -.01), 'legR': (-.265, .52, -.01), 'tail': (.03, .48, -.2), 'sack': (.36, 1.56, -.2), 'flag': tuple(FLAG_AT.tolist())}
if __name__ == '__main__':
    t0 = time.time(); out = {}; low = {}; pieces = {}; tot = 0
    def add(name, group, v, f, n, sub, kind):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.asarray(sub)
        pieces[name] = dict(group=group, kind=kind); tot += len(f)
        print('%-8s %-6s tris %7d' % (name, group, len(f)), np.round(v.min(0), 2), np.round(v.max(0), 2), round(time.time() - t0, 1), flush=True)
    def field(name, group, parts, lo, hi, h=H, sigma=.8):
        v, f, sub = mesh_fields(parts, lo, hi, h, sigma); add(name, group, v, f, vnormals(v, f), sub, 'field')
    def solid(name, group, lv, lf, sub, edge=.008):
        low[name] = (lv.astype(F32), lf.astype(np.int32)); v, f, n = P.densify(lv, lf, edge); add(name, group, v, f, n, np.full(len(v), sub), 'exact')
    field('head', 'head', [('head', head_core), ('ear', lambda p: ear(p, R_EARR)), ('ear', lambda p: ear(p, R_EARL))], (-.66, 1.45, -.55), (.66, 2.5, .62))
    field('torso', 'body', [('torso', torso), ('hips', hips)], (-.5, .36, -.40), (.55, 1.66, .48))
    field('armL', 'armL', [('sleeve', lambda p: armL(p)[0]), ('paw', lambda p: armL(p)[1])], (.12, .82, -.25), (.78, 1.62, .5))
    field('armR', 'armR', [('sleeve', lambda p: armR(p)[0]), ('paw', lambda p: armR(p)[1])], (-.80, .70, -.28), (-.15, 1.62, .25))
    field('legL', 'legL', [('leg', lambda p: leg(p, 1))], (.0, -.01, -.33), (.55, .6, .38))
    field('legR', 'legR', [('leg', lambda p: leg(p, -1))], (-.55, -.01, -.33), (.0, .6, .38))
    field('tail', 'tail', [('tail', tail)], (-.25, .2, -1.05), (.72, .72, -.0))
    field('sack', 'sack', [('sack', sack)], (.12, .85, -.9), (.8, 1.72, -.22))
    (hv, hf), (bv, bf) = hat_mesh(); solid('hat', 'hat', hv, hf, 'hat', .007); solid('band', 'hat', bv, bf, 'band', .006)
    # rope strap: from the sack's neck over the left shoulder, diagonally down the chest (side view: v 320 -> 385) into the fist and out below it;
    # each point is pushed out of the torso so the cord lies on the shirt
    pts = np.array([(.46, 1.56, -.36), (.42, 1.57, -.18), (.40, 1.53, -.02), (.37, 1.46, .12), (.33, 1.37, .24), (.29, 1.28, .33), (.26, 1.14, .36), (.25, 1.04, .36)], F32)
    for i in range(len(pts)):
        for _ in range(60):
            if torso(pts[i][None])[0] < -.035: break
            pts[i] += (0, .008, 0) if pts[i][2] < .0 else (0, .002, .008)
    RR = .042; ms = []
    for i in range(len(pts) - 1): ms.append(P.lathe(pts[i], pts[i + 1] - pts[i], [(0, RR), (float(np.linalg.norm(pts[i + 1] - pts[i])), RR)], 6, cap0=i == 0, cap1=i == len(pts) - 2))
    print('rope points', np.round(pts, 3).tolist())
    lv, lf = P.merge(*ms); solid('rope', 'sack', lv, lf, 'rope', .006)
    # apron bow at the back of the waist (back view: knot x -0.04, y 0.92; loops out to +-0.32; tails down to y 0.6)
    zb = surf_z(torso, -.04, .92, front=False); kc = np.array((-.04, .92, zb - .03), F32)
    ms = [P.box(kc - (.06, .06, .04), kc + (.06, .06, .04))]
    for sx in (1, -1):
        # a loop: a flattened, tapered box from the knot out and a little up, leaning back
        a = kc + (sx * .05, 0, 0); b = kc + (sx * .30, .07, -.07)
        vv = np.array([a + (0, .05, .0), a + (0, -.05, 0), b + (0, .10, 0), b + (0, -.08, 0)], F32)
        vb = vv + (0, 0, -.06); v8 = np.concatenate([vv, vb])
        f = np.array([(0, 2, 3), (0, 3, 1), (4, 7, 6), (4, 5, 7), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5), (2, 6, 7), (2, 7, 3)], np.int32)
        ms.append(P.orient(v8, f, v8.mean(0)))
        # a tail hanging down from the knot
        c0 = kc + (sx * .03, -.04, -.01); c1 = kc + (sx * .13, -.32, -.07)
        vv = np.array([c0 + (-.06, 0, 0), c0 + (.06, 0, 0), c1 + (-.085, 0, 0), c1 + (.085, 0, 0)], F32); vb = vv + (0, 0, -.035); v8 = np.concatenate([vv, vb])
        ms.append(P.orient(v8, f, v8.mean(0)))
    lv, lf = P.merge(*ms); solid('bow', 'body', lv, lf, 'bow', .006)
    zbt = surf_z(torso, fx(204), fy(392)) + .01
    lv, lf = P.lathe((fx(204), fy(392), zbt), (0, 0, 1), [(0, .05), (.025, .05), (.04, .03), (.045, 0)], 8); solid('button', 'body', lv, lf, 'gold', .004)
    (sv, sf), (cv, cf) = flag_mesh(); solid('stick', 'flag', sv, sf, 'stick', .015); solid('cloth', 'flag', cv, cf, 'cloth', .006)
    np.savez(V.D + 'out/dense.npz', **out)
    np.savez(V.D + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump({'pieces': pieces, 'pivots': {k: list(v) for k, v in PIV.items()}}, open(V.D + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t0, 1))
