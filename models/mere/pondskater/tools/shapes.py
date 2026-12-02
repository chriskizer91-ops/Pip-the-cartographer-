# Pondskater shapes: exact low faceted solids (the game shapes), all in the model frame (feet on y = 0, faces +z, the skater's
# left = +x). Every piece is the convex hull of a few points, so the sculpt, the outline fit and the game pieces are the same solids.
import numpy as np
from scipy.spatial import ConvexHull
F32 = np.float32
# ab*: abdomen (a long faceted spindle with a top ridge): front section at z = af, widest section at z = am, pointed tail at (atz, aty)
# be*: cream belly bulge under the front of the abdomen; h*: head (arrowhead: beak tip, a diamond section at hz, a neck section at nz)
# c*: two crest spikes on the head; e*: eyes; f*/r*: front / rear legs (hip, knee, foot), rl leg radius, pr / pdh foot pad radius / height
Q0 = dict(af=.33, aw0=.15, at0=.80, ab0=.62, am=-.15, aw1=.25, at1=.93, as1=.76, ab1=.58, atz=-.73, aty=.80,
          bey=.55, bez=.03, bex=.19, bery=.10, berz=.30,
          hz0=.89, hy0=.485, hz=.62, ht=.80, hm=.68, hw=.15, hb=.55, nz=.27, nt=.78, nw=.13, nb=.60, hcz=.43, hcw=.21, hct=.84, hcb=.56,
          c1z=.38, c1y=.90, c2z=.27, c2y=.87, cw=.035,
          ex=.17, ey=.65, ez=.57, er=.11,
          fhx=.10, fhy=.58, fhz=.30, fkx=.33, fky=.45, fkz=.52, ffx=.595, ffz=.77,
          rhx=.10, rhy=.56, rhz=-.05, rkx=.45, rky=.57, rkz=-.56, rfx=.595, rfz=-.785,
          rl=.03, pr=.145, pdh=.09)
def hull(P):
    P = np.asarray(P, np.float64); h = ConvexHull(P); f = h.simplices.copy(); v = P.astype(F32)
    cen = P.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * (v[f].mean(1) - cen)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); return v[used], rm[f].astype(np.int32)
def frame(axis, up=(0, 1, 0)):
    a = np.asarray(axis, np.float64); a = a / np.linalg.norm(a); u = np.asarray(up, np.float64)
    if abs(a @ u) > .95: u = np.array([1., 0, 0]) if abs(a[0]) < .9 else np.array([0, 0, 1.])
    e1 = np.cross(a, u); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, a); return a, e1, e2
def prism_pts(a, b, r1, r2, n=6, spin=0., up=(0, 1, 0)):
    a = np.asarray(a, np.float64); b = np.asarray(b, np.float64); ax, e1, e2 = frame(b - a, up); P = []
    for p, r in ((a, r1), (b, r2)):
        if r <= 1e-6: P.append(p[None]); continue
        t = spin + 2 * np.pi * np.arange(n) / n; P.append(p + r * (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2))
    return np.vstack(P)
def ellip_pts(c, r, nseg=8, nring=5, spin=0.):
    P = [(0, 1, 0), (0, -1, 0)]
    for i in range(1, nring + 1):
        ph = np.pi * i / (nring + 1); off = (i % 2) * np.pi / nseg
        for j in range(nseg):
            t = spin + off + 2 * np.pi * j / nseg; P.append((np.sin(ph) * np.cos(t), np.cos(ph), np.sin(ph) * np.sin(t)))
    return np.array(P) * np.asarray(r, np.float64) + np.asarray(c, np.float64)
def eye_pts(q, sx=1):
    # the eye ball turned so a ring faces out-forward (the pupil looks out and forward)
    return ellip_pts((sx * q['ex'], q['ey'], q['ez']), (q['er'], q['er'], q['er']), 10, 5)
def section(z, w, top, mid, bot):
    """faceted cross-section: top ridge, upper shoulders, sides, lower sides, keel"""
    return [(0, top, z), (.62 * w, mid + .55 * (top - mid), z), (-.62 * w, mid + .55 * (top - mid), z), (w, mid, z), (-w, mid, z),
            (.6 * w, bot + .35 * (mid - bot), z), (-.6 * w, bot + .35 * (mid - bot), z), (0, bot, z)]
def abdomen_pts(q):
    m0 = (q['at0'] + q['ab0']) / 2
    P = section(q['af'], q['aw0'], q['at0'], m0, q['ab0']) + section(q['am'], q['aw1'], q['at1'], q['as1'], q['ab1'])
    zr = (q['am'] + q['atz']) / 2; f = .55          # a narrower section half way to the tail keeps the spindle faceted
    yt = q['at1'] + (q['aty'] - q['at1']) * .5; yb = q['ab1'] + (q['aty'] - q['ab1']) * .45
    P += section(zr, q['aw1'] * f, yt, q['as1'] + (q['aty'] - q['as1']) * .5, yb)
    P += [(0, q['aty'], q['atz'])]
    return np.array(P)
def belly_pts(q):
    return ellip_pts((0, q['bey'], q['bez']), (q['bex'], q['bery'], q['berz']), 8, 3)
def head_pts(q):
    # beak tip, the section by the eyes, and the wide collar at the back of the head (the top-down drawing's chevron behind the eyes)
    P = [(0, q['hy0'], q['hz0'])] + section(q['hz'], q['hw'], q['ht'], q['hm'], q['hb']) + section(q['hcz'], q['hcw'], q['hct'], (q['hct'] + q['hcb']) / 2, q['hcb'])
    return np.array(P)
def neck_pts(q):
    # the narrow neck from just inside the collar back to the abdomen's front (the notch the top-down drawing shows)
    return np.array(section(q['hcz'] + .03, q['nw'], q['nt'], (q['nt'] + q['nb']) / 2, q['nb']) + section(q['af'], q['aw0'], q['at0'], (q['at0'] + q['ab0']) / 2, q['ab0']))
def spike_pts(q, k):
    z, y = q['c%dz' % k], q['c%dy' % k]; w = q['cw']; base = q['hct']
    zb = z + .07
    return np.array([(0, y, z), (w, base - .03, zb + .04), (-w, base - .03, zb + .04), (0, base - .03, zb - .06), (0, base - .03, zb + .1)])
def leg_joints(q, p, sx=1):
    H = np.array([sx * q[p + 'hx'], q[p + 'hy'], q[p + 'hz']]); K = np.array([sx * q[p + 'kx'], q[p + 'ky'], q[p + 'kz']])
    F = np.array([sx * q[p + 'fx'], 0., q[p + 'fz']]); return H, K, F
def leg_pts(q, p, sx=1):
    """thigh (hip -> knee), shin (knee -> top of the pad), pad (a flat disc with a bevelled top)"""
    H, K, F = leg_joints(q, p, sx); r = q['rl']; top = F + np.array([0, q['pdh'] * .8, 0])
    u1 = (K - H) / np.linalg.norm(K - H); u2 = (top - K) / np.linalg.norm(top - K)
    thigh = prism_pts(H - u1 * r * .5, K + u1 * r * .9, r * 1.05, r, 6, np.pi / 6)
    shin = prism_pts(K - u2 * r * .9, top, r, r * .9, 6, np.pi / 6)
    # the pad as drawn: a low vertical band, a bevel ring (the lime rim), a shallow dome up to the leg (PAD_RINGS: height, radius as
    # fractions of pdh and pr)
    n = PAD_N; t = 2 * np.pi * (np.arange(n) + .5) / n; c, s = np.cos(t), np.sin(t); pr = q['pr']; h = q['pdh']
    pad = np.vstack([np.stack([F[0] + pr * rr * c, np.full(n, h * hh), F[2] + pr * rr * s], 1) for hh, rr in PAD_RINGS] + [F[None] + [0, h, 0]])
    return dict(thigh=thigh, shin=shin, pad=pad)
PAD_N = 12; PAD_RINGS = [(0., 1.), (.45, 1.), (.78, .86), (.93, .52)]
LEGS = [('f', 1, 'fl'), ('f', -1, 'fr'), ('r', 1, 'rl'), ('r', -1, 'rr')]     # pair, side, piece prefix (l = the skater's left)
def all_hulls(q):
    out = [abdomen_pts(q), belly_pts(q), head_pts(q), neck_pts(q), spike_pts(q, 1), spike_pts(q, 2), eye_pts(q, 1), eye_pts(q, -1)]
    for p, sx, nm in LEGS: out += list(leg_pts(q, p, sx).values())
    return out
