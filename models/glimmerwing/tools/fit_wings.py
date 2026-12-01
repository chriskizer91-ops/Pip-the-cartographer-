# Fit the folded pose of the wings: each spread wing (as drawn in the bottom view) is moved rigidly (rotation + translation)
# so the four folded wings match the purple wing outlines of the front and side views, hidden where the body is in front,
# without sinking into the body or the ground. Right wings mirror the left. Result: out/wings.json {name: {q (x,y,z,w), p}}.
import numpy as np, cv2, json, sys, os
from scipy import ndimage as ndi
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC
rgb, fg, bg, C = V.sheet(); F32 = np.float32
VW = {'front': (V.front, V.F_REG), 'side': (V.side, V.S_REG)}
def zbuf(u, v, dep, shape, k=3):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], dep[ok])
    return zb.reshape(H, Wd)
bv, bf = SC.mesh_field(SC.body, (-.68, SC.Y_BOT - .01, -.66), (.68, SC.Y_TOP + .01, .68), .006)
BZ = {k: zbuf(*fn(bv), fg.shape) for k, (fn, reg) in VW.items()}
ART = {k: V.region(C['wing'], reg) for k, (fn, reg) in VW.items()}
_f = rgb.astype(np.int32); CORE = C['wing'] & (_f[..., 0] > 200) & (_f[..., 1] > 105) & (_f[..., 2] < 140)   # eye-spot cores
ARTS = {k: V.region(CORE, reg) for k, (fn, reg) in VW.items()}
W = {}
for nm, v0, ff, fb, hg in SC.wing_list():
    dv, df, dn = SC.densify(v0, np.vstack([ff, fb]), .02); dv = np.unique(dv.round(5), axis=0).astype(F32)
    # the root part hidden behind the body in the spread view may sink into the body when folded; the rest may not
    vis = SC.body(dv * np.array([1, 1, 0], F32) + np.array([0, 0, .0], F32)) < -.01
    u, v, _ = V.spread(dv); spot = CORE[np.clip(v.round().astype(int), 0, fg.shape[0] - 1), np.clip(u.round().astype(int), 0, fg.shape[1] - 1)]
    W[nm] = (dv, hg, vis, spot)
M = np.diag([-1, 1, 1]).astype(F32)
def basis(out, nrm):
    out = np.asarray(out, F32); out /= np.linalg.norm(out); n = np.asarray(nrm, F32); n = n - out * (n @ out); n /= np.linalg.norm(n)
    return np.stack([out, np.cross(n, out), n], 1)
STARTS = [((.25, -.62, -.74), (1, .1, .1), (.62, 1.05, .02)), ((.3, -.65, -.7), (.95, .2, .2), (.5, 1.0, 0.)), ((.35, -.75, -.55), (.9, .1, .4), (.5, 1.0, .05)),
          ((.3, -.5, -.8), (.95, .25, .0), (.5, 1.05, -.05))]
SI = int(os.environ.get('WSTART', 0))
if SI < len(STARTS): _o, _n, _p = STARTS[SI]
else:   # random restarts around the best hand start
    _r = np.random.default_rng(SI); _b = STARTS[3]
    _o = tuple(np.array(_b[0]) + _r.normal(0, .15, 3)); _n = tuple(np.array(_b[1]) + _r.normal(0, .2, 3)); _p = tuple(np.array(_b[2]) + _r.normal(0, .06, 3))
R0 = {'U': basis(_o, _n), 'L': basis((_o[0] * .8, _o[1] * 1.2, _o[2] * .8), _n)}
def xf(prm, key):
    r = Rot.from_rotvec(prm[key][:3]).as_matrix().astype(F32); return R0[key] @ r, np.asarray(prm[key][3:6], F32)
def posed(prm):
    out = {}
    for key in ('U', 'L'):
        R, p = xf(prm, key)
        for S, mir in (('L', False), ('R', True)):
            pts, hg, _, _ = W['w' + key + S]; sc = prm[key][6]
            if not mir: out['w' + key + S] = ((pts - hg) * sc) @ R.T + p
            else: Rm = M @ R @ M; out['w' + key + S] = ((pts - hg) * sc) @ Rm.T + M @ p
    return out
def score(prm, detail=False):
    P = posed(prm); allp = np.concatenate(list(P.values())); tot = 0; res = {}; spot = np.concatenate([W[n][3] for n in P])
    for k, (fn, reg) in VW.items():
        u, v, d = fn(allp); ui = np.clip(u.round().astype(int), 0, fg.shape[1] - 1); vi = np.clip(v.round().astype(int), 0, fg.shape[0] - 1)
        vis = d >= BZ[k][vi, ui] - .01
        m = np.zeros(fg.shape, bool)
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2): m[np.clip(vi[vis] + dy, 0, fg.shape[0] - 1), np.clip(ui[vis] + dx, 0, fg.shape[1] - 1)] = True
        m = V.region(m, reg); a = ART[k]; iou = (m & a).sum() / max(1, (m | a).sum()); res[k] = round(float(iou), 3); tot += iou
        sv = vis & spot; ms = np.zeros(fg.shape, bool)
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2): ms[np.clip(vi[sv] + dy, 0, fg.shape[0] - 1), np.clip(ui[sv] + dx, 0, fg.shape[1] - 1)] = True
        ms = V.region(ms, reg); a = ARTS[k]; iou2 = (ms & a).sum() / max(1, (ms | a).sum()); res[k + '_spot'] = round(float(iou2), 3); tot += .7 * iou2
    visw = np.concatenate([W[n][2] for n in P]); inside = (SC.body(allp[visw]) > .015).mean(); below = (allp[:, 1] < .01).mean()
    tot -= 3 * inside + 5 * below; res['inside'] = round(float(inside), 3); res['below'] = round(float(below), 3)
    return (tot, res) if detail else tot
if __name__ == '__main__':
    prm = {'U': [0, 0, 0, _p[0], _p[1], _p[2], .9], 'L': [0, 0, 0, _p[0] - .04, .70, _p[2] - .07, .9]}
    best, det = score(prm, True); print('start', round(best, 3), det, flush=True)
    steps = {'U': [.1] * 3 + [.04] * 3 + [.03], 'L': [.1] * 3 + [.04] * 3 + [.03]}
    for it in range(80):
        imp = False
        for key in ('U', 'L'):
            for i in range(7):
                for sg in (1, -1):
                    q = json.loads(json.dumps(prm)); q[key][i] += sg * steps[key][i]
                    if not .8 <= q[key][6] <= 1.0: continue
                    s = score(q)
                    if s > best + 1e-5: best, prm, imp = s, q, True
        if not imp:
            for key in steps: steps[key] = [s * .6 for s in steps[key]]
            if steps['U'][0] < .004: break
        if it % 5 == 0: print('it', it, round(best, 4), score(prm, True)[1], flush=True)
    best, det = score(prm, True); print('final', round(best, 3), det)
    out = {}
    for key in ('U', 'L'):
        R, p = xf(prm, key)
        out['w' + key + 'L'] = {'q': Rot.from_matrix(R).as_quat().tolist(), 'p': p.tolist(), 's': prm[key][6]}
        out['w' + key + 'R'] = {'q': Rot.from_matrix(M @ R @ M).as_quat().tolist(), 'p': (M @ p).tolist(), 's': prm[key][6]}
    sfx = os.environ.get('WOUT', '')
    json.dump(out, open(V.ME + 'out/wings%s.json' % sfx, 'w'), indent=1); json.dump(dict(prm, start=SI, score=best), open(V.ME + 'out/wings_prm%s.json' % sfx, 'w'))
