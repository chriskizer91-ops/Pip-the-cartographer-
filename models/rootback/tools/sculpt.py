# Dense rootback: the shell, head and tree hulls (hull.py, tree.py) plus exact faceted solids for the rigid bits, each split into many
# small triangles so the art can be painted onto them: four bark pillar legs with cream toenails, the spiky tail, five boulders,
# two mushroom clusters, three leaf sprigs and four acorns. Shell items are placed ONCE in 3D: seen in both drawings -> triangulated
# (side column gives z, 3/4 column gives x); seen only in the side drawing -> lifted onto the shell surface.
# Output: out/dense.npz (per part v, f, n, sub), out/low_exact.npz (game meshes of the faceted parts), out/rig.json, out/parts.json
import numpy as np, json, sys, os, time
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
F32 = np.float32
SUB = ['coat', 'head', 'tree', 'leg', 'nail', 'tail', 'rock', 'shroom', 'sprig', 'acorn']
Hh = np.load(V.ME + 'out/hull.npz'); TR = np.load(V.ME + 'out/tree.npz'); TJ = json.load(open(V.ME + 'out/tree.json')); FITS = json.load(open(V.ME + 'out/fits.json'))
Q = V.CAM['q']; SC = V.CAM['side']; s_, c_ = np.sin(Q['yaw']), np.cos(Q['yaw']); CXB = FITS['cx_body']
BV = Hh['body_v']; BN = G.vnormals(BV, Hh['body_f']); BT = cKDTree(BV)
def tri(uq, us, vs):
    """a point seen in both drawings: side column -> z, 3/4 column -> x, side row -> y"""
    z = (SC['cx'] - us) / V.S; x = ((uq - CXB) / V.S + z * s_) / c_
    y = ((SC['cv'] - vs) / V.S + x * np.sin(SC['pitch'])) / np.cos(SC['pitch']); return np.array([x, y, z], F32)
def lift_side(us, vs):
    """a point seen only in the side drawing: the shell surface point nearest the camera under that pixel"""
    vw = G.mk('side', 'side'); u, v, d = G.project(BV, vw); sel = np.hypot(u - us, v - vs) < 2.5
    i = np.nonzero(sel)[0][np.argmax(d[sel])]; return BV[i].copy()
RAYS = {'up': np.array([0, 1, 0], F32), 'side': G.vdir(G.mk('side', 'side')), 'q': G.vdir(G.mk('q', 'q'))}
def settle(p, rad=.2, mode='up'):
    """the shell surface point over p: the outermost hull vertex near the line through p along 'up' (keeps both drawings' columns),
    or along one camera's ray (keeps that drawing's position exactly)"""
    r = RAYS[mode]; q = BV - p; t = q @ r; perp = np.linalg.norm(q - np.outer(t, r), axis=1); sel = perp < rad
    if not sel.any(): return BT.query(p)[1]
    return np.nonzero(sel)[0][np.argmax(t[sel])]
def onsurf(p, r, sink=.45, mode='up'):
    i = settle(p, .2, mode); return BV[i] + BN[i] * r * (1 - sink), BN[i]
def orient(v, f, inside):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1)
    bad = (n * (cen - inside)).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return v, f
def loft(rings, n, caps=(False, True), spin=0., jit=0., seed=0):
    """rings: list of (centre xyz, rx, rz); an n-sided faceted column through them"""
    rng = np.random.default_rng(seed); v = []
    for c, rx, rz in rings:
        for k in range(n):
            a = spin + 2 * np.pi * k / n; j = 1 + jit * (rng.random() - .5) * 2
            v.append(np.asarray(c, F32) + np.array([np.sin(a) * rx * j, 0, np.cos(a) * rz * j], F32))
    f = []
    for r in range(len(rings) - 1):
        for k in range(n):
            a, b = r * n + k, r * n + (k + 1) % n; f += [(a, b, b + n), (a, b + n, a + n)]
    v = np.array(v, F32); cen = v.mean(0)
    if caps[0]: v = np.vstack([v, np.asarray(rings[0][0], F32)[None]]); f += [(len(v) - 1, (k + 1) % n, k) for k in range(n)]
    if caps[1]: v = np.vstack([v, np.asarray(rings[-1][0], F32)[None]]); b0 = (len(rings) - 1) * n; f += [(len(v) - 1, b0 + k, b0 + (k + 1) % n) for k in range(n)]
    return orient(v, np.array(f, np.int32), cen)
def ico(c, r3, sub=1, jit=.0, seed=0, flat_bottom=None):
    t = (1 + 5 ** .5) / 2
    v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], np.float64)
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)], np.int64)
    for _ in range(sub):
        mid = {}; nv = list(v); nf = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: mid[k] = len(nv); nv.append((v[a] + v[b]) / 2)
            return mid[k]
        for a, b, c2 in f: ab, bc, ca = m(a, b), m(b, c2), m(c2, a); nf += [(a, ab, ca), (b, bc, ab), (c2, ca, bc), (ab, bc, ca)]
        v = np.array(nv); f = np.array(nf)
    v = v / np.linalg.norm(v, axis=1, keepdims=True); rng = np.random.default_rng(seed)
    v = v * (1 + jit * (rng.random((len(v), 1)) - .5) * 2)
    a = rng.random() * 6.28; R_ = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    v = (v @ R_.T) * np.asarray(r3) + np.asarray(c)
    return orient(v.astype(F32), f.astype(np.int32), np.asarray(c, F32))
def frame(n):
    n = np.asarray(n, F32); n = n / np.linalg.norm(n); e1 = np.cross(n, (0, 0, 1)) if abs(n[2]) < .9 else np.cross(n, (1, 0, 0)); e1 /= np.linalg.norm(e1); return n, e1, np.cross(n, e1)
def leaf(base, dirv, L, W, two=True):
    """creased diamond leaf from base along dirv"""
    d = np.asarray(dirv, F32); d /= np.linalg.norm(d); side = np.cross(d, (0, 1, 0)); side = side / max(np.linalg.norm(side), 1e-6) if np.linalg.norm(side) > 1e-3 else np.array([1, 0, 0], F32)
    up = np.cross(side, d); b = np.asarray(base, F32)
    v = np.array([b, b + d * L * .45 + side * W * .5, b + d * L, b + d * L * .45 - side * W * .5, b + d * L * .5 + up * W * .18], F32)
    f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], np.int32)
    if two: f = np.concatenate([f, f[:, ::-1]])
    return v, f
_GC = {}
def _grid(n):
    if n in _GC: return _GC[n]
    ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); m = ii + jj <= n; ii = ii[m]; jj = jj[m]
    idx = -np.ones((n + 1, n + 1), np.int64); idx[ii, jj] = np.arange(len(ii))
    I, J = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); a = I + J <= n - 1; b = I + J <= n - 2
    t1 = np.stack([idx[I[a], J[a]], idx[I[a] + 1, J[a]], idx[I[a], J[a] + 1]], 1); t2 = np.stack([idx[I[b] + 1, J[b]], idx[I[b] + 1, J[b] + 1], idx[I[b], J[b] + 1]], 1)
    _GC[n] = (ii, jj, np.concatenate([t1, t2])); return _GC[n]
def densify(v, f, edge=.012):
    V_, F_, N_ = [], [], []; base = 0
    for a, b, c in f:
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n); pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= max(np.linalg.norm(nn), 1e-12)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32)
# ---------------- measurements (sheet px, read off the gridded crops; see out/g_*.png)
LEG_X, LEG_ZF, LEG_ZB = 1.92, 2.18, -2.18          # foot centres fitted to the four feet in both drawings
LEG_RINGS = [(0., .84), (.2, .93), (.48, .9), (.62, .8), (1.2, .75), (2.0, .72), (2.9, .62)]
NAILS = dict(n=4, spread=np.radians(44), r=.95, hw=.32, d=.22, h=.5, front=np.radians(20), back=np.radians(55))
BOULDERS = [dict(q=(285, 367), s=(1170, 352), r=.9, ray='up'), dict(q=(425, 422), s=(1225, 440), r=.56, ray='up', sink=.6), dict(q=(585, 515), s=(1475, 528), r=.5, ray='side'),
            dict(q=(620, 453), s=(1515, 455), r=.3, ray='side'), dict(q=None, s=(1140, 500), r=.5, ray='side')]
# mushrooms: (u, v_cap_top, cap half-width px, cap height px, stem bottom v) in the drawing named by 'view'
SHROOMS = [dict(view='q', ray='up', c=((225, 415), (1075, 437)), items=[(196, 410, 19, 12, 440), (229, 395, 21, 13, 437), (257, 410, 18, 11, 440)]),
           dict(view='side', ray='side', c=((512, 528), (1345, 548)), items=[(1338, 507, 25, 14, 562), (1378, 523, 21, 11, 562), (1307, 530, 10, 7, 553)])]
SPRIGS = [dict(q=(153, 423), s=(1037, 421), h=.68, n=5, ray='up'), dict(tree=(1437, 362), h=.7, n=5), dict(q=(659, 509), s=(1566, 503), h=.55, n=4, ray='side')]
TAIL = dict(base=(1588, 682), tip=(1708, 672), r0=.38, tipx=1.0)
if __name__ == '__main__':
    t = time.time(); out = {}; low = {}; rig = {'parts': {}, 'pivots': {}}; tot = 0; info = {}
    def add(name, group, v, f, n, sub):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.full(len(v), SUB.index(sub), np.uint8)
        rig['parts'][name] = group; tot += len(f)
    def solid(name, group, lv, lf, sub, edge=.012):
        low[name] = (lv, lf); v, f, n = densify(lv, lf, edge); add(name, group, v, f, n, sub)
    add('coat', 'body', Hh['body_v'], Hh['body_f'], BN, 'coat')
    add('head', 'head', Hh['head_v'], Hh['head_f'], G.vnormals(Hh['head_v'], Hh['head_f']), 'head')
    add('tree', 'tree', TR['tree_v'], TR['tree_f'], G.vnormals(TR['tree_v'], TR['tree_f']), 'tree')
    # legs + toenails (L/R = the creature's own left (+x) / right)
    for nm, sx, z0, front in (('legFL', 1, LEG_ZF, True), ('legFR', -1, LEG_ZF, True), ('legBL', 1, LEG_ZB, False), ('legBR', -1, LEG_ZB, False)):
        zt = z0 - (.28 if front else 0)
        rings = [((sx * LEG_X * (1 - .1 * max(0, y - 2) ), y, z0 + (zt - z0) * min(1, y / 2.25)), r, r * .95) for y, r in LEG_RINGS]
        lv, lf = loft(rings, 9, (False, True), spin=.3 * sx, jit=.07, seed=3 + int(z0 > 0) + 2 * (sx > 0)); solid(nm, nm, lv, lf, 'leg', .03)
        rig['pivots'][nm] = [round(sx * LEG_X, 4), 2.0, round(zt, 4)]
        th0 = NAILS['front'] if front else NAILS['back']
        for k in range(NAILS['n']):
            th = th0 + (k - (NAILS['n'] - 1) / 2) * NAILS['spread']; dirv = np.array([sx * np.sin(th), 0, np.cos(th)], F32)
            c = np.array([sx * LEG_X, 0, z0], F32) + dirv * NAILS['r']; tg = np.array([dirv[2], 0, -dirv[0]], F32)
            ring0 = [c + tg * NAILS['hw'] * np.cos(a) + dirv * NAILS['d'] * np.sin(a) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
            ring1 = [c + np.array([0, NAILS['h'] * .5, 0], F32) + tg * NAILS['hw'] * .92 * np.cos(a) + dirv * (NAILS['d'] * .9 * np.sin(a) + .01) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
            ring2 = [c + np.array([0, NAILS['h'] * .85, 0], F32) + tg * NAILS['hw'] * .58 * np.cos(a) + dirv * (NAILS['d'] * .55 * np.sin(a) - .03) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
            apex = c + np.array([0, NAILS['h'], 0], F32) - dirv * .05
            v = np.array(ring0 + ring1 + ring2 + [apex], F32); f = []
            for i in range(6): j = (i + 1) % 6; f += [(i, j, 6 + j), (i, 6 + j, 6 + i), (6 + i, 6 + j, 12 + j), (6 + i, 12 + j, 12 + i), (12 + i, 12 + j, 18)]
            lv, lf = orient(v, np.array(f, np.int32), c + np.array([0, .12, 0], F32)); solid('%sn%d' % (nm, k), nm, lv, lf, 'nail', .02)
    # tail: a seven-sided cone curling to the creature's left (the 3/4 drawing shows its tip beside the shell), two spikes on top
    b = tri(0, *TAIL['base']); b[0] = 0; tp = tri(0, *TAIL['tip']); tp[0] = TAIL['tipx']; mid = (b + tp) / 2 + np.array([-.15 * TAIL['tipx'], .08, 0], F32)
    rings = [(b + (b - mid) * .35, TAIL['r0'] * 1.05, TAIL['r0']), (b, TAIL['r0'], TAIL['r0'] * .9), (mid, TAIL['r0'] * .62, TAIL['r0'] * .55), (tp, .05, .05)]
    def loft_path(rings, n, seed):
        v = []; f = []
        for i, (c, rx, ry) in enumerate(rings):
            nxt = rings[min(i + 1, len(rings) - 1)][0]; prv = rings[max(i - 1, 0)][0]; ax = np.asarray(nxt, F32) - np.asarray(prv, F32); ax /= np.linalg.norm(ax)
            e1 = np.cross(ax, (0, 1, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, ax)
            for k in range(n): a = 2 * np.pi * k / n; v.append(np.asarray(c, F32) + e1 * np.cos(a) * rx + e2 * np.sin(a) * ry)
        for r in range(len(rings) - 1):
            for k in range(n): a, b2 = r * n + k, r * n + (k + 1) % n; f += [(a, b2, b2 + n), (a, b2 + n, a + n)]
        v = np.array(v, F32); return orient(v, np.array(f, np.int32), np.mean([r[0] for r in rings], 0).astype(F32))
    lv, lf = loft_path(rings, 7, 1); parts_v = [lv]; parts_f = [lf]; off = len(lv)
    for fr in (.3, .58):
        c = b + (tp - b) * fr + np.array([0, TAIL['r0'] * (1 - fr) * .85, 0], F32)
        pv = np.array([c + np.array([.09, -.05, .1]), c + np.array([-.09, -.05, .1]), c + np.array([0, -.05, -.14]), c + np.array([0, .3 * (1 - fr) + .1, -.08])], F32)
        pf = np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)], np.int32); pv, pf = orient(pv, pf, c); parts_v.append(pv); parts_f.append(pf + off); off += len(pv)
    solid('tail', 'body', np.concatenate(parts_v), np.concatenate(parts_f), 'tail', .025)
    info['tail'] = dict(base=b.tolist(), tip=tp.tolist())
    # boulders (faceted, sunk 40% into the shell)
    info['rocks'] = []
    for i, bd in enumerate(BOULDERS):
        p = tri(bd['q'][0], *bd['s']) if bd['q'] else lift_side(*bd['s'])
        c, n = onsurf(p, bd['r'], bd.get('sink', .42), bd['ray']); lv, lf = ico(c, (bd['r'], bd['r'] * .86, bd['r'] * .95), 1, .1, seed=10 + i)
        solid('rock%d' % i, 'body', lv, lf, 'rock', .022); info['rocks'].append(dict(seen=p.tolist(), c=c.tolist(), r=bd['r']))
    # mushroom clusters: cluster centre triangulated; the individual caps spread as the named drawing shows them
    info['shrooms'] = []; k = 0
    for cl in SHROOMS:
        (uq, vq), (us, vs) = cl['c']; cc = tri(uq, us, vs)
        for (u, vt, hw, hh, vb) in cl['items']:
            if cl['view'] == 'q': off = np.array([(u - uq) / V.S / c_, 0, 0], F32)
            else: off = np.array([0, 0, -(u - us) / V.S], F32)
            p = cc + off; ib = settle(p, .12, cl['ray']); base = BV[ib] - BN[ib] * .06; up = BN[ib] * .35 + np.array([0, .65, 0], F32); up /= np.linalg.norm(up)
            r = hw / V.S; capH = hh / V.S; stemL = max((vb - vt) / V.S - capH * .6, .12)
            top = base + up * (stemL + .06)
            sv, sf = loft([(base, r * .32, r * .32), (top, r * .27, r * .27)], 6, (False, False))
            cv_, cf = loft([(top - up * .02, r, r), (top + up * capH * .55, r * .72, r * .72), (top + up * capH, r * .18, r * .18)], 8, (True, True), spin=.2 * k)
            solid('shroom%d' % k, 'body', np.concatenate([sv, cv_]), np.concatenate([sf, cf + len(sv)]), 'shroom', .014); k += 1
            info['shrooms'].append(dict(base=base.tolist(), r=r))
    # leaf sprigs: a fan of creased leaves, base on the shell
    info['sprigs'] = []
    for i, sp in enumerate(SPRIGS):
        if 'tree' in sp:
            import tree as TRm
            scp, yp = TRm.world_of(*sp['tree']); p = TRm.plane_to_world(scp, yp, 0.)
        else: p = tri(sp['q'][0], *sp['s'])
        ib = settle(p, .2, sp['ray']) if 'q' in sp else BT.query(p)[1]; base = BV[ib] - BN[ib] * .05; n = BN[ib]; vs_, fs_ = [], []; off = 0
        for j in range(sp['n']):
            a = 2 * np.pi * j / sp['n'] + i; tilt = .55 + .25 * (j % 2)
            d = n * np.cos(tilt) + np.array([np.cos(a), 0, np.sin(a)], F32) * np.sin(tilt) + np.array([0, .3, 0], F32)
            lv, lf = leaf(base, d, sp['h'] * (.85 + .15 * (j % 2)), sp['h'] * .42); vs_.append(lv); fs_.append(lf + off); off += len(lv)
        solid('sprig%d' % i, 'body', np.concatenate(vs_), np.concatenate(fs_), 'sprig', .018); info['sprigs'].append(base.tolist())
    # acorns: on the tree's plane where the drawing hangs them (tree.py cut them out of the tree solid)
    import tree as TRm
    for i, (u, v, hw, hh) in enumerate(TRm.ACORNS):
        scp, yp = TRm.world_of(u, v); c = TRm.plane_to_world(scp, yp, 0.); r = hw / V.S * 1.05; hgt = hh / V.S * 1.1
        nv, nf = loft([(c + np.array([0, -hgt, 0], F32), .02, .02), (c + np.array([0, -hgt * .55, 0], F32), r * .8, r * .8), (c, r, r), (c + np.array([0, hgt * .55, 0], F32), r * .95, r * .95)], 8, (False, False), spin=.3)
        cv2_, cf2 = loft([(c + np.array([0, hgt * .45, 0], F32), r * 1.12, r * 1.12), (c + np.array([0, hgt * .95, 0], F32), r * .85, r * .85), (c + np.array([0, hgt * 1.15, 0], F32), r * .25, r * .25)], 8, (True, True), spin=.1)
        stv, stf = loft([(c + np.array([0, hgt * 1.1, 0], F32), .025, .025), (c + np.array([0, hgt * 1.1 + .35, 0], F32), .02, .02)], 4, (False, False))
        solid('acorn%d' % i, 'tree', np.concatenate([nv, cv2_, stv]), np.concatenate([nf, cf2 + len(nv), stf + len(nv) + len(cv2_)]), 'acorn', .01)
    rig['pivots']['body'] = [0, 2.2, 0]
    hb = Hh['head_v']; rig['pivots']['head'] = [0, 2.35, round(float(hb[:, 2].min()) + .35, 4)]
    rig['pivots']['tree'] = [round(x, 4) for x in TJ['base']]
    rig['parent'] = {k: 'body' for k in ('head', 'tree')}; rig['sub'] = SUB
    np.savez(V.ME + 'out/dense.npz', **out)
    np.savez(V.ME + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1); json.dump(info, open(V.ME + 'out/parts.json', 'w'), indent=1)
    per = {}
    for k in rig['parts']: per[SUB[out[k + '_s'][0]]] = per.get(SUB[out[k + '_s'][0]], 0) + len(out[k + '_f'])
    print('dense per kind', per)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t, 1))
