# Rectified views of the drawing through the fitted camera (for measuring): the front face plane x = +W/2 as an elevation (z, y),
# and the deck top (x, z) on the deck curve. 40 px per metre, grid every 0.5 m.  -> dbg/rect_front.png, dbg/rect_deck.png
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; PX = 40
st = json.load(open(ME + 'out/params.json')); q = dict(S.Q0); q.update(st['q']); c = st['cam']; cam = dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4])
P = V.make_proj(cam); rgb, fg, g = V.sheet()
def samp(pts):
    u, v, _ = P(pts); ui = np.clip(np.round(u).astype(int), 0, rgb.shape[1] - 1); vi = np.clip(np.round(v).astype(int), 0, rgb.shape[0] - 1)
    return rgb[vi, ui]
def grid(img, xs, ys, flipy=True):
    for i, x in enumerate(xs):
        if abs(x * 2 - round(x * 2)) < 1e-6: pass
    return img
x = float(sys.argv[1]) if len(sys.argv) > 1 else q['W'] / 2
zz = np.arange(4.5, -4.5, -1 / PX); yy = np.arange(3.2, -.6, -1 / PX)
Z, Y = np.meshgrid(zz, yy); pts = np.stack([np.full(Z.size, x), Y.ravel(), Z.ravel()], 1); img = samp(pts).reshape(Z.shape + (3,)).copy()
for k, z in enumerate(zz):
    if abs(z * 2 - round(z * 2)) < .5 / PX: img[:, k] = (255, 255, 255) if abs(z - round(z)) < .5 / PX else (180, 180, 180)
for k, y in enumerate(yy):
    if abs(y * 2 - round(y * 2)) < .5 / PX: img[k, :] = (255, 255, 255) if abs(y - round(y)) < .5 / PX else (180, 180, 180)
cv2.imwrite(ME + 'dbg/rect_front.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
xs = np.arange(-1.8, 1.8, 1 / PX); X, Z = np.meshgrid(xs, zz); Yd = S.deck_y(q, Z)
pts = np.stack([X.ravel(), Yd.ravel(), Z.ravel()], 1); img = samp(pts).reshape(X.shape + (3,)).copy()
cv2.imwrite(ME + 'dbg/rect_deck.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
print('front elevation: z from 4.5 (left of picture) to -4.5, y from 3.2 down to -0.6; white lines every metre, grey every half metre')
