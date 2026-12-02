# debug: the exact low solids' edges projected onto the sheet (front, side, back and the fitted 3/4 views) -> dbg/overlay.png
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); import views as V, paint as PT
L = np.load(V.D + 'out/low_exact.npz'); names = sorted(set(k[:-2] for k in L.files)); fits = json.load(open(V.D + 'out/fits.json'))
img = cv2.cvtColor(V.sheet()[0], cv2.COLOR_RGB2BGR).copy()
cols = [(0, 0, 255), (255, 0, 0), (0, 160, 0), (255, 0, 255), (0, 200, 255), (255, 255, 0)]
for vw in PT.make_views({'q1': fits['q1'], 'q3': fits['q3']}):
    if vw['m'] < 0: continue
    for i, n in enumerate(names):
        v = L[n + '_v']; f = L[n + '_f']; u, w, _ = PT.project(v, vw)
        for a, b, c in f:
            pts = np.array([(u[a], w[a]), (u[b], w[b]), (u[c], w[c])], np.int32); cv2.polylines(img, [pts], True, cols[i % len(cols)], 1)
cv2.imwrite(V.D + 'dbg/overlay.png', img)
