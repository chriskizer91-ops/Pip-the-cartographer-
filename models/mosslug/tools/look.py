# shaded dense sculpt at the five sheet angles above the art (quick shape check). usage: look.py out.png [painted]
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
painted = len(sys.argv) > 2
d = np.load(V.D + ('out/dense_painted.npz' if painted else 'out/dense.npz'))
names = sorted({k.rsplit('_', 1)[0] for k in d.files})
cols = {'shell': (150, 135, 115), 'body': (70, 170, 160), 'eyeR': (60, 150, 160), 'eyeL': (60, 150, 160)}
V_ = []; C_ = []
for n in names:
    v = d[n + '_v']; f = d[n + '_f']; V_.append(v)
    C_.append(d[n + '_col'] if painted else None)
allv = np.concatenate(V_)
fits = json.load(open(V.D + 'out/paint.json'))['fits'] if os.path.exists(V.D + 'out/paint.json') else None
yaws = [0, .79, np.pi / 2, -2.36, np.pi] if not fits else [0, fits['1'][0], np.pi / 2, fits['3'][0], fits['4'][0]]
refx = [V.FCX, 633, V.SCZ, 1545, 1963] if not fits else [V.FCX, fits['1'][1], V.SCZ, fits['3'][1], fits['4'][1]]
ims = []
for y in yaws:
    if painted: col = np.concatenate(C_)
    else: col = np.concatenate([R.shade(R.vnormals(d[n + '_v'], d[n + '_f']), y, cols[n]) for n in names])
    ims.append(R.splat(allv, col, y, ppu=V.S, size=(460, 440), center=(0, 1.2), k=3)[0])
rgb = np.pad(V.sheet('a')[0], ((0, 0), (300, 300), (0, 0)), mode='edge'); cy = int(V.GY - 1.2 * V.S)
ref = np.hstack([rgb[cy - 230:cy + 230, int(cx) + 80:int(cx) + 520] for cx in refx])
cv2.imwrite(sys.argv[1], cv2.cvtColor(np.vstack([np.hstack(ims), ref]), cv2.COLOR_RGB2BGR))
