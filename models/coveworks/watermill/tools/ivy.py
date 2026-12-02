# Ivy and the rooster vane, taken from the drawings.
#  ivy(): one leaf (a small faceted diamond on the wall) wherever the front or side drawing shows ivy leaves or its pink flowers on the
#         wall (14 px cells, at least 35 % leaf / flower pixels), outside the windows' flower boxes and in front of the wheel.
#  vane(): the rooster and arrow cut out of the front drawing's outline, a flat plate 0.08 m thick turned to face the three-quarter view.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; SP = S.S_PX
def ivy():
    rgb, fg, bg = V.sheet(); C = V.classes(rgb, fg); m = (C['leaf'] | C['flower']).astype(np.float32)
    out = []; rng = np.random.default_rng(3); cell = 14
    def boxes_excl(wall):
        ex = []
        for nm, (w, gl, sh, fb) in S.WINDOWS.items():
            if w == wall and fb: ex.append((fb[0] - .25, fb[1] + .25, fb[2] - .1, fb[3] + .75))
        return ex
    # front wall: x = (u - 374) / 46, y = (474 - v) / 46; only the ivy cluster up the wall's right side
    ex = boxes_excl('front')
    for v in range(222, 320, cell):
        for u in range(392, 548, cell):
            if m[v:v + cell, u:u + cell].mean() < .35: continue
            x = (u + cell / 2 - 374) / SP; y = (474 - v - cell / 2) / SP
            if any(a0 < x < a1 and y0 < y < y1 for a0, a1, y0, y1 in ex): continue
            if x > S.P['wx1'] + .05:          # round the corner: onto the side wall just behind it
                z = S.P['wz'] - (x - S.P['wx1']) - .1
                if z < 2.5: continue
                c = (S.P['wx1'] + .04, y, z); n = (1, 0, 0)
            else: c = (x, y, S.P['wz'] + .04); n = (0, 0, 1)
            d = np.array((rng.uniform(-.6, .6), -1, 0)) if n[2] else np.array((0, -1, rng.uniform(-.6, .6)))
            out.append((np.array(c), np.array(n, float), d, rng.uniform(.4, .5), rng.uniform(.3, .38)))
    # side wall (+x): z = (1151 - u) / 46; the vine up from the front corner to the flume, not over the wheel
    ex = boxes_excl('side'); WZ, WY, WR = S.P['wheelZ'], S.P['wheelY'], S.P['wheelR']
    for v in range(214, 440, cell):
        for u in range(990, 1200, cell):
            if m[v:v + cell, u:u + cell].mean() < .35: continue
            z = (1151 - u - cell / 2) / SP; y = (474 - v - cell / 2) / SP
            if any(a0 < z < a1 and y0 < y < y1 for a0, a1, y0, y1 in ex): continue
            if (z - WZ) ** 2 + (y - WY) ** 2 < (WR + .05) ** 2: continue
            out.append((np.array((S.P['wx1'] + .04, y, z)), np.array((1., 0, 0)), np.array((0, -1, rng.uniform(-.6, .6))), rng.uniform(.4, .5), rng.uniform(.3, .38)))
    return out
VANE_REG = (292, 8, 416, 66)       # front drawing: the rooster and the arrow (above the post's join)
VANE_C = (374.0, 474.0)            # picture point of the build frame's x = 0, y = 0
def vane_axes():
    a = np.array((np.cos(.77), 0, -np.sin(.77)))     # plate's horizontal axis: faces the three-quarter view (yaw 44 deg)
    n = np.cross(a, (0, 1, 0)); return a, n / np.linalg.norm(n)
def vane():
    """flat rooster + arrow plate: returns (v, f) in the build frame, and the mapping p -> front-drawing pixel for painting"""
    rgb, fg, bg = V.sheet(); x0, y0, x1, y1 = VANE_REG; m = fg[y0:y1, x0:x1].copy()
    m[52 - y0:, :] &= True
    m = ndi.binary_closing(m, iterations=1); m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = lab == 1 + int(np.argmax(sz))
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)
    poly = cv2.approxPolyDP(c, 1.6, True)[:, 0].astype(np.float64) + (x0, y0)
    a, nrm = vane_axes(); zc = 1.65; T = S.earclip(poly); th = .04
    def to3(p, off): s = (p[0] - VANE_C[0]) / SP; y = (VANE_C[1] - p[1]) / SP + .2; return np.array((0, y, zc)) + a * s + nrm * off
    k = len(poly); Vv = [to3(p, th) for p in poly] + [to3(p, -th) for p in poly]; F = []
    for i in range(k): j = (i + 1) % k; F += S.quad(i, j, k + j, k + i)
    Vv = np.array(Vv, F32); ctr = np.array((0, Vv[:, 1].mean(), zc))
    side = G.orient_out(Vv, np.array(F), ctr)[1]
    # side walls: outward = away from the plate's centre line in the plate (fine for a cut-out)
    _, f1 = G.orient_dir(Vv, np.array(T), nrm); _, f2 = G.orient_dir(Vv, np.array(T) + k, -nrm)
    return Vv, np.vstack([side, f1, f2]), len(poly)
def vane_pix(p):
    """build-frame point on the plate -> front-drawing pixel (u, v) it was cut from"""
    a, n = vane_axes(); s = (np.asarray(p) - np.array((0, 0, 1.65))) @ a; y = np.asarray(p)[..., 1] - .2
    return VANE_C[0] + s * SP, VANE_C[1] - y * SP
if __name__ == '__main__':
    lv = ivy(); print('ivy leaves', len(lv)); v, f, k = vane(); print('vane outline points', k, 'tris', len(f), 'y', v[:, 1].min(), v[:, 1].max())
