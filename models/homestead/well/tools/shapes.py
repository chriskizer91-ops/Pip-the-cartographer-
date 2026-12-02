# Faceted game shapes of the stone well (K3 farm kit, top row, second object). Fit units: the stone wall's outer radius is 1, base at
# y = 0, the shaft's axis on x = z = 0, front = +z, the windlass along x (sculpt.py scales the whole to 2 m tall).
# Every builder returns (v, f) wound outward.
#  body (still): wall (12-sided stone ring: outer side + coping top), shaft (the inside, rim down to the drawn water line), pit (the
#        dark rest of the shaft, down below the ground, with its floor), posts (two square posts standing on the rim up to the ridge),
#        beams (a tie beam along z at the top of each post), braces (four knee braces), roof (two slopes of three stepped tile rows
#        each + a ridge row), grass (two leafy bushes at the foot), tassel (the rope end hanging off the windlass's right end)
#  roller (turns about its axle, along x): drum (the rope-wound barrel), axle (through both posts, a thick stub out past the left post)
#  rope (scales in length from its top): the rope from the drum down to the bucket's bail, with the knot
#  bucket (moves up and down): pail (8 staves: outside, inside, rim, bottom), hoops (two iron bands), bail (the iron handle)
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
N_WALL = 12
# designed sizes (fit units), refined by fit.py within BOUNDS
P0 = dict(h=.89, ri=.53, yw=.74, pit=1.6,
          px=.76, pz=.0, pw=.30, yr=2.82,
          yt=2.03, bt=.18, bl=.62, bb=.32,
          ye=2.3, zd=1.05, xr=1.02, rt=.10, ridge=.17,
          ya=1.71, rd=.21, dl=.42, dx=.05, ra=.11, stub=.2, rs=.15,
          bx=.08, bz=.0, btop=1.24, bhh=.5, br0=.29, br1=.24, rp=.04)
STATIC = ['wall', 'shaft', 'pit', 'posts', 'beams', 'braces', 'roof', 'grass', 'tassel']
ROLLER = ['drum', 'axle']
ROPE = ['rope']
BUCKET = ['pail', 'hoops', 'bail']
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, bottom=True):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    if bottom: fc['-y'] = (0, 4, 5, 1)
    for q in fc.values(): F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def prism(p0, p1, r, K, up, caps=(False, True), r1=None, ph=0.0):
    """K-sided prism / frustum from p0 to p1 (radius r, r1 at p1), caps optional"""
    p0 = np.asarray(p0, np.float64); p1 = np.asarray(p1, np.float64); d = p1 - p0; d /= np.linalg.norm(d)
    e1 = np.cross(d, up); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); r1 = r if r1 is None else r1; V = []
    for p, rr in ((p0, r), (p1, r1)):
        for k in range(K): t = ph + 2 * np.pi * k / K; V.append(p + rr * (np.cos(t) * e1 + np.sin(t) * e2))
    F = G.band(0, K, K)
    if caps[0]: F += [(0, k, k + 1) for k in range(1, K - 1)]
    if caps[1]: F += [(K, K + k, K + k + 1) for k in range(1, K - 1)]
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); ax = (cen - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0))
    inside = p0 + np.clip(ax, .02, .98)[:, None] * (p1 - p0); return G.orient_out(V, F, inside)
def ring(r, y, N, ph=None):
    if ph is None: ph = 180.0 / N
    t = np.radians(ph + 360.0 / N * np.arange(N)); k = 1 / np.cos(np.pi / N)
    return np.stack([r * k * np.sin(t), np.full(N, y), r * k * np.cos(t)], 1)
def wall(P):
    """outer side + coping top (the ring of stones), the shaft's upper inside (to the water line), the pit below (with its floor)"""
    N = N_WALL; h, ri = P['h'], P['ri']
    V = np.vstack([ring(1, 0, N), ring(1, h, N), ring(ri, h, N)]); F = G.band(0, N, N) + G.band(N, 2 * N, N)
    v, f = np.array(V), np.array(F, np.int64)
    cen = v[f].mean(1); out = cen.copy(); out[:, 1] = 0; top = np.isclose(cen[:, 1], h); out[top] = (0, 1, 0)
    nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (nn * out).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    wl = (v.astype(F32), f)
    def inner(y0, y1):
        V = np.vstack([ring(ri, y0, N), ring(ri, y1, N)]); F = G.band(0, N, N)
        v, f = np.array(V), np.array(F, np.int64); cen = v[f].mean(1); inw = -cen.copy(); inw[:, 1] = 0
        nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (nn * inw).sum(1) < 0; f[bad] = f[bad][:, ::-1]
        return v.astype(F32), f
    def funnel(y0, y1):
        """the dark rest of the shaft: from the water line down to a point at the bottom (faces inward / up)"""
        V = np.vstack([ring(ri, y1, N), [(0, y0, 0)]]); f = np.array(G.fan(N, 0, N), np.int64); v = np.array(V)
        cen = v[f].mean(1); inw = -cen.copy(); inw[:, 1] = 0; nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        bad = (nn * inw).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v.astype(F32), f
    return wl, inner(P['yw'], h), funnel(-P['pit'], P['yw'])
def orient_closed(v, f):
    """make a closed mesh's winding consistent (spread across shared edges), then outward (positive volume)"""
    f = np.asarray(f, np.int64).copy(); n = len(f); E = {}
    for i, t in enumerate(f):
        for j in range(3): E.setdefault(frozenset((t[j], t[(j + 1) % 3])), []).append(i)
    done = np.zeros(n, bool)
    for s0 in range(n):
        if done[s0]: continue
        done[s0] = True; st = [s0]
        while st:
            i = st.pop(); t = f[i]
            for j in range(3):
                a, b = t[j], t[(j + 1) % 3]
                for k in E[frozenset((a, b))]:
                    if done[k]: continue
                    tk = list(f[k]); same = any(tk[m] == a and tk[(m + 1) % 3] == b for m in range(3))
                    if same: f[k] = f[k][::-1]
                    done[k] = True; st.append(k)
    vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum()
    if vol < 0: f = f[:, ::-1]
    return np.asarray(v, F32), f
def roof(P):
    """two slopes, each three stepped tile rows (row 0 at the ridge on top, each lower row a step under the one above), + the ridge row"""
    yr, ye, zd, xr, rt = P['yr'], P['ye'], P['zd'], P['xr'], P['rt']; out_ = []
    L = np.hypot(zd, yr - ye); step = rt * .45
    for sg in (1, -1):
        dz = np.array([0, -(yr - ye), sg * zd]) / L           # down the slope
        nrm = np.array([0, zd, sg * (yr - ye)]) / L           # out of the slope (up)
        top = np.array([0, yr, 0.]); s1, s2 = L / 3, 2 * L / 3
        prof = [(0, 0), (s1, 0), (s1, -step), (s2, -step), (s2, -2 * step), (L, -2 * step), (L, -2 * step - rt), (0, -rt)]
        K = len(prof); C = np.array([top + dz * a + nrm * b for a, b in prof])
        V = np.vstack([C + [-xr, 0, 0], C + [xr, 0, 0]]); F = G.band(0, K, K)
        cap = [(0, 1, 7), (1, 2, 7), (2, 3, 7), (3, 6, 7), (3, 4, 6), (4, 5, 6)]      # the stepped end, split into convex pieces
        F += cap + [(a + K, b + K, c + K) for a, b, c in cap]
        out_.append(orient_closed(np.array(V), F))
    r = P['ridge']; out_.append(box(-xr - .02, xr + .02, yr - r * .3, yr + r * .55, -r * .6, r * .6, bottom=False))
    return G.merge(out_)
BLADES = {0: [(.0, 1.0), (1.2, .75), (2.5, .85), (3.8, .6), (5.0, .85)], 1: [(.5, 1.0), (1.8, .8), (3.0, .65), (4.2, .7), (5.4, .9)]}
def tuft(c, h, sp, blades, lean=.85):
    """a leafy bush as one closed faceted solid: K broad leaves from the ground up to their leaning tips (as the sluice's grass)"""
    K = len(blades); c = np.asarray(c, np.float64); V = []
    for ang, hh in blades: V.append(c + np.array([np.sin(ang) * sp * lean, h * hh, np.cos(ang) * sp * lean]))
    for k in range(K):
        a0 = blades[k][0]; a1 = blades[(k + 1) % K][0] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c + np.array([np.sin(am) * sp * .45, -.02, np.cos(am) * sp * .45]))
    V.append(c + np.array([0, h * .3, 0])); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k; F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    return G.orient_out(np.array(V, F32), np.array(F, np.int64), c + np.array([0, h * .12, 0]))
def bucket(P):
    """the pail (8 staves, wider at the top, open), two hoops, the bail; returns dict + the bail's top point"""
    c = np.array([P['bx'], P['btop'], P['bz']]); h = P['bhh']; r0, r1 = P['br0'], P['br1']; N = 8; t = .035
    yb = c[1] - h; rin = lambda r: r - t
    V = np.vstack([ring(r1, yb, N, 0) + [c[0], 0, c[2]], ring(r0, c[1], N, 0) + [c[0], 0, c[2]],
                   ring(rin(r0), c[1], N, 0) + [c[0], 0, c[2]], ring(rin(r1), yb + .06, N, 0) + [c[0], 0, c[2]], [(c[0], yb, c[2]), (c[0], yb + .06, c[2])]])
    F = G.band(0, N, N) + G.band(N, 2 * N, N) + G.band(2 * N, 3 * N, N) + [(3 * N, 3 * N + k, 3 * N + k + 1) for k in range(1, N - 1)]
    v, f = np.array(V), np.array(F, np.int64); cen = v[f].mean(1); ax = np.array([c[0], 0, c[2]])
    rr = np.linalg.norm(cen[:, [0, 2]] - ax[[0, 2]], axis=1); out = cen - ax; out[:, 1] = 0
    nf = len(f); seg = np.repeat(np.array([0, 1, 2, 4]), [2 * N, 2 * N, 2 * N, N - 2])
    out[seg == 2] *= -1                                          # inside wall faces inward
    out[seg == 1] = (0, 1, 0); out[seg == 3] = (0, -1, 0); out[seg == 4] = (0, 1, 0)
    nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (nn * out).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    pail = (v.astype(F32), f)
    hp = []
    for fy in (.22, .62):                                       # hoops: drawn at about a quarter and two thirds down the pail
        y0 = c[1] - h * fy - .045; y1 = c[1] - h * fy + .045; rr0 = r1 + (r0 - r1) * (y0 - yb) / h + .018; rr1 = r1 + (r0 - r1) * (y1 - yb) / h + .018
        hp.append(prism((c[0], y0, c[2]), (c[0], y1, c[2]), rr0 / np.cos(np.pi / N), N, (1, 0, 0), caps=(False, False), r1=rr1 / np.cos(np.pi / N), ph=np.pi / N))
    # the bail: an arc over the pail in the x-y plane (ends at the pail's rim at +-x), 4 segments, 3-sided section
    rb = r0 * 1.02; hb = P['bail_h'] if 'bail_h' in P else .24
    a = np.linspace(0, np.pi, 4); C = np.stack([c[0] + rb * np.cos(a), c[1] - .04 + hb * np.sin(a) ** .6, np.full(4, c[2])], 1)
    T, E1, E2 = G.frames(C, (0, 0, 1.)); tw = np.radians([90, 210, 330]); prof = .022 * np.stack([np.cos(tw), np.sin(tw)], 1)
    bail = G.tube(C, prof, E1, E2)
    top = np.array([c[0], c[1] - .04 + hb, c[2]])
    return dict(pail=pail, hoops=G.merge(hp), bail=bail), top
def parts(P):
    out = {}; h = P['h']
    out['wall'], out['shaft'], out['pit'] = wall(P)
    px, pz, pw, yr = P['px'], P['pz'], P['pw'], P['yr']; hw = pw / 2
    out['posts'] = G.merge([box(s * px - hw, s * px + hw, h - .02, yr - .2, pz - hw, pz + hw, bottom=False) for s in (-1, 1)])
    yt, bt, bl = P['yt'], P['bt'], P['bl']
    out['beams'] = G.merge([box(s * px - hw * .8, s * px + hw * .8, yt, yt + bt, pz - bl, pz + bl) for s in (-1, 1)])
    br = []
    for s in (-1, 1):
        for sz in (-1, 1):
            a = np.array([s * px, yt - P['bb'], pz + sz * hw * .9]); b = np.array([s * px, yt + .02, pz + sz * (hw + P['bb'] * .9)])
            br.append(prism(a, b, .065, 3, (1, 0, 0), caps=(False, False), ph=np.pi / 2))
    out['braces'] = G.merge(br)
    out['roof'] = roof(P)
    # windlass along x at height ya (axis z = pz)
    ya, rd = P['ya'], P['rd']; ax = np.array([1., 0, 0])
    out['drum'] = prism((P['dx'] - P['dl'], ya, pz), (P['dx'] + P['dl'], ya, pz), rd, 8, (0, 1, 0), caps=(True, True), ph=np.pi / 8)
    xl = -px - hw - P['stub']; xr_ = px + hw + .09
    out['axle'] = G.merge([prism((xl + P['stub'] * .55, ya, pz), (xr_, ya, pz), P['ra'], 6, (0, 1, 0), caps=(False, True)),
                           prism((-px - hw - .01, ya, pz), (xl, ya, pz), P['rs'], 8, (0, 1, 0), caps=(False, True), ph=np.pi / 8)])
    out['tassel'] = prism((xr_ - .04, ya - P['ra'] * .5, pz + .02), (xr_ - .015, ya - .62, pz + .05), .03, 3, (1, 0, 0), caps=(False, True), r1=.022)
    b, top = bucket(P); out.update(b)
    r0 = np.array([P['bx'] + .02, ya - rd * .85, pz + rd * .35])           # the rope leaves the drum's front-bottom, down to the bail
    out['rope'] = prism(r0, top + np.array([0, -.01, 0]), P['rp'] * 1.8, 4, (0, 0, 1), caps=(True, False), r1=P['rp'] * 1.2, ph=np.pi / 4)   # fat, as the drawn knot
    # bushes: on the ground at the wall's foot, left-front and right-front (picture-placed in fit.py via 'g0', 'g1')
    tf = []
    for k in (0, 1):
        x, z, hh, sp = P.get('g%d' % k, ((-1.05, .55, .5, .4), (1.0, .5, .45, .35))[k]); tf.append(tuft((x, 0, z), hh, sp, BLADES[k]))
    out['grass'] = G.merge(tf)
    return out, top
if __name__ == '__main__':
    p, top = parts(P0)
    for k, (v, f) in p.items(): print('%-7s %4d tris' % (k, len(f)))
    print('total', sum(len(f) for v, f in p.values()))
