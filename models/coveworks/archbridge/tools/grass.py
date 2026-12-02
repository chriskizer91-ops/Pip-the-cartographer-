# Grass tufts, placed once in 3D from the drawing: each tuft is a row (or two) of blade bases on the ground or on a block top; each blade
# rises straight up to the top of the drawn tuft above it (picture column), so the tuft's outline is the drawn one. A blade is a thin
# three-sided faceted spike (3 triangles, its base hidden in the ground). Returns blades as (v, f, sway) with sway 0 at the base, 1 at the tip.
import numpy as np, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
F32 = np.float32
# drawn tufts: picture box (x0, y0, x1, y1) on the sheet
TUFTS = {'left': (452, 236, 565, 303), 'foot': (566, 252, 594, 274), 'rtop': (897, 204, 1009, 261), 'rfar': (974, 253, 1016, 282),
         'spr1': (891, 272, 903, 289), 'spr2': (937, 272, 959, 287)}
_TM = {}
def tuft_mask():
    if 'm' not in _TM:
        rgb, fg, g = V.sheet(); C, _ = V.classes(rgb, fg, g); _TM['m'] = ndi.binary_closing(C['grass'], iterations=2) & fg
    return _TM['m']
def rows(q, cam):
    """per tuft: list of base rows, each (point A, point B, count) in the model frame (before centring)"""
    hw = q['W'] / 2; zf = q['zL'] + q['sd']; c, s_ = np.cos(q['rrot']), np.sin(q['rrot'])
    def online(u, y, z):        # the point at picture column u on the line {y, z fixed}
        th, s = cam['th'], cam['s']; x = ((u - cam['u0']) / s + z * np.sin(th)) / np.cos(th); return np.array((x, y, z))
    def online_x(u, y, x):      # the point at picture column u on the line {y, x fixed}
        th, s = cam['th'], cam['s']; z = (x * np.cos(th) - (u - cam['u0']) / s) / np.sin(th); return np.array((x, y, z))
    R = {}
    R['left'] = [(online(456, 0, zf + .12), online(562, 0, zf + .12), 14), (online(460, 0, zf + .45), online(552, 0, zf + .45), 11)]
    R['foot'] = [(online_x(568, 0, hw + q['sef'] + .05), online_x(592, 0, hw + q['sef'] + .05), 4)]
    # on top of the block behind the right grass, along its own long side
    ctr = np.array((q['r3x'], q['r3y'], q['r3z'])); ax = np.array((c, 0, -s_)); az = np.array((s_, 0, c))
    def online_dir(u, p0, d):  # the point at picture column u on the line p0 + t d
        P = V.make_proj(cam); u0, _, _ = P(p0[None]); u1, _, _ = P((p0 + d)[None]); return p0 + d * (u - float(u0[0])) / float(u1[0] - u0[0])
    R['rtop'] = [(online_dir(902, ctr + az * .25, ax), online_dir(1004, ctr + az * .25, ax), 13), (online_dir(910, ctr - az * .2, ax), online_dir(995, ctr - az * .2, ax), 9)]
    gp = lambda u, v: V.pic_on_plane(cam, u, v, (0, 1, 0), 0.0)       # the ground point drawn at (u, v)
    R['rfar'] = [(gp(980, 279), gp(1012, 276), 5)]
    R['spr1'] = [(gp(894, 287), gp(900, 287), 1)]
    R['spr2'] = [(gp(941, 285), gp(956, 285), 2)]
    return R
def support(q, x, z):
    """top of the highest end block under (x, z) (0 = the ground)"""
    y = 0.0
    for p in ('r', 'r2', 'r3', 'f'):
        cx, cz, hx, hz, top = q[p + 'x'], q[p + 'z'], q[p + 'hx'], q[p + 'hz'], q[p + 'y']; rot = q['frot'] if p == 'f' else q['rrot']
        dx, dz = x - cx, z - cz; lx = dx * np.cos(rot) - dz * np.sin(rot); lz = dx * np.sin(rot) + dz * np.cos(rot)
        if abs(lx) < hx - .05 and abs(lz) < hz - .05: y = max(y, top)
    return y
def blade(base, tip, along, r=.13, w=.3):
    """three-sided spike: base triangle (long across the row `along`, thin the other way), apex at tip"""
    up = np.array((0, 1., 0)); a = np.asarray(along, np.float64); a = a - up * (a @ up); a /= np.linalg.norm(a); n = np.cross(up, a)
    b0 = base + a * r; b1 = base - a * r * .7 + n * r * w; b2 = base - a * r * .7 - n * r * w
    Vv = np.array([b0, b1, b2, tip], F32); F = [(0, 1, 3), (1, 2, 3), (2, 0, 3)]
    return G.orient_out(Vv, F, (base * .7 + tip * .3) - (tip - base) * 0)
def build(q, cam):
    m = tuft_mask(); P = V.make_proj(cam); out = []; rng = np.random.default_rng(3)
    for name, rws in rows(q, cam).items():
        x0, y0, x1, y1 = TUFTS[name]; tm = np.zeros_like(m); tm[y0:y1, x0:x1] = m[y0:y1, x0:x1]
        for ri, (A, B, n) in enumerate(rws):
            for i in range(n):
                t = (i + .5) / n + rng.uniform(-.15, .15) / n; base = A + (B - A) * t
                base[1] = support(q, base[0], base[2])         # stands on the block top under it, or on the ground
                if name == 'rtop' and base[1] < .1: continue    # this tuft grows on the ledge only
                u, v, _ = P(base[None]); u = float(u[0]); v = float(v[0]); ui = int(round(u))
                col = tm[:, max(ui - 2, 0):ui + 3].any(1); ys = np.nonzero(col)[0]
                if len(ys) == 0: continue
                vt = ys.min() + (2 if ri else 0)
                # the blade is as tall as the drawn tuft in this column, or reaches the drawn tip if its base is drawn there
                hgt = min(v, ys.max()) - vt
                hgt = hgt / (cam['s'] * np.cos(cam['ph']))
                if hgt < .12: continue
                hgt = min(hgt, 1.2)
                lean = (B - A) / max(np.linalg.norm(B - A), 1e-6) * (t - .5) * .6 * hgt + rng.uniform(-.06, .06, 3) * np.array((1, 0, 1))
                tip = base + np.array((0, hgt, 0)) + lean
                out.append(blade(base, tip, B - A))
    return out
