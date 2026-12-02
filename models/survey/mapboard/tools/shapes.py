# Faceted game shapes of the map board (K0 cartographer's kit, bottom row right): a plank board on two square posts with brass
# pyramid caps, the board's planks running through the posts (the top ones stick out past the left post), a short cleat in front of
# the right post, teal rope lashings (two turns) round each post at the board's foot, a faceted stone foot under each post, and a
# parchment map pinned to the board's front with four brass studs (plus one stud on the left post and one on the right cleat).
# Model frame (drawing units, sculpt.py rescales to 2 m wide): base at y = 0, centred between the posts, the board across x, facing +z.
# Every builder returns (v, f) wound outward. parts_custom(cam, P, EO) -> {part: (v, f)}; the map and the studs are placed from the
# drawing's pixels through the camera onto their own surface planes.
#  posts   two square timbers, each from inside its stone up into its cap
#  caps    brass: a square slab plus a low four-sided pyramid
#  stones  eight-sided frustums (flat front, angled corners), the post sunk into each
#  ropes   two rope turns round each post (in - out - in profile, so each turn is a closed ridge)
#  planks  NPL planks stacked from by0 to by1, thinner than the posts (bz0..bz1), each with its own two end offsets (EO); plus the cleat
#  map     the drawn parchment outline (traced from the art), a flat sheet just proud of the planks
#  studs   six low six-sided brass domes, placed once where the drawing shows them
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G, views as V
F32 = np.float32
NPL = 5
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
CAM0 = dict(th=np.radians(-17), ph=np.radians(12), s=225., u0=1264., v0=925.)
P0 = dict(xl=-.72, xr=.72, pw=.125, hl=1.66, hr=1.63, cw=.16, ch=.12, cp=.08,
          sb=.27, st=.19, sh=.30, r0l=.50, r0r=.46, rh=.29, tr=.05,
          by0=.48, by1=1.66, bz0=-.10, bz1=.09,
          ct=.09)
CLEAT_PX = dict(u1=1477, v0=587, v1=641)       # the right cleat's drawn right end and top / bottom rows (on its front face)
PLANK_LEFT_PX = {3: 1060, 4: 1057}             # the two top planks run on past the left post to these drawn columns
# hand-cleaned outline of the drawn parchment (sheet px, clockwise from the top-left corner)
MAPPX = [(1143, 590), (1196, 595), (1217, 603), (1253, 603), (1255, 622), (1269, 612), (1340, 613), (1378, 610), (1382, 617), (1376, 663),
         (1366, 681), (1375, 716), (1383, 757), (1380, 786), (1354, 784), (1316, 773), (1300, 781), (1271, 774), (1253, 762), (1222, 770),
         (1192, 767), (1167, 775), (1143, 772), (1143, 753), (1152, 699), (1149, 677), (1162, 663), (1149, 646)]
STUDS = [('map', 1166, 606), ('map', 1358, 619), ('map', 1165, 750), ('map', 1357, 755), ('postL', 1101, 600), ('cleat', 1415, 617)]
STUD_R, STUD_H = .042, .03
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, skip=()):
    V_ = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-y': (0, 4, 5, 1), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    for k, q in fc.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(V_, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def ring_wrap(levels, hx, hz, c):
    V_ = []
    for a, o in levels:
        oc = o * .72 if o > 0 else o
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V_.append((c[0] + sx * (hx + oc), a, c[2] + sz * (hz + oc)))
    F = []
    for i in range(len(levels) - 1): F += G.band(4 * i, 4 * (i + 1), 4)
    V_ = np.array(V_, F32); F = np.array(F, np.int64); cen = V_[F].mean(1)
    inside = np.stack([np.full(len(F), c[0]), cen[:, 1], np.full(len(F), c[2])], 1)
    return G.orient_out(V_, F, inside)
def turns(a0, h, k, out, sink=.012, gap=.008):
    lv = [(a0, -sink)]
    for i in range(k): lv += [(a0 + h * (i + .5), out), (a0 + h * (i + 1), -sink if i == k - 1 else gap)]
    return lv
def frustum(x, z, rb, rt, h, y0=0.):
    """eight-sided stone foot: flat front / back / sides, angled corners (corner faces narrower), top cap; no bottom"""
    a = np.radians([22.5 + 45 * k for k in range(8)]); k = 1 / np.cos(np.pi / 8)
    ring = lambda r, y: np.stack([x + r * k * np.sin(a), np.full(8, y), z + r * k * np.cos(a)], 1)
    V_ = np.vstack([ring(rb, y0 - .01), ring(rt, y0 + h)]); F = G.band(0, 8, 8) + [(8, 8 + i, 8 + i + 1) for i in range(1, 7)]
    V_, F = G.orient_out(V_, F, (x, y0 + h * .4, z)); return V_, F
def cap(x, z, cw, y0, ch, cp):
    v1, f1 = box(x - cw, x + cw, y0, y0 + ch, z - cw, z + cw, skip=('+y',))
    v2 = np.array([(x - cw, y0 + ch, z - cw), (x + cw, y0 + ch, z - cw), (x + cw, y0 + ch, z + cw), (x - cw, y0 + ch, z + cw), (x, y0 + ch + cp, z)], F32)
    v2, f2 = G.orient_out(v2, [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)], (x, y0 + ch * .5, z))
    return G.merge([(v1, f1), (v2, f2)])
def dome(c, n, r, h, K=6):
    """low K-sided brass dome on a surface (centre c, normal n): a ring just above the surface and a peak (no base)"""
    n = np.asarray(n, np.float64); t = np.cross(n, (0, 1, 0)) if abs(n[1]) < .9 else np.array([1., 0, 0]); t /= np.linalg.norm(t); b = np.cross(n, t)
    a = np.pi / K + 2 * np.pi * np.arange(K) / K
    V_ = [np.asarray(c) + r * (np.cos(x) * t + np.sin(x) * b) + n * h * .35 - n * .004 for x in a] + [np.asarray(c) + n * h]
    # widest ring sits a little proud of the surface; a second, buried ring is not needed (the ring's own skirt is hidden)
    V_ = np.array(V_); V_[:K] -= n * h * .35
    F = [(K, k, (k + 1) % K) for k in range(K)]
    return G.orient_out(V_, F, np.asarray(c) - n * r)
def plank_y(P):
    e = np.linspace(P['by0'], P['by1'], NPL + 1); return [(e[i], e[i + 1]) for i in range(NPL)]
def map_z(P): return P['bz1'] + .006
def map_sheet(cam, P):
    z = map_z(P); pts = np.array(MAPPX, np.float64)
    # ear-clip the outline polygon in picture space (it is simple), so the triangles follow the drawn jagged edge exactly
    idx = list(range(len(pts))); F = []
    def area(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    sgn = np.sign(sum(area(pts[0], pts[i], pts[i + 1]) for i in range(1, len(pts) - 1)))
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1; best = None
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if area(pts[i0], pts[i1], pts[i2]) * sgn <= 1e-9: continue
            tri = pts[[i0, i1, i2]]; ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                p = pts[j]; d1 = area(tri[0], tri[1], p) * sgn; d2 = area(tri[1], tri[2], p) * sgn; d3 = area(tri[2], tri[0], p) * sgn
                if d1 >= 0 and d2 >= 0 and d3 >= 0: ok = False; break
            if not ok: continue
            # prefer fat ears (largest smallest angle)
            e = [np.linalg.norm(tri[a] - tri[b]) for a, b in ((0, 1), (1, 2), (2, 0))]; q = abs(area(*tri)) / max(e) ** 2
            if best is None or q > best[0]: best = (q, k, (i0, i1, i2))
        q, k, t = best; F.append(t); idx.pop(k)
    F.append(tuple(idx))
    V3 = np.array([V.pic_on_plane(cam, u, v, (0, 0, 1), z) for u, v in pts], F32)
    return G.orient_dir(V3, F, (0, 0, 1))
def stud_list(cam, P):
    out = []
    for where, u, v in STUDS:
        if where == 'map': n, d = (0, 0, 1), map_z(P)
        elif where == 'postL': n, d = (0, 0, 1), P['pw']
        else: n, d = (0, 0, 1), P['pw'] + P['ct']
        out.append((V.pic_on_plane(cam, u, v, n, d), np.array(n, np.float64)))
    return out
def parts_custom(cam, P, EO=None):
    if EO is None: EO = np.zeros((NPL, 2))
    out = {}; pw = P['pw']
    posts, caps, stones, ropes = [], [], [], []
    for x, h, r0 in ((P['xl'], P['hl'], P['r0l']), (P['xr'], P['hr'], P['r0r'])):
        posts.append(box(x - pw, x + pw, P['sh'] * .5, h + P['ch'] * .5, -pw, pw, skip=('-y', '+y')))
        caps.append(cap(x, 0, P['cw'], h, P['ch'], P['cp']))
        stones.append(frustum(x, 0, P['sb'], P['st'], P['sh']))
        ropes.append(ring_wrap(turns(r0, P['rh'] / 2, 2, P['tr']), pw, pw, (x, 0, 0)))
    out['posts'] = G.merge(posts); out['caps'] = G.merge(caps); out['stones'] = G.merge(stones); out['ropes'] = G.merge(ropes)
    pl = []; xl_ext = {i: V.pic_on_plane(cam, u, 0, (0, 0, 1), P['bz0'])[0] for i, u in PLANK_LEFT_PX.items()}
    for i, (y0, y1) in enumerate(plank_y(P)):
        x0 = xl_ext[i] if i in xl_ext else P['xl']
        pl.append(box(x0 + EO[i][0], P['xr'] + EO[i][1], y0, y1, P['bz0'], P['bz1']))
    zc = pw + P['ct']; a = V.pic_on_plane(cam, CLEAT_PX['u1'], CLEAT_PX['v0'], (0, 0, 1), zc); b = V.pic_on_plane(cam, CLEAT_PX['u1'], CLEAT_PX['v1'], (0, 0, 1), zc)
    pl.append(box(P['xr'] - pw * .9, (a[0] + b[0]) / 2, b[1], a[1], pw - .02, zc))      # the right cleat, in front of the right post
    out['planks'] = G.merge(pl)
    out['map'] = map_sheet(cam, P)
    out['studs'] = G.merge([dome(c, n, STUD_R, STUD_H) for c, n in stud_list(cam, P)])
    return out
if __name__ == '__main__':
    p = parts_custom(CAM0, P0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()))
