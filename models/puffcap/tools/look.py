# quick shaded turnaround of the dense sculpt (before paint), above the art
import numpy as np, cv2, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import pv as V, render as R
d = np.load(V.D + 'out/dense.npz'); names = sorted({k[:-2] for k in d.files}) if len(sys.argv) < 3 else sys.argv[2].split(',')
v = np.concatenate([d[n + '_v'] for n in names]); f = []; o = 0
for n in names: f.append(d[n + '_f'] + o); o += len(d[n + '_v'])
f = np.concatenate(f); nr = R.vnormals(v, f)
ims = []
for i, yaw in enumerate([0, .6, np.pi / 2, 2.5, np.pi]):
    c = R.shade(nr, yaw, base=(230, 200, 170)); im, _ = R.splat(v, c, yaw, ppu=V.S, size=(470, 430), center=(0, .8), k=2); ims.append(im)
row = np.hstack(ims); rgb = V.sheet('a')[0]
ref = np.hstack([rgb[170:640, max(0, int(cx) - 215):int(cx) + 215] for cx in [(a + b) / 2 for a, b in V.VIEW_X]])
ref = cv2.resize(ref, (row.shape[1], row.shape[0]))
cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else V.D + 'out/look.png', cv2.cvtColor(np.vstack([row, ref]), cv2.COLOR_RGB2BGR))
