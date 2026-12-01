# Parametric faceted game shapes for the finds group (chest, pedestal, boulder chunks). Units: the game's; base at y = 0, front = +z.
# Every builder returns {part: (v, f)} with faces wound outward. Used by fit.py (to fit the parameters to the drawn outlines)
# and by sculpt.py (to build the game meshes and the dense sculpt).
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, skip=()):
    """axis box; skip = faces to leave out ('-y', '+y', '-x', '+x', '-z', '+z')"""
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32)     # index = 4*ix + 2*iy + iz
    FC = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, q in FC.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def pyr_face(c, e1, e2, h, nrm):
    """a square face (centre c, half-edge vectors e1, e2) raised into a 4-sided pyramid of height h along nrm"""
    c = np.asarray(c, F32); V = [c - e1 - e2, c + e1 - e2, c + e1 + e2, c - e1 + e2, c + np.asarray(nrm, F32) * h]
    return np.array(V, F32), [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)]
def chamfer_box(x0, x1, y0, y1, z0, z1, b, skip_bottom=True, skip_top=False):
    """box with all edges chamfered by b (flat facets on every edge, a triangle on every corner)"""
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2; hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    V = []; idx = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):      # the corner's three vertices: pulled in by b along the other two axes
                    p = [cx + sx * hx, cy + sy * hy, cz + sz * hz]; s = (sx, sy, sz); h = (hx, hy, hz)
                    for o in range(3):
                        if o != ax: p[o] -= s[o] * b
                    idx[(sx, sy, sz, ax)] = len(V); V.append(p)
    F = []
    for ax in range(3):                 # the six main faces
        for s in (-1, 1):
            if ax == 1 and s == -1 and skip_bottom: continue
            if ax == 1 and s == 1 and skip_top: continue
            o1, o2 = [a for a in range(3) if a != ax]; cs = []
            for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]; k[ax] = s; k[o1] = a; k[o2] = bb; cs.append(idx[(k[0], k[1], k[2], ax)])
            F += quad(*cs)
    for ax in range(3):                 # edge bevels along axis ax
        o1, o2 = [a for a in range(3) if a != ax]
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                if (o1 == 1 and s1 == -1 or o2 == 1 and s2 == -1) and skip_bottom: continue
                q = []
                for sa in (-1, 1):
                    k = [0, 0, 0]; k[ax] = sa; k[o1] = s1; k[o2] = s2
                    q += [idx[(k[0], k[1], k[2], o1)], idx[(k[0], k[1], k[2], o2)]]
                F += quad(q[0], q[1], q[3], q[2])
    for sx in (-1, 1):                  # corner triangles
        for sy in (-1, 1):
            if sy == -1 and skip_bottom: continue
            for sz in (-1, 1): F.append((idx[(sx, sy, sz, 0)], idx[(sx, sy, sz, 1)], idx[(sx, sy, sz, 2)]))
    return G.orient_out(np.array(V, F32), F, (cx, cy, cz))
def prism_poly(poly_zy, x0, x1, caps=True):
    """extrude a convex profile polygon in the (z, y) plane along x from x0 to x1"""
    n = len(poly_zy); V = [(x0, y, z) for z, y in poly_zy] + [(x1, y, z) for z, y in poly_zy]; F = []
    for i in range(n): j = (i + 1) % n; F += quad(i, j, n + j, n + i)
    if caps:
        for i in range(1, n - 1): F += [(0, i, i + 1), (n, n + i + 1, n + i)]
    c = np.mean(np.array(V, F32), 0); return G.orient_out(np.array(V, F32), F, c)
# ---------------------------------------------------------------- chest
# caps, straps and the lock plate measured on the closed drawing (caps 45 px square = 0.155 units; straps 33 px wide, centred 68 px
# either side of the front's middle; plate 72 x 73 px centred 0.34 units up)
CHEST0 = dict(W=.84, D=.70, Hb=.40, lip=.10, Hl=.26, a=.62, e=.07, b=.30, cap=.125, capo=.03, sx=.235, sw=.115, st=.018,
              pw=.22, ph=.22, py=.335, pt=.03, wall=.05)
def lid_profile(P, inset=0.0):
    """lid cross-section (z, y), y from the seam; inset > 0 gives the inner (hollow) surface"""
    D2 = P['D'] / 2 - inset; t = inset
    pts = [(D2, 0 + (t > 0) * 0), (D2, P['lip']), (D2 * P['a'], P['Hl'] - P['e'] - t * .7), (D2 * P['b'], P['Hl'] - t), (-D2 * P['b'], P['Hl'] - t),
           (-D2 * P['a'], P['Hl'] - P['e'] - t * .7), (-D2, P['lip']), (-D2, 0)]
    return pts
def chest_parts(P, with_inside=True):
    W2, D2, Hb = P['W'] / 2, P['D'] / 2, P['Hb']; out = {}
    # body: outer walls + bottom, the rim on top, inside walls and floor
    wl = P['wall']; fl = .06
    ob = box(-W2, W2, 0, Hb, -D2, D2, skip=('+y', '-y'))
    parts = [ob]
    if with_inside:
        V = []; F = []
        o = [(-W2, -D2), (W2, -D2), (W2, D2), (-W2, D2)]; i = [(-W2 + wl, -D2 + wl), (W2 - wl, -D2 + wl), (W2 - wl, D2 - wl), (-W2 + wl, D2 - wl)]
        V = [(x, Hb, z) for x, z in o] + [(x, Hb, z) for x, z in i] + [(x, fl, z) for x, z in i]
        for k in range(4):
            j = (k + 1) % 4; F += [(k, j, 4 + j), (k, 4 + j, 4 + k)]          # rim
            F += [(4 + k, 4 + j, 8 + j), (4 + k, 8 + j, 8 + k)]                # inner walls (face inward)
        F += [(8, 9, 10), (8, 10, 11)]
        V = np.array(V, F32); F = np.array(F, np.int64)
        # orient: rim up, walls toward the inside, floor up
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1)
        want = np.where(np.abs(n[:, 1:2]) > np.abs(n[:, ::2]).max(1, keepdims=True), np.array([0, 1., 0]), -np.array([1, 0, 1.]) * c)
        bad = (n * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]; parts.append((V, F))
    out['body'] = G.merge(parts)
    # lock plate on the front, an octagonal plate under the seam
    pw, ph, py, pt = P['pw'] / 2, P['ph'] / 2, P['py'], P['pt']; ch = .3
    oct2 = [(-pw * (1 - ch), py + ph), (pw * (1 - ch), py + ph), (pw, py + ph * (1 - ch * 1.3)), (pw, py - ph * (1 - ch * 1.3)), (pw * (1 - ch), py - ph),
            (-pw * (1 - ch), py - ph), (-pw, py - ph * (1 - ch * 1.3)), (-pw, py + ph * (1 - ch * 1.3))]
    V = [(x, y, D2) for x, y in oct2] + [(x, y, D2 + pt) for x, y in oct2]; F = []
    for k in range(8): j = (k + 1) % 8; F += quad(k, j, 8 + j, 8 + k)
    for k in range(1, 7): F.append((8, 8 + k, 8 + k + 1))
    out['plate'] = G.orient_out(np.array(V, F32), F, (0, py, D2))
    # corner caps: body bottom corners (full), body top corners (lower half of the seam cap); lid caps in lid_parts
    out['caps'] = G.merge(corner_caps(P, 'body'))
    return out
def corner_caps(P, which):
    W2, D2, Hb = P['W'] / 2, P['D'] / 2, P['Hb']; c, co = P['cap'], P['capo']; caps = []
    if which == 'body': rows = [(0, c + co, 'top'), (Hb - c * .78, Hb, 'none')]
    else: rows = [(0, c * .78, 'none')]     # lid: y from the seam (the lid's own frame)
    for y0, y1, rf in rows:
        for sx in (-1, 1):
            for sz in (-1, 1):
                x0, x1 = sorted((sx * (W2 - c), sx * (W2 + co))); z0, z1 = sorted((sz * (D2 - c), sz * (D2 + co)))
                V, F = box(x0, x1, y0, y1, z0, z1, skip=('-y',) if y0 == 0 and which == 'body' else ())
                caps.append((V, F))
                # pyramid bumps on the two outward faces (and the top of a bottom cap)
                hh = (y1 - y0) / 2; yc = (y0 + y1) / 2; ex = sx * (W2 + co); ez = sz * (D2 + co)
                caps.append(pyr_face((ex + sx * 1e-4, yc, (z0 + z1) / 2), (0, hh * .92, 0), (0, 0, (z1 - z0) / 2 * .92), co * .9, (sx, 0, 0)))
                caps.append(pyr_face(((x0 + x1) / 2, yc, ez + sz * 1e-4), ((x1 - x0) / 2 * .92, 0, 0), (0, hh * .92, 0), co * .9, (0, 0, sz)))
                if rf == 'top': caps.append(pyr_face(((x0 + x1) / 2, y1 + 1e-4, (z0 + z1) / 2), ((x1 - x0) / 2 * .92, 0, 0), (0, 0, (z1 - z0) / 2 * .92), co * .7, (0, 1, 0)))
    return caps_fix(caps)
def caps_fix(caps):
    out = []
    for v, f in caps:
        v = np.asarray(v, F32)
        if len(v) == 5:   # pyramid: orient away from the base centre pushed inward
            apex = v[4]; base = v[:4].mean(0); out.append(G.orient_out(v, f, base - (apex - base)))
        else: out.append((v, f))
    return out
def lid_parts(P):
    """lid in its own frame: hinge line at the origin (back-bottom edge of the lid), so y from the seam, z from the back (z' = z + D/2)"""
    W2, D2 = P['W'] / 2, P['D'] / 2; wl = P['wall']
    prof = lid_profile(P); inner = lid_profile(P, wl)
    # outer shell (no bottom) + hollow underside + bottom rim
    n = len(prof); Vo = [(-W2, y, z) for z, y in prof] + [(W2, y, z) for z, y in prof]
    Vi = [(-W2 + wl, y, z) for z, y in inner] + [(W2 - wl, y, z) for z, y in inner]
    V = np.array(Vo + Vi, F32); F = []; Fi = []
    for i in range(n - 1): F += quad(i, i + 1, n + i + 1, n + i)            # outer skin (front lip, arch, back lip)
    for i in range(1, n - 1): F += [(0, i, i + 1), (n, n + i + 1, n + i)]   # end caps
    off = 2 * n
    for i in range(n - 1): Fi += quad(off + i, off + i + 1, off + n + i + 1, off + n + i)    # inner skin
    for i in range(1, n - 1): Fi += [(off, off + i, off + i + 1), (off + n, off + n + i + 1, off + n + i)]   # inner end walls
    # bottom rim: ring between the outer bottom outline and the inner one (at y = 0)
    ob = [0, n - 1, 2 * n - 1, n]; ib = [off + 0, off + n - 1, off + 2 * n - 1, off + n]
    Fr = []
    for k in range(4): j = (k + 1) % 4; Fr += quad(ob[k], ob[j], ib[j], ib[k])
    V[:, 2] += D2                                   # hinge frame: z from the back edge
    v1, f1 = G.orient_out(V, F, (0, P['Hl'] * .4, D2))
    ctr_in = np.array([0, P['Hl'] * .4, D2], F32)
    Fi = np.array(Fi, np.int64); nI = np.cross(V[Fi[:, 1]] - V[Fi[:, 0]], V[Fi[:, 2]] - V[Fi[:, 0]]); bad = (nI * (V[Fi].mean(1) - ctr_in)).sum(1) > 0; Fi[bad] = Fi[bad][:, ::-1]
    _, fr = G.orient_dir(V, Fr, (0, -1, 0))
    out = {'lid': (V, np.vstack([f1, Fi, fr]))}
    # straps over the lid: the outer profile pushed out by st, between x = sx - sw/2 .. sx + sw/2 (both sides)
    st = P['st']; sp = []
    for sgn in (-1, 1):
        xa, xb = sgn * P['sx'] - P['sw'] / 2, sgn * P['sx'] + P['sw'] / 2
        pr = np.array(prof, F32); pc = np.array([0, P['Hl'] * .35], F32)
        # outward offset per vertex (along the averaged edge normals)
        nv = []
        for i in range(n):
            a = pr[max(i - 1, 0)]; b = pr[min(i + 1, n - 1)]; t = b - a; nn = np.array([t[1], -t[0]]); nn /= np.linalg.norm(nn)
            if np.dot(nn, pr[i] - pc) < 0: nn = -nn
            nv.append(nn)
        op = pr + np.array(nv) * st
        q = [(xa, y, z) for z, y in pr] + [(xb, y, z) for z, y in pr] + [(xa, y, z) for z, y in op] + [(xb, y, z) for z, y in op]
        q = np.array(q, F32); q[:, 2] += D2; Fs = []
        for i in range(n - 1):
            Fs += quad(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i)       # top
            Fs += quad(i, i + 1, 2 * n + i + 1, 2 * n + i)                       # side a
            Fs += quad(n + i, 3 * n + i, 3 * n + i + 1, n + i + 1)               # side b
        ctr = np.array([sgn * P['sx'], P['Hl'] * .35, D2], F32)
        cc = q[np.array(Fs)].mean(1); ins = np.tile(ctr, (len(Fs), 1)); ins[:, 0] = np.where(np.abs(cc[:, 0] - sgn * P['sx']) < P['sw'] / 2 * .9, ctr[0], sgn * P['sx'])
        # top faces: away from the lid centre; side faces: away from the strap's middle plane
        Fs = np.array(Fs, np.int64); nS = np.cross(q[Fs[:, 1]] - q[Fs[:, 0]], q[Fs[:, 2]] - q[Fs[:, 0]])
        top = np.arange(len(Fs)) % 6 < 2
        wantT = cc - ctr; wantT[:, 0] = 0; wantS = np.zeros_like(cc); wantS[:, 0] = cc[:, 0] - sgn * P['sx']
        want = np.where(top[:, None], wantT, wantS); bad = (nS * want).sum(1) < 0; Fs[bad] = Fs[bad][:, ::-1]
        sp.append((q, Fs))
    out['straps'] = G.merge(sp)
    lc = corner_caps(P, 'lid'); lv, lf = G.merge(lc); lv = lv.copy(); lv[:, 2] += D2; out['lidcaps'] = (lv, lf)
    return out
def lid_xform(v, P, ang):
    """lid frame -> chest frame, opened by ang radians (front edge swings up and back about the hinge)"""
    v = np.asarray(v, np.float64); c, s = np.cos(-ang), np.sin(-ang)
    y = v[:, 1] * c - v[:, 2] * s; z = v[:, 1] * s + v[:, 2] * c
    return np.stack([v[:, 0], y + P['Hb'], z - P['D'] / 2], 1).astype(F32)
def lid_nxform(n, ang):
    n = np.asarray(n, np.float64); c, s = np.cos(-ang), np.sin(-ang)
    return np.stack([n[:, 0], n[:, 1] * c - n[:, 2] * s, n[:, 1] * s + n[:, 2] * c], 1).astype(F32)
def chest_all(P, ang, with_inside=True):
    b = chest_parts(P, with_inside); l = lid_parts(P)
    out = dict(b)
    for k, (v, f) in l.items(): out[k] = (lid_xform(v, P, ang), f)
    return out
# ---------------------------------------------------------------- pedestal
PED0 = dict(w1=.80, h1=.11, w2=.70, h2=.06, w3=.56, h3=.57, w4=.66, h4=.06, w5=.74, h5=.10, b=.012, dr=.30, dh=.012)
def ped_parts(P):
    out = {}; y = 0; segs = []
    for k in range(1, 6):
        w, h = P['w%d' % k], P['h%d' % k]; ww = w / 2
        segs.append(chamfer_box(-ww, ww, y, y + h, -ww, ww, P['b'] * (1.6 if k in (1, 5) else 1), skip_bottom=True)); y += h
    out['stone'] = G.merge(segs[:3]); out['cap'] = G.merge(segs[3:]); out['_top'] = y
    # glowing disc set into the top: a low octagonal plate
    r = P['dr']; ring = G.oct_ring(y + P['dh'], r, r, N=12, phase=15); ring0 = G.oct_ring(y - .002, r * 1.04, r * 1.04, N=12, phase=15)
    V = np.vstack([[[0, y + P['dh'], 0]], ring, ring0]); F = G.fan(0, 1, 12) + G.band(1, 13, 12)
    out['disc'] = G.orient_out(V, F, (0, y - .05, 0))
    return out
# ---------------------------------------------------------------- boulder
from scipy.spatial import ConvexHull, HalfspaceIntersection
from scipy.optimize import linprog
def hull_tris(pts):
    """convex hull of points -> (v, f) wound outward"""
    h = ConvexHull(pts); v = np.asarray(pts, F32)[h.vertices]; rm = -np.ones(len(pts), int); rm[h.vertices] = np.arange(len(h.vertices))
    f = rm[h.simplices]; return G.orient_out(v, f, v.mean(0))
def cell(eqs):
    """convex cell {x : A x + b <= 0} for rows (A, b) -> (v, f)"""
    eqs = np.asarray(eqs, np.float64); A, b = eqs[:, :3], eqs[:, 3]
    nrm = np.linalg.norm(A, axis=1)
    r = linprog(np.r_[0, 0, 0, -1], A_ub=np.hstack([A, nrm[:, None]]), b_ub=-b, bounds=[(None, None)] * 3 + [(0, None)])
    ip = r.x[:3]
    hs = HalfspaceIntersection(eqs, ip); P = hs.intersections
    # several boulder planes meet at one corner: merge the repeated corners
    keep = []
    for p in P:
        if all(np.linalg.norm(p - q) > 2e-4 for q in keep): keep.append(p)
    return hull_tris(np.array(keep))
def plane_eq(n, p, keep_dir):
    """half-space row (a, b): a.x + b <= 0 keeps the side keep_dir points to from p"""
    n = np.asarray(n, np.float64) / np.linalg.norm(n); p = np.asarray(p, np.float64)
    if np.dot(n, keep_dir) > 0: n = -n
    return np.r_[n, -np.dot(n, p)]
def plane3(a, b, c):
    a, b, c = (np.asarray(x, np.float64) for x in (a, b, c)); n = np.cross(b - a, c - a); return n / np.linalg.norm(n), a
def frame_on_face(c, ex, ey, nrm, t_out, t_in, h):
    """raised picture-frame border on a face: centre c, half-edge vectors ex, ey (in the face), outward normal nrm.
    outer border inset t_out from the face edge, frame width t_in, raised h"""
    c, ex, ey, nrm = (np.asarray(a, np.float64) for a in (c, ex, ey, nrm)); ux, uy = ex / np.linalg.norm(ex), ey / np.linalg.norm(ey)
    ax, ay = np.linalg.norm(ex) - t_out, np.linalg.norm(ey) - t_out; bx, by = ax - t_in, ay - t_in
    sq = lambda a, b, z: [c + ux * a * sx + uy * b * sy + nrm * z for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    V = sq(ax, ay, 0) + sq(ax, ay, h) + sq(bx, by, h) + sq(bx, by, 0); F = []
    for k in range(4):
        j = (k + 1) % 4
        F += quad(k, j, 4 + j, 4 + k)            # outer wall
        F += quad(4 + k, 4 + j, 8 + j, 8 + k)    # top
        F += quad(8 + k, 8 + j, 12 + j, 12 + k)  # inner wall
    V = np.array(V, F32); F = np.array(F, np.int64)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); cc = V[F].mean(1); k_ = np.arange(len(F)) // 2 % 3
    want = np.where((k_ == 1)[:, None], nrm[None], np.where((k_ == 0)[:, None], cc - c, c - cc))
    want = want - nrm[None] * (want @ nrm)[:, None] * (k_ != 1)[:, None]
    bad = (n * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]; return V, F
def drip(top, nrm, side, w, L, th):
    """moss drip hanging from an edge: top centre, face normal nrm, along-edge direction side; a tapered 4-sided tear with a tip"""
    top, nrm, side = (np.asarray(a, np.float64) for a in (top, nrm, side)); dn = np.array([0, -1., 0])
    ring = lambda c, a, b: [c + side * a, c + nrm * b, c - side * a, c - nrm * b * .3]
    V = ring(top, w, th) + ring(top + dn * L * .55, w * .8, th * .9) + [top + dn * L + nrm * th * .3]
    F = G.band(0, 4, 4) + [(4 + k, 4 + (k + 1) % 4, 8) for k in range(4)]
    return G.orient_out(np.array(V, F32), F, top + dn * L * .4 - nrm * th * .2)
