# quick look: shaded dense sculpt next to the drawings with outline overlap.  usage: preview.py blade|compass
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, proj as PJ
from scipy import ndimage as ndi
def shade(n, vw, base):
    if FLAT: return base.astype(np.uint8)
    d = np.clip((n @ PJ.vdir(vw)), 0, 1) * .55 + .45; return np.clip(base * d[:, None], 0, 255).astype(np.uint8)
def render(P, N, C, vw, shape):
    u, v, d = PJ.project(P, vw); zb = PJ.zbuf(u, v, d, shape, 2); img = np.zeros(shape + (3,), np.uint8); img[:] = (227, 191, 149)
    o = np.argsort(d); col = shade(N, vw, C.astype(np.float32))
    for dx in range(2):
        for dy in range(2):
            ui = np.round(u[o] + dx - .5).astype(int); vi = np.round(v[o] + dy - .5).astype(int); ok = (ui >= 0) & (ui < shape[1]) & (vi >= 0) & (vi < shape[0])
            img[vi[ok], ui[ok]] = col[o][ok]
    return img
FLAT = False
if __name__ == '__main__':
    what = sys.argv[1]; FLAT = len(sys.argv) > 2
    if what == 'blade':
        import paint_blade as PB
        G = PB.load(); P = np.concatenate([g['v'] for g in G.values()]); N = np.concatenate([g['n'] for g in G.values()])
        C = np.concatenate([np.tile(np.array(PB.TINT[k], np.float32), (len(g['v']), 1)) for k, g in G.items()])
        painted = len(sys.argv) > 2
        if painted: d = np.load(V.D + 'out/blade_painted.npz'); C = np.concatenate([d[k + '_col'] for k in G]).astype(np.float32)
        rgb, fg, _ = V.blade_sheet(); shape = fg.shape; views = PB.base_views(json.load(open(V.D + 'out/blade_fit.json')) if os.path.exists(V.D + 'out/blade_fit.json') else None)
        row_m = []; row_a = []
        for nm in ('front', 'q', 'side'):
            vw = views[nm]; img = render(P, N, C, vw, shape); s = PJ.sil(P, vw, shape); x0, x1 = V.B_VIEW_X[nm]; ref = V.view_mask(fg, x0, x1)
            e = ref & ~ndi.binary_erosion(ref); img[e] = (255, 0, 0); print(nm, 'IoU %.3f' % PJ.iou(s, ref))
            row_m.append(img[90:830, x0:x1]); row_a.append(rgb[90:830, x0:x1])
        out = np.vstack([np.hstack(row_m), np.hstack(row_a)])
        cv2.imwrite(V.D + ('out/prev_blade_p.png' if painted else 'out/prev_blade.png'), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    if what == 'compass':
        import paint_compass as PC
        G = PC.load(); fits = json.load(open(V.D + 'out/compass_fit.json'))['a']; rgb, fg, _ = V.compass_sheet('a'); shape = fg.shape
        d = np.load(V.D + 'out/compass_painted.npz') if FLAT else None
        rows_m = []; rows_a = []
        for name, xr in (('open', PC.OPEN_X), ('closed', PC.CLOSED_X)):
            th = fits['open']['theta'] if name == 'open' else 0.; Pp = PC.pose(G, th)
            P = np.concatenate([Pp[n][0] for n in PC.PIECES]); N = np.concatenate([Pp[n][1] for n in PC.PIECES])
            C = np.concatenate([d[n + '_col'] for n in PC.PIECES]).astype(np.float32) if FLAT else np.tile(np.array((230, 170, 60), np.float32), (len(P), 1))
            vw = PC.view(fits[name]); img = render(P, N, C, vw, shape); ref = V.view_mask(fg, *xr); e = ref & ~ndi.binary_erosion(ref); img[e] = (255, 0, 0)
            rows_m.append(img[:, xr[0]:xr[1]]); rows_a.append(rgb[:, xr[0]:xr[1]])
        cv2.imwrite(V.D + 'out/prev_compass.png', cv2.cvtColor(np.vstack([np.hstack(rows_m), np.hstack(rows_a)])[::2, ::2], cv2.COLOR_RGB2BGR))
