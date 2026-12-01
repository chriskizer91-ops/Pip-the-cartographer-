# quick look: the game shapes (flat shaded) over each drawing at its fitted camera -> out/low_<obj>.png
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, fit as FT
ME = V.ME; L = np.load(ME + 'out/low_exact.npz'); cams = json.load(open(ME + 'out/cams.json')); rgb = V.masks()[0]
for obj, pre in (('fence', 'f_'), ('sign', 's_'), ('mush', 'm_'), ('torch', 't_'), ('mill', 'w_')):
    parts = [(L[k], L[k[:-2] + '_f']) for k in L.files if k.startswith(pre) and k.endswith('_v')]
    rng = np.random.default_rng(1); cols = [tuple(rng.integers(60, 255, 3)) for _ in parts]
    img = FT.shade(parts, V.make_proj(cams[obj]), V.REG[obj], (rgb * .5 + 100).astype(np.uint8), cols)
    img = np.hstack([img, rgb[V.REG[obj][1]:V.REG[obj][3], V.REG[obj][0]:V.REG[obj][2]]]); img = cv2.resize(img, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(ME + 'out/low_%s.png' % obj, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
