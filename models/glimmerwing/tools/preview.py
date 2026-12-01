# Quick look: coarse body + the exact low parts drawn as outlines over the three views (wings spread in the spread view,
# folded by out/wings.json in the front and side views when it exists). usage: preview.py out.png
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC
from scipy.spatial.transform import Rotation as Rot
def fold_xf(nm):
    fp = V.ME + 'out/wings.json'
    if not os.path.exists(fp): return None
    W = json.load(open(fp))[nm]; return Rot.from_quat(W['q']).as_matrix().astype(np.float32), np.array(W['p'], np.float32)
def parts(coarse=.012, fold=True):
    out = []
    v, f = SC.mesh_field(SC.body, (-.68, SC.Y_BOT - .01, -.66), (.68, SC.Y_TOP + .01, .68), coarse); out.append(('body', v, f))
    out.append(('shards',) + SC.merge([SC.shard(r, t, n, w) for nm, r, t, n, w in SC.shard_list()]))
    out.append(('feet',) + SC.merge([SC.foot(sx, z, x) for nm, x, z in SC.FEET for sx in (1, -1)]))
    prm = SC.ant_params()
    for sx in (1, -1):
        B, pl = SC.ant_parts(sx, prm); out.append(('ant',) + SC.merge([(v, f) for nm, v, f, s in pl]))
    wings = []
    for nm, v0, ff, fb, hg in SC.wing_list(): wings.append((nm, v0, np.vstack([ff, fb]), hg))
    return out, wings
def place(v, nm, hg, folded):
    if not folded: return v
    xf = fold_xf(nm)
    if xf is None: return v
    R, p = xf; return (v - hg) @ R.T + p
def draw(img, fn, v, f, col):
    u, vv, d = fn(v)
    for t in f: cv2.polylines(img, [np.stack([u[t], vv[t]], 1).round().astype(np.int32)], True, col, 1)
if __name__ == '__main__':
    rgb = V.sheet()[0]; img = (rgb * .75).astype(np.uint8)
    out, wings = parts()
    for nm, v, f in out:
        col = {'body': (255, 255, 255), 'shards': (0, 255, 255), 'feet': (255, 0, 0), 'ant': (0, 255, 0)}[nm]
        for fn in (V.front, V.side, V.spread): draw(img, fn, v, f, col)
    for nm, v, f, hg in wings:
        draw(img, V.spread, v, f, (255, 0, 255))
        vf = place(v, nm, hg, True); draw(img, V.front, vf, f, (255, 0, 255)); draw(img, V.side, vf, f, (255, 0, 255))
    cv2.imwrite(sys.argv[1], cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
