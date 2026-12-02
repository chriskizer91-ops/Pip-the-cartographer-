# Paint the dense pondskater from the drawings.
#  body + legs: project every dense vertex into each drawing it faces (depth-tested), blend by |n.d|^4; the side and three-quarter
#    drawings see the skater's left side, so their mirror paints the right side. Each surface takes only its own colours, from at least
#    2 px inside the drawn outline: the shell teal / lime from outside the drawn belly, the belly cream only from inside it, the legs teal.
#  eyes: painted in the eye's own frame from the drawn eye in each drawing (its measured centre and radius), so the yellow, the pupil
#    and the glint land on the ball whatever the small camera differences; the head covering part of a drawn eye is refused.
#  pads: every pad takes the same drawn pad: its top (teal centre, lime rim) from the top-down drawing's pads, its side band from the
#    side drawing's front pad, blended by how much the facet faces up.
#  Whatever no drawing shows is filled from the nearest painted vertex of the same surface.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; WEXP = 4
J = json.load(open(ME + 'out/fit_hand.json')); CAMS = J['cams']; RIG = json.load(open(ME + 'out/rig.json')); DZ = RIG['dz']
def load():
    d = np.load(ME + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], sub=d[n + '_sub'])
    return G
def kind(n):
    for k in ('body', 'eye', 'pad'):
        if n.startswith(k): return k
    return 'leg'
def zbuf(u, v, depth, shape, k=3):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, np.float32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def hsvv(c):
    h = cv2.cvtColor(c.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
MIR = np.array([-1, 1, 1], np.float32); SH = np.array([0, 0, DZ], np.float32)       # model frame -> the fit frame the cameras belong to
VIEWS = [('front', 'front', False, 1.), ('q', 'q', False, .8), ('side', 'side', False, 1.), ('top', 'top', False, 1.),
         ('qM', 'q', True, .7), ('sideM', 'side', True, .9)]
def guard(k, c, sub=None):
    H, S_, Vv = hsvv(c)
    teal = (H >= 100) & (H < 205) & (S_ > .25)
    lime = (H >= 62) & (H < 100) & (S_ > .4) & (Vv > .5)
    cream = (H < 62) & (S_ < .55) & (Vv > .42)
    if k == 'leg': return teal
    if k == 'pad': return teal | lime
    if k == 'eye':     # yellow ball (and its orange shading), dark brown pupil, white glint; nothing else
        return (((H >= 18) & (H < 62) & (S_ > .55) & (Vv > .5)) | ((Vv < .4) & ((H < 50) | (H > 300))) | ((S_ < .2) & (Vv > .85)))
    return np.where(sub == 1, cream, teal | lime)
EYE_AXIS = np.array([.62, .12, .78]); EYE_AXIS = EYE_AXIS / np.linalg.norm(EYE_AXIS)     # the skater's left eye looks out, a little up and mostly forward
# drawn eyes: (view, mirrored, (centre u, v, radius u, v, pupil u, v), weight); pupils measured as the dark pixels' centre in each eye
PUPIL = {'front': (472.0, 174.0), 'side': (236.6, 627.2), 'q': (1124.9, 177.1), 'top': (1068.1, 696.0), 'frontR': (370.1, 173.9), 'topR': (1067.2, 626.7)}
# the drawn eyes put their pupils in slightly different places on the ball (each is drawn looking at its own camera, and the head covers
# the front and top drawings' eyes in part), so blending them gives a smeared double pupil: the whole, uncovered near eye of the
# three-quarter drawing paints both eyes (mirrored for the right one); the back of the ball is filled from its own yellow
EYE_W = {'front': 0., 'q': 1., 'side': 0., 'top': 0.}
def eye_sources(sx):
    out = []
    for vn, e in V.EYES.items():
        if not EYE_W[vn]: continue
        if sx > 0: out.append((vn, False, e + PUPIL[vn], EYE_W[vn]))
        elif vn in V.EYES_R: out.append((vn, False, V.EYES_R[vn] + PUPIL[vn + 'R'], EYE_W[vn]))
        else: out.append((vn, True, e + PUPIL[vn], EYE_W[vn] * .9))
    return out
def rot_between(a, b):
    """rotation matrix turning unit vector a onto unit vector b"""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def paint(G):
    t = time.time(); rgb, fg, bg = V.sheet(); C = V.classes(rgb, fg)
    inner = ndi.binary_erosion(fg, iterations=2)
    belly = np.zeros(fg.shape, bool)
    for pts in V.BELLY.values(): belly |= V.poly(fg.shape, pts)
    belly_in = ndi.binary_erosion(belly, iterations=2) & inner
    eyes = ndi.binary_dilation(ndi.binary_fill_holes(ndi.binary_closing(C['yellow'] | C['dark'] | C['white'], iterations=2)), iterations=3)
    shell_ok = inner & ~ndi.binary_dilation(belly, iterations=2) & ~eyes
    img = V.bleed(rgb, fg, 2)
    names = list(G); allv = np.concatenate([G[n]['v'] for n in names]) + SH
    Z = {}
    for vn, ck, mir, pr in VIEWS:
        P = V.make_proj(CAMS[ck]); u, v, d = P(allv * MIR if mir else allv); Z[vn] = (zbuf(u, v, d, fg.shape), P)
    pads = V.top_pads(); rpad = float(np.mean([p[2] for p in pads])); PR, PDH = RIG['pad']
    for n in names:
        g = G[n]; k = kind(n); vtx = g['v'] + SH; nr = g['n']; acc = np.zeros((len(vtx), 3), np.float32); ws = np.zeros(len(vtx), np.float32)
        if k in ('body', 'leg'):
            for vn, ck, mir, pr in VIEWS:
                zb, P = Z[vn]; p = vtx * MIR if mir else vtx; nn = nr * MIR if mir else nr
                if mir: sel = vtx[:, 0] < .01
                elif vn in ('q', 'side'): sel = vtx[:, 0] > -.01
                else: sel = np.ones(len(vtx), bool)
                u, vv, d = P(p); ok = shell_ok if k == 'body' else inner & ~eyes
                vis = sel & (d >= sample(zb, u, vv) - .02)
                if k == 'body': vis &= np.where(g['sub'] == 1, sample(belly_in, u, vv), sample(shell_ok, u, vv))
                else: vis &= sample(ok, u, vv)
                c = sample(img, u, vv).astype(np.float32); gd = guard(k, c, g['sub'])
                nd = np.clip(nn @ P.D, 0, 1); nd = np.where(nd > .3, nd, 0)    # no grazing samples (they bring the outline's colours)
                w = nd ** WEXP * pr * vis * gd; acc += c * w[:, None]; ws += w
        elif k == 'eye':
            # every drawing draws the pupils looking straight at its own camera; the game eye looks out and forward (EYE_AXIS), so each
            # drawn eye is turned until its pupil lies on that axis before it is sampled: one pupil, one glint, in every view
            sx = 1 if n == 'eyel' else -1; c0 = np.array(RIG['eye' + n[-1]], np.float32); dirs = g['v'] - c0; dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
            A = EYE_AXIS * np.array([sx, 1, 1])
            for vn, mir, (cu, cv, ru, rv, pu, pv), wv in eye_sources(sx):
                R_, U_, D_ = V.cam_vectors(CAMS[vn]['th'], CAMS[vn]['ph']); a = (pu - cu) / ru; b = -(pv - cv) / rv
                pd = a * R_ + b * U_ + np.sqrt(max(0., 1 - a * a - b * b)) * D_          # the drawn pupil's direction (seen by this camera)
                if mir: pd = pd * MIR
                Rm = rot_between(A, pd); dd = dirs @ Rm.T
                if mir: dd = dd * MIR
                nd = dd @ D_; u = cu + ru * (dd @ R_); vv = cv - rv * (dd @ U_)
                c = sample(img, u, vv).astype(np.float32); vis = (nd > .05) & sample(inner, u, vv) & guard('eye', c)
                w = np.clip(nd, 0, 1) ** 2 * vis * wv; acc += c * w[:, None]; ws += w
        else:   # pad
            F = np.array(RIG['leg' + n[3:]]['f'], np.float32); loc = g['v'] - F; up = np.clip(nr[:, 1], 0, 1); side = np.sqrt(np.clip(1 - nr[:, 1] ** 2, 0, 1))      # horizontal part of the normal: the bevel takes the side drawing's light rim too
            sc = rpad / PR
            # radial remap: the model's bevel ring (radius 1 .. 0.86) takes the drawn lime rim (radius 1 .. 0.76 of the drawn pad), the
            # dome inside it the drawn teal top
            rf = np.linalg.norm(loc[:, [0, 2]], axis=1) / PR; g_ = np.where(rf > .86, 1 - (1 - rf) * (.24 / .14), rf * .76 / .86)
            k_ = np.where(rf > 1e-6, g_ / np.maximum(rf, 1e-6), 1.)
            for (cx, cy, r) in pads:      # the top-down drawing: x -> down the picture, z -> left (the skater's frame)
                u = cx - sc * loc[:, 2] * k_; vv = cy + sc * loc[:, 0] * k_; c = sample(img, u, vv).astype(np.float32)
                vis = sample(inner, u, vv) & guard('pad', c); w = up ** WEXP * vis * .25; acc += c * w[:, None]; ws += w
            cu, gv, hw = V.SIDE_PAD; s2 = hw / PR; u = cu - s2 * loc[:, 2]; vv = gv - s2 * loc[:, 1] - 1.5
            c = sample(img, u, vv).astype(np.float32); vis = sample(inner, u, vv) & guard('pad', c); w = side ** WEXP * vis; acc += c * w[:, None]; ws += w
        good = ws > .02; col = np.zeros((len(vtx), 3), np.float32); col[good] = acc[good] / ws[good][:, None]
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], nr * .05, g['sub'][:, None] * 10.]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['src'] = good.astype(np.uint8)
        print('%-8s painted from the art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def views_img(G, path):
    """the painted dense sculpt splatted at the four drawings' cameras, above the sheet"""
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (222, 179, 138)
    allv = np.concatenate([g['v'] for g in G.values()]) + SH; allc = np.concatenate([g['col'] for g in G.values()])
    for vn in V.ORDER:
        P = V.make_proj(CAMS[vn]); u, v, d = P(allv); o = np.argsort(d); x0, y0, x1, y1 = V.REG[vn]
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= x0) & (ui < x1) & (vi >= y0) & (vi < y1)
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    paint(G); views_img(G, ME + 'dbg/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'src')})
