# Body outlines without the thorns: for every view (5 top-row views + the ball), outline radius along rays from the view's centre,
# then a grey opening over the angle (window ~20 deg) removes the narrow thorns/snout/leaf tips and keeps the round body.
# Output: out/outlines.npz (body masks per view, thorn-protrusion masks), out/outlines.png (debug).
import numpy as np, cv2, sys, os, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, classes as CL
rgb, fg, bg = V.sheet(); C = CL.classes(rgb, fg)
def polar(mask, c, n=720, rmax=260):
    th = np.linspace(0, 360, n, endpoint=False); r = np.zeros(n); H, Wd = mask.shape; rs = np.arange(0, rmax, .5)
    for i, t in enumerate(th):
        u = c[0] + rs * np.cos(np.radians(t)); v = c[1] - rs * np.sin(np.radians(t))
        ui = np.clip(u.round().astype(int), 0, Wd - 1); vi = np.clip(v.round().astype(int), 0, H - 1)
        idx = np.nonzero(mask[vi, ui])[0]; r[i] = rs[idx.max()] if len(idx) else 0
    return th, r
def body_outline(mask, c, win_deg=20, lo=None):
    th, r = polar(mask, c); n = len(th); w = int(win_deg / 360 * n) | 1
    rb = ndi.grey_opening(r, size=w, mode='wrap'); rb = ndi.gaussian_filter1d(rb, 3, mode='wrap')
    pts = np.stack([c[0] + rb * np.cos(np.radians(th)), c[1] - rb * np.sin(np.radians(th))], 1)
    m = np.zeros(mask.shape, np.uint8); cv2.fillPoly(m, [pts.round().astype(np.int32)], 1); m = m.astype(bool) & mask
    m = ndi.binary_opening(m, iterations=2)
    return m, th, r, rb, pts
out = {}; dbg = rgb.copy(); info = {}
names = ['front', 'q1', 'side', 'q3', 'back']
for i, nm in enumerate(names):
    m = V.view_mask(fg, i); mb = m.copy(); mb[396:] = False            # feet and legs are separate parts
    ys, xs = np.nonzero(mb); c = (xs.mean(), ys.mean())
    body, th, r, rb, pts = body_outline(mb, c)
    out[nm] = body; out[nm + '_prot'] = m & ~ndi.binary_dilation(body, iterations=1); out[nm + '_prot'][396:] = False
    info[nm] = dict(c=[float(c[0]), float(c[1])], umin=int(np.nonzero(body.any(0))[0].min()), umax=int(np.nonzero(body.any(0))[0].max()),
                    vmin=int(np.nonzero(body.any(1))[0].min()), vmax=int(np.nonzero(body.any(1))[0].max()))
    cv2.polylines(dbg, [pts.round().astype(np.int32)], True, (255, 0, 255), 1)
    print(nm, info[nm])
mbl = V.ball_mask(fg); mbl[792:] &= C['green'][792:] | C['brown'][792:]; mbl = ndi.binary_opening(mbl, iterations=2)
ys, xs = np.nonzero(mbl); c = (xs.mean(), ys.mean())
body, th, r, rb, pts = body_outline(mbl, c, 22)
out['ball'] = body; out['ball_full'] = mbl; out['ball_prot'] = mbl & ~ndi.binary_dilation(body, iterations=1)
info['ball'] = dict(c=[float(c[0]), float(c[1])], r_mean=float(rb.mean()), r_min=float(rb.min()), r_max=float(rb.max()),
                    umin=int(np.nonzero(body.any(0))[0].min()), umax=int(np.nonzero(body.any(0))[0].max()), vmin=int(np.nonzero(body.any(1))[0].min()), vmax=int(np.nonzero(body.any(1))[0].max()))
print('ball', info['ball'])
cv2.polylines(dbg, [pts.round().astype(np.int32)], True, (255, 0, 255), 1)
np.savez_compressed(V.ME + 'out/outlines.npz', **out); json.dump(info, open(V.ME + 'out/outlines.json', 'w'), indent=1)
for k in out:
    if k.endswith('_prot'): dbg[out[k]] = (dbg[out[k]] * .4 + np.array([0, 200, 255]) * .6).astype(np.uint8)
cv2.imwrite(V.ME + 'out/outlines.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
