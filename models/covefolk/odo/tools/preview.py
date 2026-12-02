# shaded preview of the dense sculpt at the front / side / back drawing angles, the drawing's outline (red) on top -> out/preview.png
import numpy as np, cv2, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import views as V, render as R
from scipy import ndimage as ndi
d = np.load(V.D + 'out/dense.npz'); names = sorted(set(k[:-2] for k in d.files))
cols = {}; rng = np.random.default_rng(1)
allv = []; allc = []
for n in names:
    v = d[n + '_v']; nr = d[n + '_n']; base = rng.integers(90, 240, 3)
    allv.append(v); allc.append(np.c_[v, nr])
rgb, fg, _ = V.sheet(); out = []
for yaw, cx, i in ((0, V.FCX, 0), (np.pi / 2, V.SCZ, 2), (np.pi, V.BCX, 4)):
    ims = []
    for n in names:
        pass
    V_ = np.concatenate(allv); N_ = np.concatenate([d[n + '_n'] for n in names])
    C = R.shade(N_, yaw, (225, 160, 110))
    W = 440; img, dep = R.splat(V_, C, yaw, ppu=V.S, size=(640, W), center=(0, (V.GY - 330) / V.S), k=2)
    # the drawing's outline at the same place
    x0 = int(cx - W / 2); y0 = int(330 - 320); sub = fg[y0:y0 + 640, x0:x0 + W]; e = sub & ~ndi.binary_erosion(sub)
    img[:sub.shape[0], :sub.shape[1]][e] = (255, 0, 0)
    out.append(img)
cv2.imwrite(V.D + 'out/preview.png', cv2.cvtColor(np.hstack(out), cv2.COLOR_RGB2BGR))
