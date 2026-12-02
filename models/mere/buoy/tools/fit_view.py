# quick look: the game shapes' outline over the drawing (cyan = model, red = drawing) + IoU -> dbg/fit.png; dbg/views3d.png
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
def raster(parts, proj, reg=V.REG):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for p in parts:
        v, f = p[0], p[1]; u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1)
        for t in np.round(P[f] * 4).astype(np.int32): cv2.fillConvexPoly(m, t, 1, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def overlay(m, ref, rgb, Z=3):
    x0, y0, x1, y1 = V.REG; img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); return cv2.resize(img, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
def views3d(parts, name='dbg/views3d.png'):
    out = []
    for th, ph in ((0.6, .3), (np.pi / 2, .26), (np.pi, .26), (-np.pi / 2, .26), (2.4, .5), (0.6, 1.5)):
        cam = dict(th=th, ph=ph, s=120., u0=200., v0=300.); proj = V.make_proj(cam); img = np.full((380, 400, 3), 235, np.uint8); tris = []
        for k, p in parts.items():
            v, f = p[0], p[1]; u, vv, d = proj(v)
            n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            col = {'float': (220, 90, 60), 'bell': (230, 180, 40), 'clapper': (230, 180, 40), 'hanger': (230, 180, 40)}.get(k, (150, 140, 120))
            for i, t in enumerate(f):
                if n[i] @ proj.D < 0: continue
                tris.append((d[t].mean(), np.stack([u[t], vv[t]], 1), col, abs(n[i] @ np.array([.3, .8, .5]))))
        for _, P, col, sh in sorted(tris, key=lambda x: x[0]):
            cv2.fillConvexPoly(img, np.round(P * 4).astype(np.int32), tuple(int(c * (.5 + .5 * sh)) for c in col), shift=2)
        out.append(img)
    cv2.imwrite(V.ME + name, cv2.cvtColor(np.hstack(out), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]
    P = S.P0
    if len(sys.argv) > 1: P = S.unjson(json.load(open(sys.argv[1])))
    p = S.build(P); proj = V.make_proj(S.cam_of(P)); m = raster(p.values(), proj)
    print('IoU %.3f' % iou(m, ref), 'tris', {k: len(x[1]) for k, x in p.items()}, sum(len(x[1]) for x in p.values()))
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR)); views3d(p)
