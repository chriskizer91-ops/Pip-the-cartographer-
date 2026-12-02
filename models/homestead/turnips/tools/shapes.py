# Faceted game shapes of the turnip patch (K3 farm kit, top row fourth): a square stone border (one ring: outer walls, a flat top, inner
# walls down to the soil; the separate bricks are painted, not modelled), a flat soil bed a little below the border top, six turnips in
# two rows of three (each a five-sided double cone: a low cone on top under the leaves, a pointed cone below sunk a little into the soil,
# one corner to the front as drawn) and five leaves per turnip (each a two-faced folded blade: centre, two inner, two outer).
#   border 24 + soil 2 + turnips 6 x 10 + leaves 6 x 5 x 2 = 146 triangles
# Model frame: base at y = 0, the bed centred on x = z = 0, facing +z, 1 unit = 1 m. The bed is the card's 2 x 2 m (the drawing fits a
# square bed as well as a deeper one, see camfit.py). Turnips and leaf tips are placed from measured sheet pixels through the drawing's
# camera (out/cam0.json): Pz(u, v, z) / Py(u, v, y) is the point at depth z / height y seen at sheet pixel (u, v).
import numpy as np, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import geo as G, views as V
F32 = np.float32
W = 2.0; T = .14                     # bed width (= depth) and border thickness (front top face 13 px, side columns 21 px)
SOIL_DROP = .06                      # soil this far below the border top
TR = .17; T_TOP = .27; T_EQ = .15; T_SINK = .03     # turnip: ring radius, apex / ring height above the soil, bottom tip below it
STEMS = [(1217, 248), (1313, 248), (1408, 248), (1218, 163), (1313, 163), (1408, 163)]    # sheet px of each turnip's top (front row, back row)
# leaves: (picture offset of the tip from the stem in px, depth offset of the tip in m, half width in m)
LEAVES = [((-46, -42), .06, .085), ((-23, -60), -.10, .07), ((0, -62), -.03, .065), ((23, -60), -.10, .07), ((46, -42), .06, .085)]
def load_cam(): c = json.load(open(V.ME + 'out/cam0.json')); return c['cam'], c['hb']
def Pz(cam, u, v, z): return V.pic_on_plane(cam, u, v, (0, 0, 1), z)
def Py(cam, u, v, y): return V.pic_on_plane(cam, u, v, (0, 1, 0), y)
def orient_to(v, f, dirs):
    """flip faces so each normal points along its wanted direction (one per face)"""
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = (n * np.asarray(dirs)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def rect(h, y): return np.array([(-h, y, -h), (h, y, -h), (h, y, h), (-h, y, h)], np.float64)
def border(hb, ys):
    a, b = W / 2, W / 2 - T
    V_ = np.vstack([rect(a, 0), rect(a, hb), rect(b, hb), rect(b, ys)])
    F = G.band(0, 4, 4) + G.band(4, 8, 4) + G.band(8, 12, 4); F = np.array(F)
    c = V_[F].mean(1); out = c * [1, 0, 1]; out /= np.linalg.norm(out, axis=1, keepdims=True)
    # side of each face: outer walls point out, top points up, inner walls point in
    d = np.zeros_like(c); d[:8] = out[:8]; d[8:16] = (0, 1, 0); d[16:] = -out[16:]
    # wall normals are along x or z only: snap the direction to the face's own axis
    return orient_to(V_, F, d)
def soil(ys):
    b = W / 2 - T; V_ = rect(b, ys); return orient_to(V_, [(0, 1, 2), (0, 2, 3)], [(0, 1, 0)] * 2)
def turnip(c, r=TR):
    """five-sided double cone: apex (c + T_TOP), ring at T_EQ, bottom tip; c = the point on the soil under the apex"""
    a = 2 * np.pi * np.arange(5) / 5; x, y, z = c
    ring = np.stack([x + r * np.sin(a), np.full(5, y + T_EQ), z + r * np.cos(a)], 1)
    V_ = np.vstack([ring, (x, y + T_TOP, z), (x, y - T_SINK, z)])
    F = [(5, k, (k + 1) % 5) for k in range(5)] + [(6, k, (k + 1) % 5) for k in range(5)]
    return G.orient_out(V_, F, (x, y + T_EQ, z))
def leaf(base, tip, hw, D):
    """a folded blade: base, left, tip, right; the two halves meet at a raised midrib"""
    A = tip - base; L = np.linalg.norm(A); a = A / L
    rad = A * [1, 0, 1]; cf = np.cross(a, D); cf /= np.linalg.norm(cf)
    if np.linalg.norm(rad) > .05 * L:
        t = np.cross((0, 1, 0), rad); t /= np.linalg.norm(t); t *= np.sign(t @ cf) or 1; w = cf + .5 * t
    else: w = cf
    w -= a * (w @ a); w /= np.linalg.norm(w); n = np.cross(w, a); n *= np.sign(n @ D) or 1   # blade normal toward the drawing's eye
    m = base + A * .52 - n * .025
    V_ = np.array([base, m - w * hw, tip, m + w * hw]); F = [(0, 1, 2), (0, 2, 3)]
    return orient_to(V_, F, [n, n])
def parts(cam=None):
    if cam is None: cam, hb = load_cam()
    else: hb = load_cam()[1]
    ys = hb - SOIL_DROP; R, U, D = V.cam_vectors(cam['th'], cam['ph']); out = {}
    out['border'] = border(hb, ys); out['soil'] = soil(ys)
    tn, lv, centres = [], [], []
    for u, v in STEMS:
        apex = Py(cam, u, v, ys + T_TOP); c = apex - (0, T_TOP, 0); centres.append(c); tn.append(turnip(c))
        base = apex + (0, .01, 0)
        for (du, dv), dz, hw in LEAVES:
            tip = Pz(cam, u + du, v + dv, apex[2] + dz); bb = base + (tip - base) * [1, 0, 1] * .06
            lv.append(leaf(bb, tip, hw, D))
    out['turnip'] = G.merge(tn); out['leaves'] = G.merge(lv); out['_centres'] = np.array(centres)
    return out
STILL = ('border', 'soil', 'turnip')
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
