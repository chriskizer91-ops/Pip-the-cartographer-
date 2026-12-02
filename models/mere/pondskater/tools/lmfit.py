# Landmark solve: the four drawings' cameras and the skater's key points (beak, tail, eye, feet, knees), symmetric left/right,
# from hand-read picture positions (4x zooms). Least squares; the drawings disagree (front: the rear feet spread wider than the
# front feet; three-quarter: the rear-left foot is drawn nearer than the front-left), so this is the best compromise.
# The top-down drawing's scale is fixed (274 px per metre = feet 1.5 m across). Output out/landmarks.json (start for fit.py).
import numpy as np, json, sys, os
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(__file__))
import views as V
PTS = ['beak', 'tail', 'eye', 'ff', 'rf', 'fk', 'rk']
DIM = {'beak': 'yz', 'tail': 'yz', 'eye': 'xyz', 'ff': 'xz', 'rf': 'xz', 'fk': 'xyz', 'rk': 'xyz'}
P0 = {'beak': [.48, .89], 'tail': [.8, -.73], 'eye': [.15, .65, .57], 'ff': [.6, .77], 'rf': [.6, -.78], 'fk': [.33, .45, .52], 'rk': [.45, .57, -.56]}
CAM0 = {'front': dict(ph=.08, s=360., u0=421., v0=380.), 'q': dict(th=1.15, ph=.1, s=300., u0=1230., v0=375.),
        'side': dict(ph=.03, s=295., u0=420., v0=818.), 'top': dict(u0=1241., v0=663.)}
FIX = {'front': dict(th=0.), 'side': dict(th=np.pi / 2), 'top': dict(th=np.pi / 2, ph=np.pi / 2 - 1e-4, s=274.)}
# (view, point, side +1 = the skater's left / -1 right / 0 middle, u, v, weight); pad points = the pad's bottom centre
OBS = [('front', 'beak', 0, 423, 251, 1), ('front', 'eye', 1, 474, 170, 1), ('front', 'eye', -1, 367, 170, 1),
       ('front', 'ff', 1, 605, 383, 1), ('front', 'ff', -1, 235, 383, 1), ('front', 'rf', 1, 688, 338, 1), ('front', 'rf', -1, 147, 338, 1),
       ('front', 'fk', 1, 555, 229, .7), ('front', 'fk', -1, 287, 229, .7), ('front', 'rk', 1, 601, 169, .7), ('front', 'rk', -1, 241, 169, .7),
       ('q', 'beak', 0, 1026, 242, 1), ('q', 'tail', 0, 1405, 117, 1), ('q', 'eye', 1, 1142, 174, 1), ('q', 'eye', -1, 1050, 165, .4),
       ('q', 'ff', 1, 958, 355, 1), ('q', 'ff', -1, 1108, 312, 1), ('q', 'rf', 1, 1277, 387, 1), ('q', 'rf', -1, 1546, 333, 1),
       ('q', 'fk', 1, 1009, 228, .7), ('q', 'fk', -1, 1116, 235, .5), ('q', 'rk', 1, 1234, 235, .5), ('q', 'rk', -1, 1434, 171, .7),
       ('side', 'beak', 0, 158, 678, 1), ('side', 'tail', 0, 636, 584, 1), ('side', 'eye', 1, 256, 625, 1),
       ('side', 'ff', 1, 207, 819, 1), ('side', 'rf', 1, 691, 819, 1), ('side', 'rf', -1, 577, 809, .3),
       ('side', 'fk', 1, 265, 689, .7), ('side', 'rk', 1, 586, 654, .7), ('side', 'rk', -1, 519, 714, .3),
       ('top', 'beak', 0, 997, 663, 1), ('top', 'tail', 0, 1441, 662, 1), ('top', 'eye', 1, 1086, 697, .6), ('top', 'eye', -1, 1086, 629, .6),
       ('top', 'ff', 1, 1031, 832, 1), ('top', 'ff', -1, 1031, 499, 1), ('top', 'rf', 1, 1456, 832, 1), ('top', 'rf', -1, 1456, 499, 1)]
# top-down drawing: each leg is a straight line in plan; the knee must lie on it (foot, a point on the drawn leg near the body)
LINES = [('fk', -1, (1031, 499), (1134, 586)), ('rk', -1, (1456, 499), (1327, 575)), ('fk', 1, (1031, 832), (1134, 740)), ('rk', 1, (1456, 832), (1327, 750))]
# the clearest drawings lead: the top-down one sets the plan (feet, beak, tail), the side one the heights; the three-quarter
# drawing's feet are drawn in a pose no single camera can see (its rear-left foot is nearer than its front-left one), so its camera
# is kept on the front-left side (where its face and both eyes say it is) and its feet count less
WK = {'top': 3., 'side': 2., 'front': 1., 'q': 1.}; WQF = .35
CK = [(k, a) for k in ('front', 'q', 'side', 'top') for a in CAM0[k]]
def unpack(x):
    i = 0; P = {}
    for p in PTS:
        n = len(DIM[p]); vals = dict(zip(DIM[p], x[i:i + n])); i += n
        P[p] = np.array([vals.get('x', 0.), vals.get('y', 0.), vals.get('z', 0.)])
    C = {k: dict(FIX.get(k, {})) for k in ('front', 'q', 'side', 'top')}
    for (k, a) in CK: C[k][a] = x[i]; i += 1
    return P, C
def res(x):
    P, C = unpack(x); out = []
    for k, p, sx, u, v, w in OBS:
        w = w * WK.get(k, 1) * (WQF if (k == 'q' and p in ('ff', 'rf', 'fk', 'rk')) else 1)
        q = P[p] * np.array([sx if sx else 1, 1, 1]); pu, pv, _ = V.make_proj(C[k])(q[None]); out += [w * (pu[0] - u), w * (pv[0] - v)]
    for p, sx, a, b in LINES:
        q = P[p] * np.array([sx, 1, 1]); pu, pv, _ = V.make_proj(C['top'])(q[None]); a = np.array(a, float); b = np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a); r = np.array([pu[0], pv[0]]) - a; out.append(.7 * (r[0] * d[1] - r[1] * d[0]))
    return np.array(out)
if __name__ == '__main__':
    x0 = np.concatenate([P0[p] for p in PTS] + [[CAM0[k][a] for k, a in CK]])
    lo = np.full(len(x0), -np.inf); hi = np.full(len(x0), np.inf); iq = len(x0) - len(CK) + CK.index(('q', 'th')); lo[iq], hi[iq] = .7, 1.45
    r = least_squares(res, x0, loss='soft_l1', f_scale=8, diff_step=1e-4, bounds=(lo, hi)); P, C = unpack(r.x)
    rr = res(r.x); W_ = 1; print('rms px', round(float(np.sqrt(np.mean(rr ** 2))), 1))
    i = 0
    for k, p, sx, u, v, w in OBS: print('  %-5s %-4s %2d  err %5.1f %5.1f' % (k, p, sx, rr[i], rr[i + 1])); i += 2
    for p in PTS: print(p, P[p].round(3))
    for k in C: print(k, {a: round(float(b), 4) for a, b in C[k].items()})
    json.dump({'pts': {p: P[p].tolist() for p in PTS}, 'cams': {k: {a: float(b) for a, b in C[k].items()} for k in C}}, open(V.ME + 'out/landmarks.json', 'w'), indent=1)
