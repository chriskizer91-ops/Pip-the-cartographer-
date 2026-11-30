# outline check: the sheet with the dense model's outline per view (cyan), art-only pixels tinted red, model-only magenta -> out/sil.png
import numpy as np, cv2, sys, os, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, paint as PT
d = np.load(V.D + 'out/dense.npz'); allv = np.concatenate([d[n + '_v'] for n in PT.PIECES])
fits = json.load(open(V.D + 'out/fits.json')); views = PT.make_views(fits)
rgb, fg, _ = V.sheet('a'); vis = rgb.copy(); res = {}
for nm, i in (('front', 0), ('q1', 1), ('side', 2), ('q3', 3), ('back', 4)):
    vw = [x for x in views if x['name'] == nm][0]; m = PT.sil(allv, vw, fg.shape); ref = PT.ref_mask(fg, i)
    x0, x1 = V.VIEW_X[i]; m[:, :x0] = False; m[:, x1:] = False
    res[nm] = round(PT.iou(m, ref), 3)
    a = ref & ~m; b = m & ~ref
    vis[a] = (vis[a] * .4 + np.array([255, 0, 0]) * .6).astype(np.uint8); vis[b] = (vis[b] * .4 + np.array([255, 0, 255]) * .6).astype(np.uint8)
    e = m & ~ndi.binary_erosion(m); vis[e] = (0, 255, 255)
print(res)
big = cv2.resize(vis[150:735], None, fx=1.0, fy=1.0)
cv2.imwrite(V.D + 'out/sil.png', cv2.cvtColor(big, cv2.COLOR_RGB2BGR))
