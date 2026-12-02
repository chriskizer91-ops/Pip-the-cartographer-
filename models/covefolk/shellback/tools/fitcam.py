# Fit each drawing's camera and the shape's sizes to the drawn outlines (outline overlap, IoU), in alternating rounds:
# cameras (shape held) -> shape groups (cameras held, mean IoU over the four drawings) -> cameras again.
# The top view is the plan: its camera is straight down with 153 px per metre (3.5 m nose to tail), only its centre moves.
# Where the drawings disagree (the front drawing turns the lantern arm and the pennant sideways), that part of the front drawing is
# left out of the score. Output: out/cams.json, out/shape.json, dbg/ov_<view>.png
import numpy as np, json, sys, os, time
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shape as S, sil
rgb, FG, _ = V.sheet(); SH = FG.shape
IGN = {'front': [(205, 12, 448, 122)]}          # front drawing: lantern, arm and pennant drawn turned sideways
WV = {'front': 1., 'q': .7, 'side': 1., 'top': 1.}
def refmask(k):
    m = V.vmask(k).copy()
    return m
REF = {k: refmask(k) for k in V.ORDER}
def score(k, s):
    x0, y0, x1, y1 = V.REG[k]; a = s[y0:y1, x0:x1].copy(); b = REF[k][y0:y1, x0:x1].copy()
    for (u0, v0, u1, v1) in IGN.get(k, []): a[v0 - y0:v1 - y0, u0 - x0:u1 - x0] = False; b[v0 - y0:v1 - y0, u0 - x0:u1 - x0] = False
    return sil.iou(a, b)
CAMK = {'front': ['th', 'ph', 's', 'u0', 'v0'], 'q': ['th', 'ph', 's', 'u0', 'v0'], 'side': ['th', 'ph', 's', 'u0', 'v0'], 'top': ['th', 'u0', 'v0']}
CAMSC = {'th': .03, 'ph': .03, 's': 5, 'u0': 4, 'v0': 4}
GROUPS = {
    'shell': ['ax', 'az', 'zc', 'pn', 'kf', 'kb', 'da', 'db'],
    'body': ['bz', 'bx', 'bl', 'be'],
    'head': ['hy', 'hz', 'hx', 'hh', 'hl', 'sy', 'sz', 'sx', 'sh', 'sl', 'ny', 'nz', 'nr'],
    # flipper tips and roots were measured, and the roll (the drawings show the flippers' upper faces turned out and forward) (plan from the top drawing, heights from the front / side drawings); only these move
    'front_flippers': ['fry', 'fty', 'fW', 'fT'],
    'rear_flippers': ['rry', 'rty', 'rW', 'rT', 'tly', 'tlr'],
    'deck': ['dR', 'dT', 'dH', 'pR', 'ph', 'ry', 'sag'],
    'mast': ['mx', 'mz', 'lz', 'ly0', 'ly1', 'lw', 'pz', 'py0', 'py1', 'pty'],
    'cargo': ['cx', 'cz', 'cs', 'ch', 'bkx', 'bkz', 'bkr', 'bkl', 'bka'],
}
H = .025
# sanity limits: no part may hide by leaving the scored regions or swallowing its neighbour
def valid(q):
    return (q['tlz1'] < q['tlz0'] - .15 and -1.35 < q['tlz0'] < -.85 and q['tlr'] > .08 and .3 < q['bx'] < .9 and q['be'] < 2.9 and q['bl'] > .5
            and 0 < q['kf'] < .5 and 0 <= q['kb'] < .3 and q['fT'] > .08 and q['rT'] > .07 and q['fW'] > .3 and q['rW'] > .25
            and q['ly1'] < q['mt'] - .15 and q['ly0'] < q['ly1'] - .25 and q['py0'] < q['py1'] - .15 and q['py1'] < q['mt'] - .05
            and abs(q['lz'] - q['az1']) < .2 and q['pz'] < q['mz'] - .3 and 1.0 < q['dT'] < 1.6 and .05 < q['dH'] < .2 and q['pR'] < q['dR']
            and q['ph'] > .1 and q['fry'] < .75 and q['fty'] > .02 and q['rty'] > .02 and q['rry'] < .7 and q['hh'] > .2 and q['hx'] > .3)
def nm(loss, x0, sc, fev, rounds=2, tag=''):
    x0 = np.asarray(x0, float); sc = np.asarray(sc, float)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6)); x0 = r.x; sc = sc * .5
    print('  %-16s IoU %.4f' % (tag, -r.fun), flush=True); return x0
def fit_cams(q, C):
    pts = sil.field_points(q, H); pr = S.props(q)
    for k in V.ORDER:
        keys = CAMK[k]; c0 = dict(C[k])
        def loss(x):
            c = dict(c0); c.update(dict(zip(keys, x))); return -score(k, sil.silhouette(q, c, SH, pts, pr, H))
        x = nm(loss, [c0[kk] for kk in keys], [CAMSC[kk] for kk in keys], 400, 2, 'cam ' + k); C[k].update(dict(zip(keys, map(float, x))))
    return C
def total(q, C, pts=None, pr=None):
    pts = pts if pts is not None else sil.field_points(q, H); pr = pr if pr is not None else S.props(q)
    sc = {k: score(k, sil.silhouette(q, C[k], SH, pts, pr, H)) for k in V.ORDER}
    return sum(sc[k] * WV[k] for k in sc) / sum(WV.values()), sc
def fit_group(q, C, g, fev=500):
    keys = GROUPS[g]
    org = g not in ('mast', 'cargo')
    base_pts = sil.field_points(q, H) if not org else None; base_pr = S.props(q) if org else None
    def loss(x):
        qq = dict(q); qq.update(dict(zip(keys, x)))
        S.derive(qq)
        if min(qq['fW'], qq['fT'], qq['rW'], qq['rT'], qq['bh'], qq['hh'], qq['sh'], qq['nr'], qq['tlr'], qq['cs'], qq['bkr']) <= .02 or not valid(qq): return 0
        try:
            pts = sil.field_points(qq, H) if org else base_pts
            pr = S.props(qq) if not org or g == 'shell' else base_pr
            return -total(qq, C, pts, pr)[0]
        except Exception: return 0
    x = nm(loss, [q[k] for k in keys], [max(abs(q[k]) * .08, .02) for k in keys], fev, 2, g); q.update(dict(zip(keys, map(float, x))))
    return q
if __name__ == '__main__':
    t0 = time.time(); q = S.params(); C = V.cams()
    what = sys.argv[1:] or ['cams', 'shapes', 'cams', 'shapes', 'cams']
    for step in what:
        if step == 'cams': C = fit_cams(q, C)
        elif step == 'shapes':
            for g in GROUPS: q = fit_group(q, C, g)
        elif step in GROUPS: q = fit_group(q, C, step)
        json.dump(C, open(V.D + 'out/cams.json', 'w'), indent=1); json.dump(q, open(V.D + 'out/shape.json', 'w'), indent=1)
        m, sc = total(q, C); print(step, 'mean %.4f' % m, {k: round(v, 3) for k, v in sc.items()}, round(time.time() - t0), 's', flush=True)
    pts = sil.field_points(q, H); pr = S.props(q)
    for k in V.ORDER: sil.overlay(k, sil.silhouette(q, C[k], SH, pts, pr, H), V.D + 'dbg/ov_%s.png' % k)
    for k in V.ORDER: print(k, {kk: round(v, 4) for kk, v in C[k].items()})
