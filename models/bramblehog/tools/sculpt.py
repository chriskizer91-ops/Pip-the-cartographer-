# Dense bramblehog: the body hull and ball hull (marching cubes, from hull.py) plus exact faceted solids for the rigid parts, each
# split into many small triangles so the art can be painted onto them: 5-sided thorns and creased leaves where place.py put them,
# the pink snout (6-sided, tapered), two fists (stretched icosahedra) and two leg+foot blocks, sized from the front and side views.
# Output: out/dense.npz (per part v, f, n, sub), out/low_exact.npz (the faceted parts' game meshes), out/rig.json
import numpy as np, json, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
F32 = np.float32
SUB = ['coat', 'thorn', 'leaf', 'snout', 'fist', 'foot', 'ball']
P = json.load(open(V.ME + 'out/parts.json')); Hh = np.load(V.ME + 'out/hull.npz')
def px2x(u): return (u - V.FCX) / V.S
def px2y(v): return (V.GY - v) / V.S
def px2z(u): return (V.SCZ - u) / V.S
def orient(v, f, inside):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1)
    bad = (n * (cen - inside)).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return v, f
def frame(axis):
    axis = np.asarray(axis, F32); axis = axis / np.linalg.norm(axis)
    e1 = np.cross(axis, (0, 1, 0)) if abs(axis[1]) < .95 else np.cross(axis, (1, 0, 0)); e1 /= np.linalg.norm(e1); return axis, e1, np.cross(axis, e1)
def pyramid(base, axis, r, h, n=5, spin=0.):
    axis, e1, e2 = frame(axis)
    ring = [base + r * (np.cos(spin + 2 * np.pi * k / n) * e1 + np.sin(spin + 2 * np.pi * k / n) * e2) for k in range(n)]
    v = np.array(ring + [base + axis * h], F32); f = [(k, (k + 1) % n, n) for k in range(n)]
    return orient(v, np.array(f, np.int32), base + axis * h * .3)
def prism(c0, c1, rx0, ry0, rx1, ry1, n=6, caps=(False, True), spin=0.):
    """n-sided tapered prism from c0 to c1 (cross-section axes x and y in the world)"""
    c0 = np.asarray(c0, F32); c1 = np.asarray(c1, F32); v = []
    for c, rx, ry in ((c0, rx0, ry0), (c1, rx1, ry1)):
        for k in range(n):
            a = spin + 2 * np.pi * k / n; v.append(c + np.array([np.cos(a) * rx, np.sin(a) * ry, 0], F32))
    f = []
    for k in range(n):
        j = (k + 1) % n; f += [(k, j, n + j), (k, n + j, n + k)]
    if caps[0]: f += [(0, k, k + 1) for k in range(1, n - 1)]
    if caps[1]: f += [(n, n + k, n + k + 1) for k in range(1, n - 1)]
    return orient(np.array(v, F32), np.array(f, np.int32), (c0 + c1) / 2)
def ico(c, r3, seed=0):
    t = (1 + 5 ** .5) / 2
    v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], F32)
    v = v / np.linalg.norm(v[0])
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)], np.int32)
    a = .35 + seed; R_ = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]], F32)
    v = (v @ R_.T) * np.asarray(r3, F32) + np.asarray(c, F32); return orient(v, f, np.asarray(c, F32))
def box(lo, hi, top_shrink=(0, 0), bottom=False):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); sx, sz = top_shrink
    v = np.array([(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), (lo[0], lo[1], hi[2]),
                  (lo[0] + sx, hi[1], lo[2] + sz), (hi[0] - sx, hi[1], lo[2] + sz), (hi[0] - sx, hi[1], hi[2] - sz), (lo[0] + sx, hi[1], hi[2] - sz)], F32)
    f = [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7)]
    if bottom: f += [(0, 2, 1), (0, 3, 2)]
    return orient(v, np.array(f, np.int32), (lo + hi) / 2)
def leaf(c, n, t, L, W, two):
    c = np.asarray(c, F32); n = np.asarray(n, F32); n /= np.linalg.norm(n); t = np.asarray(t, F32); t = t - n * (t @ n); t /= np.linalg.norm(t); w = np.cross(n, t)
    c = c + n * .018
    base = c - t * L * .5; tip = c + t * L * .5 + n * .03; s1 = c - t * L * .08 + w * W * .5 + n * .006; s2 = c - t * L * .08 - w * W * .5 + n * .006; mid = c + n * .022
    v = np.array([base, s1, tip, s2, mid], F32); f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], np.int32)
    nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f[(nn @ n) < 0] = f[(nn @ n) < 0][:, ::-1]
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
def densify(v, f, edge=.005):
    """split every triangle into an n x n grid of small ones (each face keeps its own vertices, so normals stay exactly flat)"""
    V_, F_, N_ = [], [], []; base = 0
    for a, b, c in f:
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n); pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= np.linalg.norm(nn)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32)
# ---- sizes read off the front and side views (sheet px -> units)
SNOUT = dict(x=0., y=px2y(264), rx=(235 - 192) / 2 / V.S, ry=(279 - 249) / 2 / V.S, z0=px2z(796) - .05, z1=px2z(754))
# fists: x and y from the front view (centres 80 px either side of the snout, v 315). The side view draws them on the flank, which a
# fist held in front of the belly can't be: they sit on the belly surface instead, a third sunk in
FIST = dict(x=(291 - V.FCX) / V.S, y=px2y(315), r=((310 - 272) / 2 / V.S, (336 - 294) / 2 / V.S, .085))
def _front_z(x, y):
    v = Hh['body_v']; sel = (np.abs(v[:, 0] - x) < .02) & (np.abs(v[:, 1] - y) < .02) & (v[:, 2] > 0); return float(v[sel, 2].max())
FIST['z'] = _front_z(FIST['x'], FIST['y']) + FIST['r'][2] * .35
FOOT = dict(x=.255, hw=.088, y1=px2y(397), z0=-.085, z1=.22)
LEG = dict(hw=.07, y0=px2y(398), y1=.30, z0=-.02, z1=.15)
if __name__ == '__main__':
    t = time.time(); out = {}; low = {}; rig = {'parts': {}, 'pivots': {}, 'parent': {}}; tot = 0
    def add(name, group, v, f, n, sub):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.full(len(v), SUB.index(sub), np.uint8)
        rig['parts'][name] = group; tot += len(f)
    def solid(name, group, lv, lf, sub, edge=.005):
        low[name] = (lv, lf); v, f, n = densify(lv, lf, edge); add(name, group, v, f, n, sub)
    v, f = Hh['body_v'], Hh['body_f']; add('coat', 'body', v, f, G.vnormals(v, f), 'coat')
    v, f = Hh['ball_v'], Hh['ball_f']; add('ball', 'ball', v, f, G.vnormals(v, f), 'ball')
    s = SNOUT; lv, lf = prism((0, s['y'] + .005, s['z0']), (0, s['y'], s['z1']), s['rx'] * 1.05, s['ry'] * 1.1, s['rx'], s['ry'], 6, (False, True), spin=np.pi / 6)
    solid('snout', 'body', lv, lf, 'snout', .004)
    for S_, sx in (('L', 1), ('R', -1)):      # L/R = the creature's own left (+x) / right
        F_ = FIST; lv, lf = ico((sx * F_['x'], F_['y'], F_['z']), F_['r'], seed=.4 * sx); solid('fist' + S_, 'fist' + S_, lv, lf, 'fist', .004)
        rig['pivots']['fist' + S_] = [round(sx * F_['x'] * .7, 4), round(F_['y'] + .1, 4), round(F_['z'] - .18, 4)]
        fo = FOOT; x0, x1 = sx * fo['x'] - fo['hw'], sx * fo['x'] + fo['hw']
        lv1, lf1 = box((x0, 0, fo['z0']), (x1, fo['y1'], fo['z1']), (.012, .02))
        le = LEG; lv2, lf2 = box((sx * fo['x'] - le['hw'], le['y0'] - .02, le['z0']), (sx * fo['x'] + le['hw'], le['y1'], le['z1']))
        lf2 = lf2[:8]   # leg: four sides only (top is inside the body, bottom inside the foot)
        lv = np.concatenate([lv1, lv2]); lf = np.concatenate([lf1, lf2 + len(lv1)]); solid('foot' + S_, 'foot' + S_, lv, lf, 'foot', .005)
        rig['pivots']['foot' + S_] = [round(sx * fo['x'], 4), .3, round((le['z0'] + le['z1']) / 2, 4)]
    # the measured rim length runs from the thorn-free outline (which sits a little outside the coat's dips) to the tip, and the base
    # width is cut where the thorn meets that outline: both read short. TH_LS / TH_RS scale them (picked by outline overlap, see run_all.sh)
    LS = float(os.environ.get('TH_LS', 1.0)); RS = float(os.environ.get('TH_RS', 1.0))
    for i, th in enumerate(P['thorns']):
        ax = np.array(th['ax'], F32); base = np.array(th['base'], F32) - ax * .035
        lv, lf = pyramid(base, ax, th['r'] * RS, th['L'] * LS + .035, 5, spin=i * 1.3); solid('th%02d' % i, th['grp'], lv, lf, 'thorn', .006)
    for i, lf_ in enumerate(P['leaves']):
        lv, lf = leaf(lf_['c'], lf_['n'], lf_['t'], max(lf_['L'], .1), max(lf_['W'], .08), lf_['rim']); solid('lf%02d' % i, lf_['grp'], lv, lf, 'leaf', .005)
    rig['pivots']['body'] = [0, .62, 0]; rig['pivots']['ball'] = [round(float(x), 4) for x in G.BALL_C]
    for k in rig['pivots']:
        if k != 'body' and k != 'ball': rig['parent'][k] = 'body'
    rig['sub'] = SUB
    np.savez(V.ME + 'out/dense.npz', **out)
    np.savez(V.ME + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1)
    per = {}
    for k in rig['parts']: per[SUB[out[k + '_s'][0]]] = per.get(SUB[out[k + '_s'][0]], 0) + len(out[k + '_f'])
    print('dense per kind', per)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t, 1))
