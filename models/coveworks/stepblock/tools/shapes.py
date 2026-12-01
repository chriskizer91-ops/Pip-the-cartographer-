# Faceted game shape of the sandstone stepping block (base at y = 0, centred on its footprint, faces +z; 1 unit = 1 m after
# sculpt.py scales it). One convex solid = the convex hull of four stacked rings, each a square with its four vertical corners cut:
#   B  the bottom edge (y = 0)
#   M  the mid ridge (the drawn sides lean out from the bottom to a crease a little under half way, then back in above it)
#   E  the top edge, where the narrow top bevel starts
#   T  the flat top (the floor Pip stands on), only when bevel = 1; the fit found the drawn top bevel only a few millimetres deep
#      (the pale rim along the top edges is painted, not cut), so the game shape has bevel = 0 and its top is ring E itself
# plus one point on every side face in the upper and the lower band, pushed out a little, so each drawn side face breaks into the
# triangle facets the drawing shows (as on the Snapclaw block). The bottom face is dropped (it rests on the ground).
# Ring half-widths are hx (along x) and hz (along z); a = hz / hx is shared by all rings.
import numpy as np
from scipy.spatial import ConvexHull
F32 = np.float32
P0 = dict(hB=.47, hM=.5, hE=.48, hT=.455, yM=.24, yE=.49, yT=.52, cB=.06, cM=.06, cE=.05, cT=.05, a=1.0, bU=.015, bL=.015, zU=.5, zL=.5, bevel=0)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ring(h, c, y, a):
    hx, hz = h, h * a; cx, cz = c, c
    return [(sx * hx, y, sz * (hz - cz)) for sx in (-1, 1) for sz in (-1, 1)] + [(sx * (hx - cx), y, sz * hz) for sx in (-1, 1) for sz in (-1, 1)]
def pts(P):
    a = P['a']; R = []
    for k in ('BMET' if P.get('bevel', 0) else 'BME'): R += ring(P['h' + k], P['c' + k], {'B': 0., 'M': P['yM'], 'E': P['yE'], 'T': P['yT']}[k], a)
    # face-centre bumps on the four sides: upper band (between M and E) and lower band (between B and M)
    for band, (y0, y1, h0, h1, b) in (('U', (P['yM'], P['yE'], P['hM'], P['hE'], P['bU'])), ('L', (0., P['yM'], P['hB'], P['hM'], P['bL']))):
        t = P['z' + band]; y = y0 + (y1 - y0) * t; h = h0 + (h1 - h0) * t
        for s in (-1, 1):
            R.append((s * (h + b), y, 0.)); R.append((0., y, s * (h * a + b)))
    return np.array(R, np.float64)
def hull(Pt):
    h = ConvexHull(Pt); f = h.simplices.copy(); v = Pt.astype(F32)
    cen = Pt.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * (v[f].mean(1) - cen)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    f = f[n[:, 1] > -.99]          # drop the bottom face
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); return v[used], rm[f].astype(np.int64)
def block(P): return hull(pts(P))
def parts_custom(P, EO=None): return {'block': block(P)}
def top_corners(P):
    """the four drawn top-face corners (the middle of each cut corner of ring E): left (-x+z? see fit.py), in the order +z, +x, -z, -x"""
    h, c, a, y = P['hE'], P['cE'], P['a'], P['yE']; m = lambda sx, sz: (sx * (h - c / 2), y, sz * (h * a - c / 2))
    return np.array([m(1, 1), m(1, -1), m(-1, -1), m(-1, 1)], np.float64)
if __name__ == '__main__':
    v, f = block(P0); print(len(v), 'verts', len(f), 'tris')
