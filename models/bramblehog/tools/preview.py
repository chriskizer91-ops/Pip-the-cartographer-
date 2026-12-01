# quick look: the dense sculpt flat-coloured by part kind, at the sheet's five angles (+ the ball), above the art
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G, render as R
d = np.load(V.ME + 'out/dense.npz'); rig = json.load(open(V.ME + 'out/rig.json'))
pal = {'coat': (60, 120, 40), 'thorn': (235, 200, 160), 'leaf': (170, 220, 30), 'snout': (250, 140, 120), 'fist': (80, 40, 25), 'foot': (70, 35, 20), 'ball': (60, 120, 40)}
key = sys.argv[1] if len(sys.argv) > 1 else 'dense'
col_from = None
if key == 'painted': P = np.load(V.ME + 'out/dense_painted.npz')
def gather(grp):
    vs, cs = [], []
    for n, g in rig['parts'].items():
        if (g == 'ball') != (grp == 'ball'): continue
        v = d[n + '_v']; nn = d[n + '_n']
        if key == 'painted': c = P[n + '_col']
        else: c = R.shade(nn, 0, pal[rig['sub'][d[n + '_s'][0]]])
        vs.append(v); cs.append(c)
    return np.concatenate(vs), np.concatenate(cs)
rgb = V.sheet()[0]; bv, bc = gather('body'); lv, lc = gather('ball')
tiles = []; refs = []
for vw, (vv, cc) in [(G.ALLV[k], (bv, bc)) for k in ('front', 'q1', 'side', 'q3', 'back')] + [(G.ALLV['ball'], (lv, lc))]:
    u, v, dep = G.project(vv, vw); o = np.argsort(dep); img = np.zeros_like(rgb); img[:] = (227, 184, 140)
    for dx in range(2):
        for dy in range(2):
            ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= 0) & (ui < rgb.shape[1]) & (vi >= 0) & (vi < rgb.shape[0]); img[vi[ok], ui[ok]] = cc[o][ok]
    cx, cy = int(vw['cx']), int(vw['cv'] - (.75 if vw['name'] != 'ball' else 0) * V.S * vw['k']) if vw['name'] != 'ball' else int(vw['cv'])
    if vw['name'] != 'ball': cy = 245
    tiles.append(img[cy - 190:cy + 190, cx - 175:cx + 175]); refs.append(rgb[cy - 190:cy + 190, cx - 175:cx + 175])
out = np.vstack([np.hstack(tiles), np.hstack(refs)])
cv2.imwrite(V.ME + 'out/preview_%s.png' % key, cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
