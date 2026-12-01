# quick look at the dense sculpt: shaded splats at the five sheet angles over the reference (same scale). usage: preview.py out.png [painted]
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
out = sys.argv[1]; painted = len(sys.argv) > 2
d = np.load(V.D + ('out/dense_painted.npz' if painted else 'out/dense.npz'))
names = sorted({k.rsplit('_', 1)[0] for k in d.files if k.endswith('_v')})
fits = json.load(open(V.D + 'out/fits.json')) if os.path.exists(V.D + 'out/fits.json') else {'q1': [.6, 555.], 'q3': [2.4, 1238.]}
allv = np.concatenate([d[n + '_v'][::1] for n in names])
if painted: allc = np.concatenate([d[n + '_col'] for n in names])
else:
    rng = np.random.default_rng(1); allc = []
    for n in names:
        base = rng.integers(90, 240, 3); allc.append(R.shade(d[n + '_n'], 0, base))
    allc = np.concatenate(allc)
alln = np.concatenate([d[n + '_n'] for n in names])
YAWS = [0, fits['q1'][0], np.pi / 2, fits['q3'][0], np.pi]; CX = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
rgb = V.sheet('a')[0]; rows = []; ims = []; refs = []
cy = 1.8; Hh, Ww = 600, 360
for yaw, cx in zip(YAWS, CX):
    col = allc if painted else R.shade(alln, yaw, (200, 170, 140))
    im, dep = R.splat(allv, col, yaw, ppu=V.S, size=(Hh, Ww), center=(0, cy), k=2)
    ims.append(im)
    v0 = int(V.GY - cy * V.S - Hh / 2); u0 = int(cx - Ww / 2)
    pad = np.pad(rgb, ((300, 300), (300, 300), (0, 0)), mode='edge')
    refs.append(pad[v0 + 300:v0 + 300 + Hh, u0 + 300:u0 + 300 + Ww])
cv2.imwrite(out, cv2.cvtColor(np.vstack([np.hstack(ims), np.hstack(refs)]), cv2.COLOR_RGB2BGR))
