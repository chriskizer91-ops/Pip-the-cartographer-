# Faceted game shapes of the scarecrow (K3 farm kit, top row first): a wooden post, a rope at the waist with a straw skirt below it,
# a tattered shirt (teal hem painted from the art) with two bell sleeves, a straw tuft for its right hand (picture left) and a leather
# glove pointing out along +x on its left arm, a burlap ball head with a red neckerchief, a tilted straw hat (crown, teal band, a
# drooping spiky brim, a straw fringe under it) and a small orange feather in the band.
# Model frame: base at y = 0 (the post's foot), post at x = z = 0, facing +z, the pointing arm along +x.
# Everything is placed from measured sheet pixels through the drawing's camera (views.py): P(u, v, z) is the point at depth z
# (model z) that the drawing shows at sheet pixel (u, v). Sizes in sheet px are turned to metres with the camera's s.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
CAM0 = dict(th=np.radians(-15), ph=np.radians(14), s=140., u0=193.5, v0=361.)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_z(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def P(cam, u, v, z=0.0):
    th, ph, s = cam['th'], cam['ph'], cam['s']
    x = ((u - cam['u0']) / s + z * np.sin(th)) / np.cos(th)
    y = ((cam['v0'] - v) / s + x * np.sin(th) * np.sin(ph) + z * np.cos(th) * np.sin(ph)) / np.cos(ph)
    return np.array([x, y, z])
def ell(n, a, b, ph=None):
    """an n-gon profile (a along e1, b along e2), faces (not corners) at the ends of the axes"""
    ph = np.pi / n if ph is None else ph; t = ph + 2 * np.pi * np.arange(n) / n; k = 1 / np.cos(np.pi / n)
    return np.stack([a * k * np.cos(t), b * k * np.sin(t)], 1)
def loft(rings, top=None, bot=None):
    """rings: list of (N, 3) arrays (same N), top to bottom; top / bot: a cap point (fan) or 'flat' or None"""
    N = len(rings[0]); V = np.vstack(rings); F = []
    for i in range(len(rings) - 1): F += G.band(i * N, (i + 1) * N, N)
    rc = np.array([r.mean(0) for r in rings]); ins = np.array([(rc[a // N] + rc[b // N] + rc[c // N]) / 3 for a, b, c in F])
    v, f = G.orient_out(V, np.array(F), ins)
    out = [(v, f)]
    for cap, r, sgn in ((top, rings[0], 1), (bot, rings[-1], -1)):
        if cap is None: continue
        c = r.mean(0) if isinstance(cap, str) else np.asarray(cap, np.float64)
        vv = np.vstack([r, c]); ff = np.array([(N, k, (k + 1) % N) for k in range(N)])
        out.append(G.orient_out(vv, ff, r.mean(0) - sgn * (rings[0].mean(0) - rings[-1].mean(0)) * .3))
    return G.merge(out)
def hring(cam, u, v, rx, rz, n, z=0.0, ph=None, y_off=0.0):
    """a horizontal n-gon ring whose centre is seen at (u, v) at depth z: half widths rx (along x), rz (along z) in px"""
    c = P(cam, u, v, z) + [0, y_off, 0]; p = ell(n, rx / cam['s'], rz / cam['s'], ph)
    return np.stack([c[0] + p[:, 0], np.full(n, c[1]), c[2] + p[:, 1]], 1)
def xring(c, ry, rz, n, ph=None):
    """a ring round the x axis at centre c (metres), half heights ry and depths rz (metres)"""
    p = ell(n, ry, rz, ph); return np.stack([np.full(n, c[0]), c[1] + p[:, 0], c[2] + p[:, 1]], 1)
def spikes(base, axis, tips, centre_out):
    """a straw tuft: a ring of base points round the axis, one blade per tip (outer face from two base points to the tip, two inner
    faces to a centre point a little out along the axis), so it reads as a clump of blades from every side"""
    base = np.asarray(base, np.float64); tips = np.asarray(tips, np.float64); K = len(tips); c0 = base.mean(0)
    axis = np.asarray(axis, np.float64); axis /= np.linalg.norm(axis)
    e1 = np.cross(axis, [0, 0, 1.]) if abs(axis[2]) < .9 else np.cross(axis, [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
    ang = lambda p: np.arctan2((p - c0) @ e2, (p - c0) @ e1)
    o = np.argsort([ang(t) for t in tips]); tips = tips[o]; az = np.array([ang(t) for t in tips])
    bz = np.array([ang(b) for b in base]); r = np.linalg.norm(base - c0, axis=1).mean()
    V = list(tips)
    for k in range(K):
        a0 = az[k]; a1 = az[(k + 1) % K] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c0 + (e1 * np.cos(am) + e2 * np.sin(am)) * r)
    V.append(c0 + axis * centre_out); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k; F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    V = np.array(V); F = np.array(F); ins = np.repeat(np.array([V[[K + (k - 1) % K, K + k, ctr, k]].mean(0) for k in range(K)]), 3, 0)   # each blade a closed little pyramid
    return G.orient_out(V, F, ins)
# ---------------------------------------------------------------- parameters (sheet px unless said)
PRM0 = dict(
    post_hw=10.3, post_top=200,
    rope=[(268, 21), (276, 26), (285, 21)],                    # (v, r px)
    skirt_top=(284, 19), skirt_tip=(316, 40), skirt_val=(300, 33),
    torso=dict(u=191, neck=(166, 28, 20), sh=(182, 50, 30), hem=(254, 55, 33), hem_tip=268, z=0.0),
    sleeveL=dict(sh=(152, 210, 30, 24), wr=(112, 212, 19, 16)),            # (u, v, half height, half depth) px
    cuffL=dict(u0=116, u1=103, v=211, r=17),
    strawL=dict(tips=[(42, 212, .00), (55, 194, -.06), (78, 192, .06), (50, 238, .05), (68, 255, -.05), (90, 256, .07)], out=-.05),
    sleeveR=dict(sh=(232, 196, 32, 24), wr=(279, 190, 36, 26)),
    cuffR=dict(u0=276, u1=298, v=170, r=13),
    fist=dict(u0=296, u1=332, v=161, hh=20, hd=15),
    finger=dict(u0=322, u1=357, v=145, r=7),
    thumb=dict(u=312, v=146),
    head=dict(u=183, v=127, rx=58, ry=47, rz=50),
    hat=dict(u=168, v=78, roll=17, pitch=-4, rc=50, rt=42, hc=55, rb=122, rbz=80, droop=40, spike=.22, fr=76, fdrop=78),
    scarf=dict(l=(140, 170), r=(232, 160), tip=(206, 216)),
    feather=dict(a=(117, 90), b=(90, 80), c=(100, 100)),
)
def post(cam, p):
    y1 = P(cam, cam['u0'], p['post_top'])[1]; h = p['post_hw'] / cam['s']
    return G.tube(np.array([[0, -0.02, 0], [0, y1, 0]]), np.array([[h, h], [-h, h], [-h, -h], [h, -h]]))
def rope(cam, p):
    return loft([hring(cam, cam['u0'], v, r, r, 6) for v, r in p['rope']])
def skirt(cam, p):
    n = 8; s = cam['s']; T = hring(cam, cam['u0'], p['skirt_top'][0], p['skirt_top'][1], p['skirt_top'][1], n, ph=0)
    c = P(cam, cam['u0'], 0)
    tips = []; vals = []
    for k in range(n):
        a = 2 * np.pi * (k + .5) / n; rr = p['skirt_tip'][1] / s * (1 + .12 * np.sin(k * 2.3)); yy = P(cam, cam['u0'], p['skirt_tip'][0] + 4 * np.cos(k * 1.7))[1]
        tips.append([rr * np.cos(a), yy, rr * np.sin(a)])
        a = 2 * np.pi * k / n; rr = p['skirt_val'][1] / s; yy = P(cam, cam['u0'], p['skirt_val'][0])[1]
        vals.append([rr * np.cos(a), yy, rr * np.sin(a)])
    V = np.vstack([T, tips, vals]); F = []
    for k in range(n):
        k1 = (k + 1) % n; F += [(k, k1, n + k), (k, n + k, 2 * n + k), (k1, 2 * n + k1, n + k)]
    ctr = np.array([[0, V[i][1] + .05, 0] for i in np.array(F)[:, 0]])
    return G.orient_out(V, np.array(F), ctr)
def torso(cam, p):
    t = p['torso']; u = t['u']; n = 8
    nk = hring(cam, u, t['neck'][0], t['neck'][1], t['neck'][2], n, t['z'])
    sh = hring(cam, u, t['sh'][0], t['sh'][1], t['sh'][2], n, t['z'])
    hm = hring(cam, u, t['hem'][0], t['hem'][1], t['hem'][2], n, t['z'])
    v, f = loft([nk, sh, hm], top='flat')
    # tattered hem: a downward point between each pair of hem corners
    yb = P(cam, u, t['hem_tip'], t['z'])[1]; tips = []
    for k in range(n):
        m = (hm[k] + hm[(k + 1) % n]) / 2; c = hm.mean(0); d = m - c; tips.append(c + d * 1.04 + [0, yb - hm[0][1], 0])
    V = np.vstack([hm, tips]); F = [(k, (k + 1) % n, n + k) for k in range(n)]
    tv, tf = G.orient_out(V, np.array(F), hm.mean(0) + [0, -.02, 0])
    bv = np.vstack([hm, hm.mean(0)]); bf = np.array([(n, k, (k + 1) % n) for k in range(n)]); bv, bf = G.orient_dir(bv, bf, (0, -1, 0))
    return G.merge([(v, f), (tv, tf), (bv, bf)])
def sleeve(cam, q, z=0.0, cap=True):
    a = P(cam, q['sh'][0], q['sh'][1], z); b = P(cam, q['wr'][0], q['wr'][1], z); s = cam['s']
    C = np.array([a, b]); pr = np.array([ell(6, q['sh'][2] / s, q['sh'][3] / s), ell(6, q['wr'][2] / s, q['wr'][3] / s)])
    return G.tube(C, pr, caps=(False, cap))
def cuff(cam, q, z=0.0):
    a = P(cam, q['u0'], q['v'], z); b = P(cam, q['u1'], q['v'], z); r = q['r'] / cam['s']
    return G.tube(np.array([a, b]), ell(6, r, r * .9))
def strawL(cam, p):
    q = p['strawL']; c = P(cam, p['cuffL']['u1'] + 2, p['cuffL']['v']); r = p['cuffL']['r'] * .8 / cam['s']
    base = xring(c, r, r, 6); tips = [P(cam, u, v, z) for u, v, z in q['tips']]
    return spikes(base, (-1, 0, 0), tips, q['out'])
def glove(cam, p):
    f = p['fist']; s = cam['s']; a = P(cam, f['u0'], f['v']); b = P(cam, f['u1'], f['v'])
    pr = np.array([ell(4, f['hh'] / s, f['hd'] / s, np.pi / 4) * [1, 1], ell(4, f['hh'] * .85 / s, f['hd'] * .85 / s, np.pi / 4)])
    fist = G.tube(np.array([a, b]), pr, caps=(True, True))
    g = p['finger']; a = P(cam, g['u0'], g['v']); b = P(cam, g['u1'], g['v']); r = g['r'] / s
    fin = G.tube(np.array([a, b]), np.array([ell(4, r, r), ell(4, r * .8, r * .8)]), caps=(False, True))
    t = p['thumb']; tp = P(cam, t['u'], t['v'], .06); base = [P(cam, t['u'] - 8, t['v'] + 12, .02), P(cam, t['u'] + 8, t['v'] + 12, .02), P(cam, t['u'], t['v'] + 14, .1)]
    th = G.orient_out(np.array(base + [tp]), np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)]), np.mean(base, 0) - [0, .03, .03])
    return G.merge([fist, fin, th])
def head(cam, p):
    h = p['head']; s = cam['s']; c = P(cam, h['u'], h['v']); rx, ry, rz = h['rx'] / s, h['ry'] / s, h['rz'] / s
    rings = []
    for lat in (50, 0, -50):
        L = np.radians(lat); pr = ell(8, rx * np.cos(L), rz * np.cos(L), 0)
        rings.append(np.stack([c[0] + pr[:, 0], np.full(8, c[1] + ry * np.sin(L) * 1.08), c[2] + pr[:, 1]], 1))
    return loft(rings, top=c + [0, ry * 1.02, 0], bot=c - [0, ry * 1.02, 0])
def hat_frame(cam, p):
    h = p['hat']; c = P(cam, h['u'], h['v']); R = rot_z(np.radians(h['roll'])) @ rot_x(np.radians(h['pitch'])); return c, R
def hat(cam, p):
    h = p['hat']; s = cam['s']; c, R = hat_frame(cam, p); n = 8
    def ring(y, r, nn=n, ph=0.0, jag=None):
        a = ph + 2 * np.pi * np.arange(nn) / nn; rr = np.full(nn, r) if jag is None else r * jag
        return np.stack([rr * np.cos(a), np.full(nn, y), rr * np.sin(a)], 1)
    W = lambda pts: (np.asarray(pts) @ R.T) + c
    rc, rt, hc = h['rc'] / s, h['rt'] / s, h['hc'] / s
    crown = loft([W(ring(hc, rt)), W(ring(.01, rc))], top='flat')
    # brim: from the crown's foot out to a spiky drooping edge (16 points: 8 long spikes, 8 shorter) - a top and an underside
    m = 16; jag = np.where(np.arange(m) % 2 == 0, 1.0, 1 - h['spike']) * (1 + .06 * np.sin(np.arange(m) * 2.1))
    a = np.pi / 8 * .5 + 2 * np.pi * np.arange(m) / m; rb = h['rb'] / s; dr = h['droop'] / s
    rbz = h['rbz'] / s; side = .2 + .8 * np.cos(a) ** 2        # it droops at the sides, the front edge stays up over the eyes
    edge = np.stack([rb * jag * np.cos(a), -dr * (.6 + .4 * jag) * side * (1 + .25 * np.cos(a + .4)), rbz * jag * np.sin(a)], 1)
    inner = ring(0.0, rc * 1.02, n, np.pi / 8 * .5)
    V = np.vstack([inner, edge]); Ft = []
    for k in range(n):
        Ft += [(k, (k + 1) % n, n + (2 * k + 1) % m), (k, n + (2 * k + 1) % m, n + 2 * k), ((k + 1) % n, n + (2 * k + 2) % m, n + (2 * k + 1) % m)]
    top = G.orient_dir(W(V), np.array(Ft), R @ [0, 1, 0])
    # underside: the same edge to a ring just under the crown, facing down
    V2 = np.vstack([edge - [0, .012, 0], [[0, -.05, 0]]]); F2 = [(k, (k + 1) % m, m) for k in range(m)]
    bot = G.orient_dir(W(V2), np.array(F2), R @ [0, -1, 0])
    # straw fringe under the brim: hanging spikes at the sides and the back of the head (none over the face)
    fr = h['fr'] / s; fd = h['fdrop'] / s; nf = 10; Vf = []; Ff = []
    for k in range(nf):
        a0 = 2 * np.pi * k / nf; a1 = 2 * np.pi * (k + 1) / nf; am = (a0 + a1) / 2
        if np.sin(am) > .3: continue
        o = len(Vf); dd = fd * (1 + .25 * np.sin(k * 1.9)) * (1 - .6 * max(0.0, np.sin(am))) * (1 - .55 * max(0.0, -np.sin(am)))   # shorter at the back
        Vf += [[fr * np.cos(a0), -.03, fr * np.sin(a0)], [fr * np.cos(a1), -.03, fr * np.sin(a1)], [fr * 1.15 * np.cos(am), -.03 - dd, fr * 1.15 * np.sin(am)]]
        Ff.append((o, o + 1, o + 2))
    Vf = np.array(Vf); Ff = np.array(Ff)
    fringe = G.orient_out(W(Vf), Ff, W(np.array([[0, Vf[a][1], 0] for a, b, c in Ff])))
    return dict(crown=crown, brim=G.merge([top, bot]), fringe=fringe)
def scarf(cam, p):
    q = p['scarf']; t = p['torso']; n = 6
    nk = hring(cam, t['u'], t['neck'][0] - 4, t['neck'][1] * 1.12, t['neck'][2] * 1.12, n, t['z'])
    lo = hring(cam, t['u'], t['neck'][0] + 9, t['neck'][1] * 1.3, t['neck'][2] * 1.25, n, t['z'])
    band = loft([nk, lo])
    zf = P(cam, t['u'], t['sh'][0])  # flap on the chest front: lies just outside the shirt's front
    zs = t['sh'][2] / cam['s'] * 1.12; zt = t['hem'][2] / cam['s'] * 1.0
    A = P(cam, q['l'][0], q['l'][1], zs * .9); B = P(cam, q['r'][0], q['r'][1], zs * .9); Tp = P(cam, q['tip'][0], q['tip'][1], zt * 1.08)
    M = (A + B) / 2 + [0, 0, .02]
    flap = G.orient_dir(np.array([A, B, Tp, M]), np.array([(0, 3, 2), (3, 1, 2)]), (0, 0, 1))
    return G.merge([band, flap])
def feather(cam, p):
    q = p['feather']; c, R = hat_frame(cam, p)
    A = P(cam, *q['a'], .25); B = P(cam, *q['b'], .2); C = P(cam, *q['c'], .28)
    V = np.array([A, B, C, A, B, C]); F = np.array([(0, 1, 2), (5, 4, 3)])
    return V, F
def parts_custom(cam, p):
    out = {}
    out['post'] = post(cam, p); out['rope'] = rope(cam, p); out['skirt'] = skirt(cam, p); out['torso'] = torso(cam, p)
    out['sleevel'] = sleeve(cam, p['sleeveL']); out['cuffl'] = cuff(cam, p['cuffL']); out['strawl'] = strawL(cam, p)
    out['sleever'] = sleeve(cam, p['sleeveR']); out['cuffr'] = cuff(cam, p['cuffR']); out['glove'] = glove(cam, p)
    out['head'] = head(cam, p); h = hat(cam, p); out['crown'] = h['crown']; out['brim'] = h['brim']; out['fringe'] = h['fringe']
    out['scarf'] = scarf(cam, p); out['feather'] = feather(cam, p)
    return out
ARM = ('sleever', 'cuffr', 'glove')        # the pointing arm (its own piece on a pivot at the shoulder)
if __name__ == '__main__':
    p = parts_custom(CAM0, PRM0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()))
