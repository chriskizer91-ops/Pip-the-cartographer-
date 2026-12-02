# Fit each drawn view's camera (orthographic) to the game shapes by outline overlap (IoU): front (row 4 left), edge (row 4 middle)
# and back (row 4 right). Camera: a = turn about the model's y axis (0 = front, + = camera toward +x), b = pitch (camera above),
# g = roll, s = px per metre, (u0, v0) = where the grip (collar centre) lands on the sheet.
# The feather's depth (ridge thickness T, bend BEND, the two vanes' edge sweep CURL_L / CURL_R) cannot be read from the front or the
# back, so it is picked on a small grid by the edge view's overlap: prints the grid, writes out/shape.json.
# Output: out/fit.json, dbg/fit_<view>.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2, importlib
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V
F32 = np.float32; ME = V.ME
def cam_vectors(a, b, g):
    D1 = np.array([np.sin(a), 0, np.cos(a)]); R1 = np.array([np.cos(a), 0, -np.sin(a)]); U1 = np.array([0, 1., 0])
    D = np.cos(b) * D1 + np.sin(b) * U1; U = np.cos(b) * U1 - np.sin(b) * D1; R = R1
    R, U = np.cos(g) * R + np.sin(g) * U, np.cos(g) * U - np.sin(g) * R
    return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['a'], c['b'], c['g'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.R = R; proj.U = U; proj.cam = c; return proj
def raster(parts, proj, reg):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
KEYS = ['a', 'b', 'g', 's', 'u0', 'v0']
def starts(k, S):
    s = 1 / S.K
    if k == 'f': return [[0, .02, 0, s, S.CX, S.CY]]
    if k == 'b': return [[np.pi + a, .02, 0, s, 854., S.CY] for a in (-.15, 0, .15)]
    return [[a, .05, 0, s, 524., S.CY] for a in (-1.3, -.9, .9, 1.3)]
def fit_view(k, parts, ref, S, iters=2, fev=400):
    reg = V.REG[k]; r = ref[reg[1]:reg[3], reg[0]:reg[2]]
    def L(x):
        c = dict(zip(KEYS, x)); return 1 - iou(raster(parts, make_proj(c), reg), r)
    best = None
    for x0 in starts(k, S):
        x0 = np.array(x0, np.float64); sc = np.array([.1, .05, .03, 20, 3, 3])
        for it in range(iters):
            init = np.vstack([x0] + [x0 + np.eye(6)[i] * sc[i] for i in range(6)])
            res = minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-4, fatol=1e-5)); x0 = res.x; sc = sc * .4
        if best is None or res.fun < best[1]: best = (x0, res.fun)
    return dict(zip(KEYS, map(float, best[0]))), 1 - best[1]
def overlay(parts, proj, ref, rgb, reg):
    x0, y0, x1, y1 = reg; img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); m = raster(parts, proj, reg); rr = ref[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(rr)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
SH = ('QL_T', 'QL_BEND', 'QL_CL', 'QL_CR')
def load_shapes(t, bend, cl, cr):
    for k, v in zip(SH, (t, bend, cl, cr)): os.environ[k] = str(v)
    import shapes as S; S = importlib.reload(S); return S
def main():
    rgb, fg, _ = V.sheet()
    if os.environ.get('QL_GRID', '1') == '1':
        res = []
        for t in (3., 6.):
            for bend in (-24., 0., 24.):
                for cl in (-.6, -.3, 0., .3, .6):
                    for cr in (-.6, -.3, 0., .3, .6):
                        S = load_shapes(t, bend, cl, cr); p = S.parts(); c, sc = fit_view('e', list(p.values()), fg['e'], S, iters=1, fev=160)
                        res.append((sc, t, bend, cl, cr)); print('grid T %3.0f bend %5.1f curl L %4.1f R %4.1f  edge IoU %.3f  turn %.0f' % (t, bend, cl, cr, sc, np.degrees(c['a'])), flush=True)
        sc, t, bend, cl, cr = max(res); json.dump({'T': t, 'BEND': bend, 'CURL_L': cl, 'CURL_R': cr, 'edge_grid_iou': sc}, open(ME + 'out/shape.json', 'w'))
    sh = json.load(open(ME + 'out/shape.json')); S = load_shapes(sh['T'], sh['BEND'], sh['CURL_L'], sh['CURL_R']); p = S.parts(); parts = list(p.values()); out = {}
    print('shape', sh)
    for k in ('f', 'e', 'b'):
        c, sc = fit_view(k, parts, fg[k], S); out[k] = dict(cam=c, iou=sc)
        print(k, 'IoU %.3f' % sc, {kk: round(v, 3) for kk, v in c.items()}, 'turn %.1f deg pitch %.1f roll %.1f' % tuple(np.degrees([c['a'], c['b'], c['g']])), flush=True)
        cv2.imwrite(ME + f'dbg/fit_{k}.png', cv2.cvtColor(overlay(parts, make_proj(c), fg[k], rgb, V.REG[k]), cv2.COLOR_RGB2BGR))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
if __name__ == '__main__': main()
