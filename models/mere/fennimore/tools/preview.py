# shaded preview of the dense sculpt at the five drawing angles (3/4 views at the fitted or default angles), the drawing's outline (red)
# on top, and the outline overlap per view -> out/preview.png
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); import views as V, render as R
from scipy import ndimage as ndi
d = np.load(V.D + 'out/dense.npz'); names = sorted(set(k[:-2] for k in d.files))
V_ = np.concatenate([d[n + '_v'] for n in names]); N_ = np.concatenate([d[n + '_n'] for n in names])
rgb, fg, _ = V.sheet(); out = []
fits = json.load(open(V.D + 'out/fits.json')) if os.path.exists(V.D + 'out/fits.json') else {'q1': [.6, 700], 'q3': [2.45, 1510]}
VWS = [(0, V.FCX, 0), (fits['q1'][0], fits['q1'][1], 1), (np.pi / 2, V.SCZ, 2), (fits['q3'][0], fits['q3'][1], 3), (np.pi, V.BCX, 4)]
Wd, Hh, cy = 440, 560, 360; ious = []
for yaw, cx, i in VWS:
    C = R.shade(N_, yaw, (225, 160, 110))
    img, dep = R.splat(V_, C, yaw, ppu=V.S, size=(Hh, Wd), center=(0, (V.GY - cy) / V.S), k=2)
    sil = ndi.binary_fill_holes(ndi.binary_closing(dep > -1e8, iterations=2))
    x0 = int(round(cx - Wd / 2)); y0 = cy - Hh // 2; ref = np.zeros((Hh, Wd), bool)
    a0, a1 = V.VIEW_X[i]; sub = np.zeros_like(fg); sub[:, a0:a1] = fg[:, a0:a1]
    ref[:] = sub[y0:y0 + Hh, x0:x0 + Wd]
    e = ref & ~ndi.binary_erosion(ref); img[e] = (255, 0, 0)
    iou = (sil & ref).sum() / max(1, (sil | ref).sum()); ious.append(round(float(iou), 3))
    cv2.putText(img, '%.3f' % iou, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 0, 0), 2)
    out.append(img)
print('IoU front q1 side q3 back', ious)
cv2.imwrite(V.D + 'out/preview.png', cv2.cvtColor(np.hstack(out), cv2.COLOR_RGB2BGR))
