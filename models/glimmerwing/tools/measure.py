# Measure the fluffball body outline: half-width per height from the spread view (the body is fully in front of the wings there),
# checked against the folded front view above the wings; front edge per height from the side view. The jagged fur tips are kept
# separately (they become explicit fur shards). Antennae are cut off by their saturated gold. Output: out/profiles.json, out/outlines.png
import numpy as np, cv2, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V
rgb, fg, bg, C = V.sheet(); H, S, Vv = V.hsv(rgb)
ant = fg & (S > .6) & (Vv > .84) & (H > 26) & ~C['wing']           # antenna leaflets (saturated gold)
ant = ndi.binary_opening(ant, iterations=1)
body = fg & ~C['wing'] & ~ndi.binary_dilation(ant, iterations=1)
def runs(view, cx, v0, v1, step_dir):
    """per row v: extent of the body run containing column cx (walk outward until a non-body pixel)"""
    out = []
    for v in range(v0, v1):
        row = body[v]; a = b = int(cx)
        if not row[a]: out.append((v, None, None)); continue
        while a > 0 and (row[a - 1] or row[a - 2]): a -= 1
        while b < row.size - 1 and (row[b + 1] or row[b + 2]): b += 1
        out.append((v, a, b))
    return out
def envelope(y, w, win=31, q=35):
    """smooth inner body width: rolling percentile, then a light blur"""
    w = np.asarray(w, float); n = len(w); base = np.array([np.percentile(w[max(0, i - win // 2):i + win // 2 + 1], q) for i in range(n)])
    return ndi.gaussian_filter1d(base, 4, mode='nearest')
out = {}; dbg = rgb.copy()
# ---- spread view: rows from the head top to the body bottom (centre column), mirror-averaged half width
ext = runs('spread', V.P_CX, 560, 952, 0)
ys, hw, cxs = [], [], []
for v, a, b in ext:
    if a is None: continue
    ys.append((V.P_G - v) / V.SP); hw.append(((b - a) / 2) / V.SP); cxs.append(((a + b) / 2 - V.P_CX) / V.SP)
    dbg[v, a] = dbg[v, b] = (255, 0, 255)
ys = np.array(ys); hw = np.array(hw); base = envelope(ys, hw)
out['front'] = dict(y=ys[::-1].tolist(), raw=hw[::-1].tolist(), xw=base[::-1].tolist(), cx=float(np.median(cxs)))
# ---- folded front view, for comparison only (wings hide its sides below the eyes)
ext = runs('front', V.F_CX, 100, 437, 0); fy, fw = [], []
for v, a, b in ext:
    if a is None: continue
    fy.append((V.F_G - v) / V.SF); fw.append(((b - a) / 2) / V.SF); dbg[v, a] = dbg[v, b] = (0, 255, 255)
out['front_fold'] = dict(y=fy[::-1], raw=fw[::-1])
# ---- side view: front edge per row (walk left from u=960, inside the head/chest), back edge only where the wing does not hide it
ys2, zf, zb = [], [], []
for v in range(120, 432):
    row = body[v]; a = 960
    if not row[a]: continue
    while a > 0 and (row[a - 1] or row[a - 2]): a -= 1
    b = 960
    while b < row.size - 1 and (row[b + 1] or row[b + 2]): b += 1
    wing_next = C['wing'][v, min(b + 3, row.size - 1)]
    ys2.append((V.S_G - v) / V.SS); zf.append((V.S_CZ - a) / V.SS); zb.append(np.nan if wing_next else (V.S_CZ - b) / V.SS)
    dbg[v, a] = (255, 0, 255)
    if not wing_next: dbg[v, b] = (255, 255, 0)
ys2 = np.array(ys2); zf = np.array(zf)
out['side'] = dict(y=ys2[::-1].tolist(), raw=zf[::-1].tolist(), zf=envelope(ys2, zf)[::-1].tolist(), zb_seen=[None if np.isnan(x) else float(x) for x in zb[::-1]])
json.dump(out, open(V.ME + 'out/profiles.json', 'w'))
cv2.imwrite(V.ME + 'out/outlines.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
# report: spread-view width vs folded-front-view width at the same heights (above the wings)
f = out['front']; ff = out['front_fold']
for y in (1.2, 1.1, 1.0, .9, .8):
    print('y %.2f  half-width spread %.3f  folded front %.3f' % (y, np.interp(y, f['y'], f['raw']), np.interp(y, ff['y'], ff['raw'])))
print('spread: y %.3f..%.3f, max inner half-width %.3f, centre offset %.3f' % (min(f['y']), max(f['y']), max(f['xw']), f['cx']))
s = out['side']; seen = [(y, z) for y, z in zip(s['y'], s['zb_seen']) if z is not None]
print('side: y %.3f..%.3f, max front z %.3f; back edge seen at %d rows, e.g.' % (min(s['y']), max(s['y']), max(s['zf']), len(seen)), [(round(a, 2), round(b, 2)) for a, b in seen[::10]])
