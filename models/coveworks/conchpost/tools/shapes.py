# Faceted game shapes of the conch post (base at y = 0, centred on the stone footprint, the arm reaching out along +x, 1 unit = 1 m).
# Every builder returns (v, f) with faces wound outward; parts(P) returns {part: (v, f)} from one parameter dict P (fitted in fit.py).
#  post   one square timber swept through 5 nodes (foot in the stones, elbow, knee, joint, arm end), mitred joints, end cap on the arm
#  ropeL  three rope turns round the lower post (triangle profile: in - out - in, so each turn is a closed ridge on the post)
#  ropeA  two rope turns round the arm
#  chain  three rectangular links (triangle wire), the middle one turned 90 deg, hanging under the arm rope
#  conch  a six-sided spindle (apex, shoulder, widest, lower ring, siphon tip) with the flared outer lip pushed out on one column,
#         plus the spikes drawn on the shoulder and lip (three-sided pyramids)
#  stones five blocks round the foot of the post (no bottoms; faces buried in a neighbour or the post dropped)
#  grass  two tufts of three-sided blades
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
P0 = dict(
    # post centre line (x, y) in the plane z = 0; widths: wp in the plane (post), ha (arm height), wz across (z)
    y1=1.25, x2=-.42, y2=1.75, x3=.42, yA=2.72, x4=1.62, wp=.34, wz=.32, ha=.36, xa0=.0,
    # lower rope: bottom, height of one turn, how far a turn stands out
    yr0=.62, hr=.105, tr=.05,
    # arm rope: centre x of the two turns, width of one turn, stand-out
    xr=1.12, wr=.16, tra=.06,
    # chain: link height, width, wire half-thickness
    lh=.3, lw=.26, lr=.034, lp=.15, lturn=.53,
    # conch: total height, radii of shoulder / widest / lower rings, their depths below the apex (fractions of the height), turn,
    # lip push (how far the lip column stands out), apex sink into the bottom link
    ch=1.0, r1=.28, r2=.34, r3=.2, f1=.25, f2=.45, f3=.75, cph=1.4, lip=.12, ctx=.0,
    # stones: global size
    sc=1.0, bt=0.0, tw=0.0, f0=.1, r0=.13, y4=0.0)
STONES0 = [  # x, z, half x, half z, height, turn (deg)
    (-.30, -.26, .21, .2, .34, 4), (.30, -.30, .21, .21, .38, -3), (-.40, .20, .2, .2, .27, 2), (.05, .34, .27, .23, .33, -2), (.45, .16, .17, .2, .3, 5)]
SPIKES0 = [(1, 2, 1.1, .12), (1, 4, 1.1, .12), (2, 3, .15, .12), (3, 3, -.35, .1), (2, 0, .25, .11)]   # ring, column, upward lean, length
GRASS0 = [  # tuft centre x, z, blade height, spread
    (-.75, .32, .36, .16), (.62, .44, .26, .12)]
def nodes(P):
    return np.array([[0, 0], [0, P['y1']], [P['x2'], P['y2']], [P['x3'], P['yA']], [P['x4'], P['yA'] + P['y4']]], np.float64)
def arm_y(P, x):
    return P['yA'] + P['y4'] * (x - P['x3']) / (P['x4'] - P['x3'])
def sweep(C, wps, wz, tws=None):
    """square timber through 2D nodes C (x, y) in the plane z = 0, in-plane widths wps per node, depth wz; mitred joints;
    tws: per-node turn (rad) of the section about the vertical (the lower post is turned a little against the arm's plane)"""
    n = len(C); T = np.diff(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1)   # left normals
    V = []
    for i in range(n):
        if i == 0: m = N[0]; k = 1
        elif i == n - 1: m = N[-1]; k = 1
        else: m = N[i - 1] + N[i]; m /= np.linalg.norm(m); k = 1 / max(.3, m @ N[i])
        R = rot_y(tws[i] if tws is not None else 0.0)
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            o = R @ np.array([m[0] * sx * wps[i] / 2 * k, m[1] * sx * wps[i] / 2 * k, sz * wz / 2]); V.append((C[i][0] + o[0], C[i][1] + o[1], o[2]))
    F = []
    for i in range(n - 1): F += G.band(4 * i, 4 * (i + 1), 4)
    F += [(4 * (n - 1), 4 * (n - 1) + 1, 4 * (n - 1) + 2), (4 * (n - 1), 4 * (n - 1) + 2, 4 * (n - 1) + 3)]   # end cap (arm end)
    V = np.array(V, F32); F = np.array(F, np.int64)
    # orient: side faces away from the nearest centre-line segment, the cap along the last tangent
    cen = V[F].mean(1); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); want = []
    for j, c in enumerate(cen):
        if j >= len(F) - 2: want.append(np.r_[T[-1], 0]); continue
        seg = j // 8; a = np.r_[C[seg], 0]; b = np.r_[C[seg + 1], 0]; d = b - a; t = np.clip((c - a) @ d / (d @ d), 0, 1); want.append(c - (a + d * t))
    bad = (nf * np.array(want)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V, F
def ring_wrap(levels, hx, hz, axis='y', c=(0, 0, 0), turn=0.0):
    """rope turns round a box section: levels = [(along, out)], along = position along the axis, out = how far past the section
    (negative = buried a little). 4 corners per level; faces between levels (no caps: the first and last level are buried)."""
    V = []
    for a, o in levels:
        oc = o * .72 if o > 0 else o
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            if axis == 'y': V.append((c[0] + sx * (hx + oc), c[1] + a, c[2] + sz * (hz + oc)))
            else: V.append((c[0] + a, c[1] + sx * (hx + oc), c[2] + sz * (hz + oc)))
    F = []
    for i in range(len(levels) - 1): F += G.band(4 * i, 4 * (i + 1), 4)
    V = (np.array(V, np.float64) - c) @ rot_y(turn).T + c; V = np.array(V, F32); F = np.array(F, np.int64); cen = V[F].mean(1)
    ax = np.array([0, 1, 0]) if axis == 'y' else np.array([1, 0, 0]); cc = np.asarray(c, np.float64)
    inside = cc + ((cen - cc) @ ax)[:, None] * ax          # the axis point level with each face
    return G.orient_out(V, F, inside)
def turns(a0, h, k, out, sink=.012, gap=.008):
    """levels of k rope turns: buried at both ends, just proud of the timber between turns (so no wood shows in the grooves)"""
    lv = [(a0, -sink)]
    for i in range(k): lv += [(a0 + h * (i + .5), out), (a0 + h * (i + 1), -sink if i == k - 1 else gap)]
    return lv
def link(c, hw, hh, r, turn=0.0, tri=False):
    """rectangular chain link in the x-y plane (turned about y by `turn`), wire with a triangle profile"""
    loop = np.array([(0, -hh), (hw, 0), (0, hh), (-hw, 0)] if not tri else [(0, -hh), (hw * .9, hh * .45), (-hw * .9, hh * .45)], np.float64); n = len(loop); V = []
    for i in range(n):
        p = loop[i]; prv = loop[i - 1]; nxt = loop[(i + 1) % n]
        out = (p - prv) / np.linalg.norm(p - prv) - (nxt - p) / np.linalg.norm(nxt - p); out = out / np.linalg.norm(out) / max(.5, np.sin(np.arccos(np.clip(-((p - prv) / np.linalg.norm(p - prv)) @ ((nxt - p) / np.linalg.norm(nxt - p)), -1, 1)) / 2))  # corner mitre
        inn = -out
        for q in ((out * r, 0), (inn * r * .5, r * .87), (inn * r * .5, -r * .87)):
            V.append((p[0] + q[0][0], p[1] + q[0][1], q[1]))
    V = np.array(V, np.float64)
    F = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(3): a, b = 3 * i + k, 3 * i + (k + 1) % 3; F += quad(a, b, 3 * j + (k + 1) % 3, 3 * j + k)
    F = np.array(F, np.int64)
    # outward = away from the wire's centre line (the loop) at each face
    cen = V[F].mean(1); want = []
    for c3 in cen:
        best = None
        for i in range(n):
            a = np.r_[loop[i], 0]; b = np.r_[loop[(i + 1) % n], 0]; d = b - a; t = np.clip((c3 - a) @ d / (d @ d), 0, 1); q = a + d * t
            if best is None or np.linalg.norm(c3 - q) < np.linalg.norm(c3 - best): best = q
        want.append(c3 - best)
    nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * np.array(want)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    V = V @ rot_y(turn).T + np.asarray(c, np.float64)
    return V.astype(F32), F
def chain_links(P):
    """three links hanging from the arm rope's underside at x = xr; returns [(v, f)] and the hang point (pivot)"""
    top = np.array([P['xr'], arm_y(P, P['xr']) - P['ha'] / 2 - P['tra'] * .3, 0.0]); out = []; y = top[1]
    pitch = P['lp']
    if P.get('ctop') is not None:      # the shell's top is fitted; the links share out the gap
        pitch = (top[1] - P['lh'] + 1.2 * P['lr'] - (P['ctop'] - .03)) / 2
    for i in range(3):
        c = (top[0], y - P['lh'] / 2 + P['lr'] * 1.2, 0); out.append(link(c, P['lw'] / 2, P['lh'] / 2, P['lr'], turn=P['lturn'] + (np.pi / 2 if i == 1 else 0.0), tri=(i == 1))); y -= pitch
    bottom = y + pitch - P['lh'] + P['lr'] * 1.2
    return out, top, bottom
CN = 5   # sides of the shell's rings
def conch_rings(P, top):
    """a flat-topped spire ring (closed by a 3-triangle cap where the chain enters), shoulder, widest and lower rings (CN sides
    each, column 0 = the flared outer lip), siphon tip; around the vertical through the chain (x = xr + ctx)"""
    h = P['ch']; cx = P['xr'] + P['ctx']; y0 = top; N = CN
    rings = [(P['r0'], y0 - h * P['f0']), (P['r1'], y0 - h * P['f1']), (P['r2'], y0 - h * P['f2']), (P['r3'], y0 - h * P['f3'])]
    a = P['cph'] + 2 * np.pi * np.arange(N) / N
    V = [(cx, y0 + .02, 0.0)]                                     # (unused apex slot kept so ring indices start at 1)
    for ri, (r, y) in enumerate(rings):
        for k in range(N):
            rr = r + (P['lip'] if (k == 0 and ri >= 2) else 0)
            V.append((cx + rr * np.sin(a[k]), y, rr * np.cos(a[k])))
    to = P.get('tipo', 0.0); V.append((cx + to * np.sin(a[0]), y0 - h, to * np.cos(a[0]))); V = np.array(V, np.float64)   # siphon tip, under the lip
    F = [(1, 1 + k, 1 + k + 1) for k in range(1, N - 1)]          # flat cap on the spire ring
    for i in range(3): F += G.band(1 + N * i, 1 + N * (i + 1), N)
    last = len(V) - 1; F += [(last, 1 + 3 * N + k, 1 + 3 * N + (k + 1) % N) for k in range(N)]
    v, f = G.orient_out(V, F, (cx, y0 - h * .45, 0.0))
    used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); v = v[used]; f = rm[f]
    return np.vstack([[[cx, y0 + .02, 0.0]], v]).astype(F32), f + 1, a, rings     # slot 0 = the cap centre (not in any face)
def conch(P, top):
    v, f, a, rings = conch_rings(P, top); cx = P['xr'] + P['ctx']; parts = [(v, f)]
    # spikes as drawn: two standing up off the shoulder (left and right of the spire), one out of the widest ring on the left, one low
    # on the left, one on the lip's top corner; each column k of a ring points along angle a[k]
    sp = []; N = CN; ring = lambda i, k: v[1 + N * i + k]; L = P.get('spk', .12)
    if P.get('spike_tips'):          # tips placed where the drawing shows them (fit.py), each grown from the nearest ring corner
        body = v[1 + N:1 + 4 * N]
        for tp in P['spike_tips']:
            tp = np.asarray(tp, np.float64); b = body[np.argmin(((body - tp) ** 2).sum(1))]; d = tp - b; ln = np.linalg.norm(d)
            sp.append((b, d, ln, .05))
    else:
        for i, k, up, ln in SPIKES0:
            p = ring(i, k); d = np.array([np.sin(a[k]), up, np.cos(a[k])]); sp.append((p, d, ln * L / .12, .05))
    for p, d, ln, r in sp:
        d = d / np.linalg.norm(d); t = np.cross(d, [0, 1, 0]); t = t / max(np.linalg.norm(t), 1e-6)
        parts.append(G.pyramid(p - d * .02, d, t, r, ln + .02, K=3, rot=.4))
    return parts
def box(cx, cz, hx, hz, h, turn, y0=0.0):
    R = rot_y(np.radians(turn)); V = []
    for x in (-hx, hx):
        for y in (y0, h):
            for z in (-hz, hz): V.append(R @ np.array([x, y, z]) + np.array([cx, 0, cz]))
    V = np.array(V, F32); F = []
    for k, q in {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}.items(): F += quad(*q)
    return G.orient_out(V, F, (cx, h / 2, cz))
def base_turn(P, x, z):
    c, s = np.cos(P['bt']), np.sin(P['bt']); return c * x + s * z, -s * x + c * z
def stones(P, S=STONES0):
    k = P['sc']; out = []
    for x, z, hx, hz, h, t in S:
        X, Z = base_turn(P, x * k, z * k); out.append(box(X, Z, hx * k, hz * k, h * k, t + np.degrees(P['bt'])))
    return out
BLADES = {0: [(.0, 1.0), (1.6, .8), (3.1, .9), (4.7, .75)], 1: [(.6, 1.0), (3.4, .8)]}   # per tuft: (angle, height)
def tuft(c, h, sp, blades, lean=.7):
    """a grass tuft as one closed faceted solid: K blades, each an outer leaf face from two ground points (between the blades) up to
    the leaning blade tip, and two inner faces from the tip to the tuft's low centre top"""
    K = len(blades); c = np.asarray(c, np.float64); V = []
    for ang, hh in blades:
        V.append(c + np.array([np.sin(ang) * sp * lean, h * hh, np.cos(ang) * sp * lean]))                 # tips 0..K-1
    for k in range(K):
        a0 = blades[k][0]; a1 = blades[(k + 1) % K][0] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c + np.array([np.sin(am) * sp * .45, -.02, np.cos(am) * sp * .45]))                       # valleys K..2K-1 (on the ground)
    V.append(c + np.array([0, h * .3, 0])); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k
        F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    V = np.array(V, F32); F = np.array(F, np.int64)
    return G.orient_out(V, F, c + np.array([0, h * .12, 0]))
def grass(P, Gr=GRASS0):
    out = []
    for gi, (x, z, h, sp) in enumerate(Gr):
        bx, bz = base_turn(P, x, z); out.append(tuft((bx, 0, bz), h, sp, BLADES[gi]))
    return out
def drop_buried(parts, solids):
    """drop faces whose centre lies inside one of the solids (list of (v, f) convex boxes / the post's lower part)"""
    from scipy.spatial import Delaunay
    hulls = [Delaunay(np.asarray(v, np.float64)) for v, f in solids]; out = []
    for i, (v, f) in enumerate(parts):
        c = np.asarray(v, np.float64)[f].mean(1); bur = np.zeros(len(f), bool)
        for j, h in enumerate(hulls):
            if solids[j][0] is v: continue
            bur |= h.find_simplex(c) >= 0
        out.append((v, f[~bur]))
    return out
def parts(P):
    return parts_custom(P, STONES0, GRASS0)
def parts_custom(P, ST, GR):
    C = nodes(P); wps = [P['wp'], P['wp'], P['wp'], P['ha'], P['ha']]
    out = {}
    tws = [P['tw'], P['tw'], 0, 0, 0]
    out['post'] = sweep(C, wps, P['wz'], tws)
    out['ropeL'] = ring_wrap(turns(P['yr0'], P['hr'], 3, P['tr']), P['wp'] / 2, P['wz'] / 2, 'y', turn=P['tw'])
    out['ropeA'] = ring_wrap(turns(P['xr'] - P['wr'], P['wr'], 2, P['tra']), P['ha'] / 2, P['wz'] / 2, 'x', c=(0, arm_y(P, P['xr']), 0))
    links, top, bottom = chain_links(P)
    for i, l in enumerate(links): out['link%d' % i] = l
    cp = conch(P, bottom + .03)
    out['conch'] = cp[0]; out['spikes'] = G.merge(cp[1:])
    st = stones(P, ST)
    lowpost = sweep(C[:2], wps[:2], P['wz'], tws[:2])
    st = drop_buried(st, st + [lowpost])
    out['stones'] = G.merge(st)
    out['grass'] = G.merge(grass(P, GR))
    return out, top
if __name__ == '__main__':
    p, top = parts(P0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()), 'hang point', top)
