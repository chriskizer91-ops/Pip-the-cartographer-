# Fit the antenna fan (stalk end, fan direction, leaflet angles and lengths) so its outline matches the golden plumes drawn
# in the front, side and spread views. Both antennae are mirror images. Result: out/antenna.json (read by sculpt.py).
import numpy as np, cv2, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC
rgb, fg, bg, C = V.sheet()
VIEWS = {'front': (V.front, V.F_REG), 'side': (V.side, V.S_REG), 'spread': (V.spread, V.P_REG)}
def raster(v, f, fn):
    u, vv, d = fn(v); m = np.zeros(fg.shape, np.uint8)
    for t in f: cv2.fillPoly(m, [np.stack([u[t], vv[t]], 1).round().astype(np.int32)], 1)
    return m.astype(bool)
# body + shards (coarse) projected in each view: antenna pixels over the body are neither reward nor penalty
bv, bf = SC.mesh_field(SC.body, (-.68, SC.Y_BOT - .01, -.66), (.68, SC.Y_TOP + .01, .68), .012)
sv, sf = SC.merge([SC.shard(r, t, n, w) for nm, r, t, n, w in SC.shard_list()])
ART, BODY = {}, {}
for k, (fn, reg) in VIEWS.items():
    b = raster(bv, bf, fn) | raster(sv, sf, fn); BODY[k] = ndi.binary_dilation(b, iterations=2)
    a = V.region(fg & ~C['wing'], reg) & ~BODY[k]; a[int(V.P_G - 1.15 * V.SP) if k == 'spread' else int(V.F_G - 1.15 * V.SF):] = False   # antennae live above y=1.15
    ART[k] = a
def model(prm):
    vs, fs = [], []
    for sx in (1, -1):
        B, pl = SC.ant_parts(sx, prm); vs.append(SC.merge([(v, f) for nm, v, f, s in pl]))
    return SC.merge(vs)
def score(prm, detail=False):
    v, f = model(prm); tot = 0; res = {}
    for k, (fn, reg) in VIEWS.items():
        m = raster(v, f, fn) & ~BODY[k]; a = ART[k]; iou = (m & a).sum() / max(1, (m | a).sum()); res[k] = round(float(iou), 3); tot += iou
    return (tot, res) if detail else tot
KEYS = [('end', 0, .03), ('end', 1, .03), ('end', 2, .03), ('base', 0, .02), ('base', 2, .02), ('alpha', None, 6.), ('phi0', None, 8.), ('phi1', None, 6.),
        ('L0', None, .03), ('L1', None, .03), ('wr', None, .03)]
def get(p, k, i): return p[k][i] if i is not None else p[k]
def put(p, k, i, x):
    q = json.loads(json.dumps(p))
    if i is None: q[k] = x
    else: q[k][i] = x
    return q
if __name__ == '__main__':
    prm = dict(SC.ANT0); best, det = score(prm, True); print('start', round(best, 3), det, flush=True)
    steps = [s for _, _, s in KEYS]
    for it in range(40):
        imp = False
        for j, (k, i, _) in enumerate(KEYS):
            for sg in (1, -1):
                q = put(prm, k, i, get(prm, k, i) + sg * steps[j])
                if q['wr'] < .12 or q['wr'] > .45 or q['L0'] < .08 or q['L1'] > .6: continue
                s = score(q)
                if s > best + 1e-5: best, prm, imp = s, q, True
        if not imp:
            steps = [s * .6 for s in steps]
            if steps[0] < .004: break
        print('it', it, round(best, 4), flush=True)
    best, det = score(prm, True); print('final', round(best, 3), det)
    json.dump({k: prm[k] for k in ('base', 'end', 'alpha', 'phi0', 'phi1', 'L0', 'L1', 'wr', 'n')}, open(V.ME + 'out/antenna.json', 'w'), indent=1)
    print(json.dumps(prm))
