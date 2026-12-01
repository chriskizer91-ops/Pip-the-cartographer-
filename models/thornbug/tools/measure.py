# Measure the shell outline in the front, side and top views (spikes removed), save profiles.
import numpy as np, cv2, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V
rgb, fg, bg, C = V.sheet()
shellish = C['shell'] | C['dark']
out = {}
dbg = rgb.copy()
def rows_extent(pts, v0, v1):
    """for each pixel row: min and max u of the closed outline polygon"""
    m = np.zeros(fg.shape, np.uint8); cv2.fillPoly(m, [pts.round().astype(np.int32)], 1); res = []
    for v in range(v0, v1):
        xs = np.nonzero(m[v])[0]; res.append((v, int(xs.min()), int(xs.max())) if len(xs) else (v, None, None))
    return res, m.astype(bool)
# ---- front: upper outline around (406, 300)
cF = (V.F_CX, 300.)
sm = shellish.copy(); sm[318:] = False; sm[:, :120] = False; sm[:, 700:] = False
th, r, ok = V.polar(sm, C['spike'], cF, -8, 188)
pts = V.outline_pts(cF, th, r); pts = np.vstack([pts, [[pts[-1, 0], 318], [pts[0, 0], 318]]])
ext, mF = rows_extent(pts, 40, 318)
hw = [(V.F_G - v) / V.SF for v, a, b in ext if a is not None]; xw = [((b - a) / 2) / V.SF for v, a, b in ext if a is not None]
out['front'] = dict(y=hw[::-1], xw=xw[::-1], ok=float(ok.mean()))
cv2.polylines(dbg, [pts.round().astype(np.int32)], True, (255, 0, 255), 1)
# ---- side: upper outline around (398, 800)
cS = (V.S_CZ, 800.)
sm = shellish.copy(); sm[818:] = False; sm[:520] = False; sm[:, 700:] = False
# the head (dark green, under the front lip) is not shell
sm[790:, :300] &= C['shell'][790:, :300]
th, r, ok = V.polar(sm, C['spike'], cS, -6, 186)
pts = V.outline_pts(cS, th, r); pts = np.vstack([pts, [[pts[-1, 0], 812], [pts[0, 0], 812]]])
ext, mS = rows_extent(pts, 540, 812)
out['side'] = dict(y=[(V.S_G - v) / V.SS for v, a, b in ext if a is not None][::-1], zf=[(V.S_CZ - a) / V.SS for v, a, b in ext if a is not None][::-1],
                   zb=[(V.S_CZ - b) / V.SS for v, a, b in ext if a is not None][::-1], ok=float(ok.mean()))
cv2.polylines(dbg, [pts.round().astype(np.int32)], True, (255, 0, 255), 1)
# ---- top: full outline around (1118, 716); legs and the head are not shell
cT = (V.T_CX, 716.)
sm = shellish & ~C['leg']; sm[:480] = False; sm[:, :860] = False; sm[925:] = False
th, r, ok = V.polar(sm, C['spike'] | C['leg'], cT, -90, 270, n=1440)
# mirror-average left/right (angle t <-> 180 - t)
rr = np.interp(((180 - th + 90) % 360) - 90, th, r); r = (r + rr) / 2
pts = V.outline_pts(cT, th, r)
out['top'] = dict(th=th.tolist(), r=(r / V.T_HW).tolist(), cv=(cT[1] - V.T_V0) / (V.T_V1 - V.T_V0), ok=float(ok.mean()))
cv2.polylines(dbg, [pts.round().astype(np.int32)], True, (255, 0, 255), 1)
for k in ('front', 'side'):
    for kk, vv in out[k].items():
        if isinstance(vv, list): out[k][kk] = [round(float(x), 5) for x in vv]
json.dump(out, open(V.ME + 'out/profiles.json', 'w'))
cv2.imwrite(V.ME + 'out/outlines.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
f = out['front']; s = out['side']
print('front: top y %.3f  max half-width %.3f  reliable rays %.2f' % (max(f['y']), max(f['xw']), f['ok']))
print('side: top y %.3f  front z %.3f  back z %.3f  reliable %.2f' % (max(s['y']), max(s['zf']), min(s['zb']), s['ok']))
print('top: reliable %.2f, plan centre (v fraction) %.3f, plan half-width check %.3f' % (out['top']['ok'], out['top']['cv'], max(np.array(out['top']['r']) * np.abs(np.cos(np.radians(th))))))
