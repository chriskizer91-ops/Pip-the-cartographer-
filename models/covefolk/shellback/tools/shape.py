# Shellback's shapes (metres, model frame of views.py). Organic parts are inside-positive fields (meshed by marching cubes in
# sculpt.py); the deck, rail, mast, lantern, pennant, crate, blanket roll, straps and buckles are exact faceted meshes.
# Sizes were measured from the four drawings (top view: 153 px per metre, 3.5 m nose to tail; front / side views: ~200 px per metre)
# and refined against the outlines in fitcam.py (out/shape.json overrides the defaults below).
import numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import prims as P
F32 = np.float32
D = '/home/claude/work/models/covefolk/shellback/'
S0 = dict(
    # shell (carapace): superellipse plan (half sizes ax, az, centre zc, exponent pn); rim height yr (+ front lift kf, back drop kb);
    # dome top yt; dome profile exponents da, db; underside drop th
    ax=1.18, az=1.25, zc=-.03, pn=2.3, yr=.52, kf=.26, kb=.07, yt=1.24, da=2.2, db=1.5, th=.08,
    # body (cream): superellipsoid centre (0, by, bz), half sizes bx, bh, bl, exponent be (cut flat at y = 0)
    by=.42, bz=.12, bx=.86, bh=.46, bl=1.0, be=2.4,
    # head: ellipsoid centre (0, hy, hz) half sizes hx, hh, hl; snout (narrower, lower, forward); neck from inside the body to the head
    hy=.74, hz=1.45, hx=.50, hh=.32, hl=.38, sy=.68, sz=1.66, sx=.36, sh=.22, sl=.20, ny=.62, nz=.95, nr=.30,
    # front flippers (+x side; mirrored): root, tip, max chord W, root thickness T, roll
    frx=.55, fry=.40, frz=.72, ftx=1.43, fty=.06, ftz=.05, fW=.56, fT=.15, froll=.10,
    # rear flippers
    rrx=.60, rry=.36, rrz=-.60, rtx=1.10, rty=.05, rtz=-1.28, rW=.42, rT=.12, rroll=.15,
    # tail
    tly=.36, tlz0=-1.02, tlz1=-1.47, tlr=.20,
    # deck (octagon, flats facing the axes), posts, rail
    dR=.88, dT=1.30, dH=.10, pR=.80, pw=.14, ph=.22, cw=.19, chh=.06, rope=.028, ry=.16, sag=.05,
    # mast + arm + brace, lantern, pennant
    mx=-.06, mz=.52, mw=.12, mt=2.20, az1=1.12, aw=.11, lz=1.05, ly0=1.55, ly1=1.96, lw=.20, pz=-.33, py0=1.66, py1=2.04, pty=1.80,
    # crate, blanket roll
    cx=-.36, cz=-.27, cs=.46, ch=.38, bkx=.39, bkz=-.39, bkr=.15, bkl=.60, bka=-2.63,
    # straps (bearings in degrees from +z towards +x), strap width / thickness, buckle plan radius
    sw=.16, st=.03, bR=1.06)
def params():
    p = dict(S0)
    if os.path.exists(D + 'out/shape.json'): p.update(json.load(open(D + 'out/shape.json')))
    return derive(p)
FIXED = dict(yr=.56, th=.08, by=.40, bh=.42, mt=2.08, az1=.97, lw=.15, dH=.07)     # dH: a thin plank platform, as drawn     # measured (see the notes in fitcam.py), not fitted
def derive(p):
    p.update(FIXED); p['yt'] = p['dT'] - p['dH'] + .03       # the dome's crown sits just into the deck's underside
    return p
# ---------------------------------------------------------------- organic fields
def shell_rim(q, z):
    t = (z - q['zc']) / q['az']; return q['yr'] + q['kf'] * np.clip(t, 0, 1) ** 2 - q['kb'] * np.clip(-t, 0, 1) ** 2
def shell_rho(q, x, z):
    return ((np.abs(x) / q['ax']) ** q['pn'] + (np.abs(z - q['zc']) / q['az']) ** q['pn']) ** (1 / q['pn'])
def shell_top(q, x, z):
    rho = np.clip(shell_rho(q, x, z), 0, 1); yr = shell_rim(q, z)
    return yr + (q['yt'] - yr) * (1 - rho ** q['da']) ** (1 / q['db'])
def shell(q):
    def f(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; rho = shell_rho(q, x, z); yr = shell_rim(q, z)
        top = yr + (q['yt'] - yr) * np.clip(1 - np.clip(rho, 0, 1) ** q['da'], 0, 1) ** (1 / q['db'])
        bot = yr - q['th']
        return np.minimum(np.minimum(top - y, y - bot), (1 - rho) * min(q['ax'], q['az']) * .5)
    return f
def body(q):
    def f(p):
        a = np.abs(p[..., 0]) / q['bx']; b = np.abs(p[..., 1] - q['by']) / q['bh']; c = np.abs(p[..., 2] - q['bz']) / q['bl']
        e = (a ** q['be'] + b ** q['be'] + c ** q['be']) ** (1 / q['be'])
        return np.minimum((1 - e) * q['bh'], p[..., 1])
    return f
def head(q):
    def f(p):
        h = P.ellip(p, (0, q['hy'], q['hz']), (q['hx'], q['hh'], q['hl']))
        s = P.ellip(p, (0, q['sy'], q['sz']), (q['sx'], q['sh'], q['sl']))
        n = P.pcone(p, (0, q['ny'], q['nz'] - .5), (0, q['ny'] + .05, q['nz'] + .35), q['nr'], q['nr'] * .95, 12)
        return np.maximum(np.maximum(h, s), n)
    return f
def paddle(root, tip, W, T, roll, side=1):
    root = np.asarray(root, F32); tip = np.asarray(tip, F32); a = tip - root; L = float(np.linalg.norm(a)); a = a / L
    c = np.cross(a, (0, 1., 0)); c /= np.linalg.norm(c); n = np.cross(c, a)
    cr, sr = np.cos(roll * side), np.sin(roll * side); c, n = c * cr + n * sr, -c * sr + n * cr
    def f(p):
        d = p - root; s = d @ a; t = s / L; q1 = d @ c; q2 = d @ n
        tc = np.clip(t, 0, 1)
        hw = W / 2 * np.where(tc < .38, .62 + .38 * np.sin(np.pi / 2 * tc / .38), np.sqrt(np.clip(1 - np.clip((tc - .38) / .62, 0, 1) ** 2.4, 0, 1)))
        ht = T / 2 * (1 - .62 * tc)
        e = np.sqrt((q1 / np.maximum(hw, 1e-3)) ** 2 + (q2 / ht) ** 2)
        return np.minimum(np.minimum((1 - e) * ht, np.minimum(s + .02, L - s)), p[..., 1] - .004)     # flat where it rests on the ground
    return f
def flippers(q):
    out = {}
    for sd, nm in ((1, 'L'), (-1, 'R')):
        out['ffl' + nm] = paddle((sd * q['frx'], q['fry'], q['frz']), (sd * q['ftx'], q['fty'], q['ftz']), q['fW'], q['fT'], q['froll'], sd)
        out['rfl' + nm] = paddle((sd * q['rrx'], q['rry'], q['rrz']), (sd * q['rtx'], q['rty'], q['rtz']), q['rW'], q['rT'], q['rroll'], sd)
    return out
def tail(q):
    def f(p):
        g = P.eprism(p, (0, q['tly'], q['tlz0']), (0, q['tly'] - .06, q['tlz1']), (q['tlr'], q['tlr'] * .5), (.025, .015), 8, hint=(0, 1., 0))
        return g
    return f
def organic(q):
    """name -> (field, bbox lo, bbox hi)"""
    F = {'shell': (shell(q), (-q['ax'] - .05, q['yr'] - q['th'] - .1, q['zc'] - q['az'] - .05), (q['ax'] + .05, q['yt'] + .05, q['zc'] + q['az'] + .05)),
         'body': (body(q), (-q['bx'] - .05, -.01, q['bz'] - q['bl'] - .05), (q['bx'] + .05, q['by'] + q['bh'] + .05, q['bz'] + q['bl'] + .05)),
         'head': (head(q), (-q['hx'] - .1, q['ny'] - q['nr'] - .1, q['nz'] - .6), (q['hx'] + .1, q['hy'] + q['hh'] + .1, max(q['hz'] + q['hl'], q['sz'] + q['sl']) + .05)),
         'tail': (tail(q), (-q['tlr'] - .05, q['tly'] - q['tlr'] - .1, q['tlz1'] - .05), (q['tlr'] + .05, q['tly'] + q['tlr'], q['tlz0'] + .05))}
    for k, fn in flippers(q).items():
        r = 'f' if k[0] == 'f' else 'r'; sd = 1 if k.endswith('L') else -1
        A = np.array((sd * q[r + 'rx'], q[r + 'ry'], q[r + 'rz'])); B = np.array((sd * q[r + 'tx'], q[r + 'ty'], q[r + 'tz'])); m = q[r + 'W'] * .6 + .05
        F[k] = (fn, tuple(np.minimum(A, B) - m), tuple(np.maximum(A, B) + m))
    return F
# ---------------------------------------------------------------- exact props
def octo(r, n=8, rot=np.pi / 8):
    return [(r * np.sin(rot + 2 * np.pi * k / n), r * np.cos(rot + 2 * np.pi * k / n)) for k in range(n)]
def prism(xz, y0, y1, bottom=True):
    """vertical prism over a convex polygon xz (list of (x, z))"""
    n = len(xz); v = [(x, y0, z) for x, z in xz] + [(x, y1, z) for x, z in xz]; f = []
    for k in range(n):
        j = (k + 1) % n; f += [(k, j, n + j), (k, n + j, n + k)]
    for k in range(1, n - 1):
        f.append((n, n + k, n + k + 1))
        if bottom: f.append((0, k + 1, k))
    v = np.array(v, F32); c = v.mean(0); return P.orient(v, np.array(f, np.int32), c)
def walls(xz, y0, y1):
    v, f = prism(xz, y0, y1, bottom=False); n = len(xz); return v, f[:2 * n]
def tube(pts, r, n=6, closed=False):
    pts = np.asarray(pts, F32); ms = []; m = len(pts) if closed else len(pts) - 1
    for i in range(m):
        a = pts[i]; b = pts[(i + 1) % len(pts)]; L = float(np.linalg.norm(b - a))
        ms.append(P.lathe(a, b - a, [(-r * .5, r), (L + r * .5, r)], n, cap0=not closed and i == 0, cap1=not closed and i == m - 1))
    return P.merge(*ms)
def ribbon(pts, nrm, w, t):
    """a flat strap of width w and thickness t along pts, lying on a surface with normals nrm (closed box section)"""
    pts = np.asarray(pts, F32); nrm = np.asarray(nrm, F32); n = len(pts); V = []; Fc = []
    for i in range(n):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg); s = np.cross(tg, nrm[i]); s /= np.linalg.norm(s)
        for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1)): V.append(pts[i] + s * a * w / 2 + nrm[i] * b * t)
    for i in range(n - 1):
        for k in range(1, 4):      # sides and top; the face against the shell is left out (never seen)
            j = (k + 1) % 4; A, B, C, Dd = 4 * i + k, 4 * i + j, 4 * (i + 1) + j, 4 * (i + 1) + k; Fc += [(A, B, C), (A, C, Dd)]
    V = np.array(V, F32); Fc = np.array(Fc, np.int32)
    # orient each face outward from the local centre line
    cen = V[Fc].mean(1); idx = np.clip(np.round(np.arange(len(Fc)) * 0), 0, 0)
    seg_i = np.clip(Fc.min(1) // 4, 0, n - 1); mid = pts[seg_i] + nrm[seg_i] * t / 2
    nn = np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]]); bad = (nn * (cen - mid)).sum(1) < 0; Fc[bad] = Fc[bad][:, ::-1]
    return V, Fc
def shell_point(q, x, z, lift=0.):
    y = shell_top(q, x, z); e = 1e-3
    gx = (shell_top(q, x + e, z) - shell_top(q, x - e, z)) / (2 * e); gz = (shell_top(q, x, z + e) - shell_top(q, x, z - e)) / (2 * e)
    n = np.array((-gx, 1., -gz)); n /= np.linalg.norm(n); return np.array((x, y, z)) + n * lift, n
def strap_path(q, bearing, k=7):
    """from under the deck edge, down the dome along a meridian to the rim, round the rim's edge and in under it"""
    b = np.radians(bearing); dx, dz = np.sin(b), np.cos(b)
    # plan radius where the meridian reaches rho = .985
    rs = np.linspace(0, 3, 3001); rho = shell_rho(q, rs * dx, rs * dz + q['zc']); rmax = rs[np.argmax(rho > .985)]
    pts = []; nrm = []
    for r in np.linspace(q['dR'] * .78, rmax, k):
        x, z = r * dx, r * dz + q['zc'] * 0; p, n = shell_point(q, x, z); pts.append(p); nrm.append(n)
    p_end = pts[-1]; out = np.array((dx, 0, dz)); yr = shell_rim(q, p_end[2])
    for a in np.linspace(.3, 1, 3) * np.pi / 2 * 1.9:       # wrap round the rim edge (radius ~ half the rim thickness + a little)
        rr = q['th'] * .75 + .02; c = np.array((p_end[0], yr - q['th'] * .5, p_end[2])) - out * rr * .3
        p = c + out * rr * np.cos(a - np.pi / 2 * .2) + np.array((0, 1, 0)) * rr * np.sin(np.pi / 2 - a + .3)
        pts.append(p); nrm.append(out * np.cos(a * .9) + np.array((0, 1., 0)) * np.sin(np.pi / 2 - a * .9) * .5)
    pe = pts[-1]
    for s in (.14,):
        pts.append(pe - out * s + np.array((0, -.005, 0))); nrm.append(np.array((0, -1., 0)))
    nrm = [n / np.linalg.norm(n) for n in nrm]
    return np.array(pts, F32), np.array(nrm, F32)
BEARINGS = (-45., 45., 135., -135.)
def buckle(c, nrm, up, w, h, bar, t):
    """square buckle frame lying on a surface: outer w x h, bar width, thickness t (top face + outer and inner walls)"""
    n_ = np.asarray(nrm, F32); n_ /= np.linalg.norm(n_); u = np.asarray(up, F32) - n_ * (np.asarray(up, F32) @ n_); u /= np.linalg.norm(u); s = np.cross(u, n_)
    c = np.asarray(c, F32) - n_ * t * .4
    o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]; i = [(a - np.sign(a) * bar, b - np.sign(b) * bar) for a, b in o]
    V_ = []
    for ring_ in (o, i):
        for z_ in (0., t):
            for a, b in ring_: V_.append(c + s * a + u * b + n_ * z_)
    V_ = np.array(V_, F32)   # 0-3 outer bottom, 4-7 outer top, 8-11 inner bottom, 12-15 inner top
    F_ = []
    for k in range(4):
        j = (k + 1) % 4
        F_ += [(4 + k, 4 + j, 12 + j), (4 + k, 12 + j, 12 + k)]           # top
        F_ += [(k, j, 4 + j), (k, 4 + j, 4 + k)]                          # outer wall
        F_ += [(8 + j, 8 + k, 12 + k), (8 + j, 12 + k, 12 + j)]           # inner wall
    F_ = np.array(F_, np.int32)
    nn = np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]); cen = V_[F_].mean(1)
    want = np.zeros_like(nn); want[:8] = n_; 
    for k in range(4):
        e = (V_[4 + (k + 1) % 4] + V_[4 + k]) / 2 - (c + n_ * t); want[8 + 6 * 0:] = want[8:]
    rad = cen - (c + n_ * t / 2); rad -= np.outer(rad @ n_, n_)
    outer = np.zeros(len(F_), bool); inner = np.zeros(len(F_), bool); top = np.zeros(len(F_), bool)
    for k in range(4): top[6 * k:6 * k + 2] = True; outer[6 * k + 2:6 * k + 4] = True; inner[6 * k + 4:6 * k + 6] = True
    want = np.where(top[:, None], n_[None], np.where(outer[:, None], rad, -rad))
    bad = (nn * want).sum(1) < 0; F_[bad] = F_[bad][:, ::-1]
    return V_, F_
def props(q):
    """name -> (v, f) exact low meshes"""
    O = {}; dT = q['dT']; y0 = dT - q['dH']
    O['deck'] = prism(octo(q['dR'], 16, np.pi / 16), y0, dT)       # a round plank disc (16 facets)
    posts = []
    for x, z in octo(q['pR']):
        a = np.arctan2(x, z); ca, sa = np.cos(a), np.sin(a)
        sq = lambda h: [(x + (ca * i - sa * j) * h * 0 + i * h, z + j * h) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        hw = q['pw'] / 2; hc = q['cw'] / 2
        posts.append(walls([(x + i * hw, z + j * hw) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], y0 - .02, dT + q['ph'] - q['chh']))
        posts.append(prism([(x + i * hc, z + j * hc) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], dT + q['ph'] - q['chh'], dT + q['ph']))
    O['posts'] = P.merge(*posts)
    # rail rope: through the posts near their tops, sagging between them
    pts = []; PP = octo(q['pR'])
    for k in range(8):
        a = np.array(PP[k]); b = np.array(PP[(k + 1) % 8])
        for t in (0., 1 / 3, 2 / 3):     # the rope runs post to post (just inside their centres), sagging between them
            xz = (a + (b - a) * t); xz = xz / np.linalg.norm(xz) * (np.linalg.norm(xz) - .03)
            s = 4 * t * (1 - t); pts.append((xz[0], dT + q['ry'] - q['sag'] * s, xz[1]))
    O['rail'] = tube(pts, q['rope'], 6, closed=True)
    # mast, arm, brace, foot block, lashings
    mx, mz, mw = q['mx'], q['mz'], q['mw'] / 2
    sqp = lambda cx, cz, h: [(cx - h, cz - h), (cx + h, cz - h), (cx + h, cz + h), (cx - h, cz + h)]
    mast = prism(sqp(mx, mz, mw), dT - .02, q['mt'])
    foot = prism(sqp(mx, mz, .11), dT - .02, dT + .10)
    aw = q['aw'] / 2; arm = P.box((mx - aw, q['mt'] - .11, mz - .10), (mx + aw, q['mt'] - .005, q['az1']))
    br0 = np.array((mx, q['mt'] - .42, mz + mw)); br1 = np.array((mx, q['mt'] - .11, mz + .30))
    brace = P.lathe(br0, br1 - br0, [(0, .045), (float(np.linalg.norm(br1 - br0)), .045)], 4, spin=np.pi / 4, hint=(1, 0, 0))
    lash1 = P.lathe((mx, q['mt'] - .058, q['lz'] + .05), (0, 0, 1), [(-.04, aw + .022), (.04, aw + .022)], 6, cap0=False, cap1=False)
    lash2 = P.lathe((mx, q['mt'] - .14, mz), (0, 1, 0), [(-.06, mw + .022), (.06, mw + .022)], 6, cap0=False, cap1=False)
    O['mast'] = P.merge(mast, foot, arm, brace)
    O['lash'] = P.merge(lash1, lash2)
    # lantern (hangs from the arm end; its own piece so it can swing): ring, cap, glass, frame posts, base
    lx, lz = mx, q['lz']; l0, l1 = q['ly0'], q['ly1']; lw = q['lw'] / 2; yb, yg = l0 + .05, l1 - .085
    ring = P.torus((lx, l1 + .03, lz), (1, 0, 0), .03, .01, 6, 3, hint=(0, 1, 0))
    hook = P.lathe((lx, l1 + .055, lz), (0, 1, 0), [(0, .012), (q['mt'] - .11 - l1 - .05, .012)], 4)
    cap = P.lathe((lx, yg, lz), (0, 1, 0), [(0, .115 * 1.41), (.02, .115 * 1.41), (.085, .04 * 1.41), (.085, 0)], 4, spin=np.pi / 4, cap0=True, cap1=False)
    glass = prism(sqp(lx, lz, lw), yb, yg + .005)
    base = prism(sqp(lx, lz, lw * 1.3), l0, yb)
    O['lamp'] = P.merge(ring, hook, cap, base)
    O['glass'] = glass
    # pennant: a triangle on the mast, pointing back (towards the tail), as two faces (double-sided material)
    v = np.array([(mx, q['py1'], mz - mw), (mx + .12, q['pty'] - .02, q['pz']), (mx + .2, q['py0'] + .06, mz - mw)], F32)   # tilted: seen from the side and from above
    O['pennant'] = (v, np.array([(0, 2, 1)], np.int32))      # faces +x (the side drawing); drawn double-sided
    # crate
    O['crate'] = P.box((q['cx'] - q['cs'] / 2, dT, q['cz'] - q['cs'] / 2), (q['cx'] + q['cs'] / 2, dT + q['ch'], q['cz'] + q['cs'] / 2))
    # blanket roll (axis in the deck plane, bearing bka radians from +z)
    a = np.array((np.sin(q['bka']), 0, np.cos(q['bka'])), F32); c = np.array((q['bkx'], dT + q['bkr'], q['bkz']), F32)
    O['blanket'] = P.lathe(c - a * q['bkl'] / 2, a, [(0, q['bkr'] * .96), (.02, q['bkr']), (q['bkl'] - .02, q['bkr']), (q['bkl'], q['bkr'] * .96)], 10)
    # straps + buckles
    st = []; bk = []
    for b in BEARINGS:
        pts, nrm = strap_path(q, b); st.append(ribbon(pts, nrm, q['sw'], q['st']))
        bb = np.radians(b); p, n = shell_point(q, q['bR'] * np.sin(bb), q['bR'] * np.cos(bb), q['st'] + .005)
        up = np.array((np.sin(bb), 0, np.cos(bb)))       # the buckle's long side runs along the strap
        bk.append(buckle(p, n, up, .25, .21, .05, .035))
    O['straps'] = P.merge(*st); O['buckles'] = P.merge(*bk)
    return O
