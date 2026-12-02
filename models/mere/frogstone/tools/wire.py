# debug: every game-shape triangle edge (front-facing only) drawn over the drawing -> dbg/wire.png
import numpy as np, cv2, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
P = S.P0 if len(sys.argv) < 2 else S.unjson(json.load(open(sys.argv[1])))
rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; Z = 3
img = cv2.resize(rgb[y0:y1, x0:x1], None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
proj = V.make_proj(S.cam_of(P)); cols = {'torso': (0, 255, 255), 'head': (255, 255, 0), 'eye': (255, 0, 0), 'leg': (0, 0, 255), 'foot': (255, 128, 0), 'rock': (255, 255, 255), 'leaf': (0, 0, 0), 'flower': (128, 0, 128)}
for k, (v, f) in S.build(P).items():
    u, vv, _ = proj(v); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i, t in enumerate(f):
        if n[i] @ proj.D < 0 and k not in ('leaf', 'flower'): continue
        pts = np.stack([(u[t] - x0) * Z, (vv[t] - y0) * Z], 1).astype(np.int32)
        cv2.polylines(img, [pts], True, cols[k], 1)
cv2.imwrite(V.ME + 'dbg/wire.png', cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
