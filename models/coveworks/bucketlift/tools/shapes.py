# Faceted game shapes of the bucket lift (fit units = metres at the drawing's scale before sculpt.py rescales the whole so the cage is
# 2.0 m wide; base at y = 0, the post's centre at x = z = 0, the beam reaching out along -x, front = +z). Every builder returns (v, f)
# wound outward. Parameters P (fit.py fits them with the camera):
#  base (still): stones (a lower and an upper footing block, turned bt about the post's axis), grass (two tufts)
#  post (stretches with setTop): the square post from the footing's top to its top block above the beam
#  head (moves up / down with setTop): beam (tapered as drawn), brace, cap (iron band round the post at the beam), capbolt, plate (the
#        iron strap on the beam's front holding the pulley's axle), pbolts (its two bolts: the top bolt and the axle nut)
#  pulley (turns about its axle, along z): flanges (two wooden discs), core (the groove between them)
#  rope (stretches): the main rope from the groove (over the top of the sheave) down to the iron ring
#  cage (rides up and down with setLift): cposts (four corner posts), floor (the bottom tray: bottom rails + floor boards), rails
#        (top), slats (one per side), irons (iron plates on the corners), cbolts, ring (the iron ring), sling (four ropes), knot
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
FACES = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-y': (0, 4, 5, 1), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
def hexa(V, drop=()):
    """a six-faced solid from 8 corners indexed ix*4 + iy*2 + iz (like box); faces in drop are left out"""
    V = np.asarray(V, F32); F = []
    for k, q in FACES.items():
        if k not in drop: F += quad(*q)
    return G.orient_out(V, F, V.mean(0))
def box(x0, x1, y0, y1, z0, z1, drop=()):
    return hexa([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], drop)
def turned(vf, a, c=(0, 0, 0)):
    v, f = vf; c = np.asarray(c, F32); return ((np.asarray(v) - c) @ rot_y(a).T + c).astype(F32), f
def moved(vf, d): v, f = vf; return (np.asarray(v) + np.asarray(d, F32)).astype(F32), f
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
def torus(c, n, R, r, N=8, K=3, ph=0.0):
    """a ring: N segments round the axis n, a K-sided tube of radius r"""
    n = np.asarray(n, np.float64); n /= np.linalg.norm(n); e1 = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    V = []; mids = []
    for i in range(N):
        t = ph + 2 * np.pi * i / N; d = np.cos(t) * e1 + np.sin(t) * e2; m = np.asarray(c) + d * R / np.cos(np.pi / N)
        for k in range(K): s = 2 * np.pi * k / K + np.pi / K; V.append(m + r * (np.cos(s) * d + np.sin(s) * n))
    F = []
    for i in range(N):
        j = (i + 1) % N
        for k in range(K): F += quad(i * K + k, i * K + (k + 1) % K, j * K + (k + 1) % K, j * K + k)
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); rel = cen - c; rel -= np.outer(rel @ n, n)
    mid = c + rel / np.linalg.norm(rel, axis=1, keepdims=True) * R; return G.orient_out(V, F, mid)
def bolt(c, n, r, h, K=4):
    t = np.cross(n, [0, 1, 0]) if abs(n[1]) < .9 else np.array([1., 0, 0]); return G.pyramid(np.asarray(c, np.float64), n, t, r, h, K=K, rot=np.pi / 4)
BLADES = {0: [(.0, 1.0), (1.3, .7), (2.6, .85), (3.9, .65), (5.1, .9)], 1: [(.4, 1.0), (2.0, .75), (3.6, .9), (5.0, .7)]}
def tuft(c, h, sp, blades, lean=.85):
    """a grass tuft as one closed faceted solid (as the sluice's / conch post's)"""
    K = len(blades); c = np.asarray(c, np.float64); V = []
    for ang, hh in blades: V.append(c + np.array([np.sin(ang) * sp * lean, h * hh, np.cos(ang) * sp * lean]))
    for k in range(K):
        a0 = blades[k][0]; a1 = blades[(k + 1) % K][0] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c + np.array([np.sin(am) * sp * .45, -.02, np.cos(am) * sp * .45]))
    V.append(c + np.array([0, h * .3, 0])); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k; F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    return G.orient_out(np.array(V, F32), np.array(F, np.int64), c + np.array([0, h * .12, 0]))
# ---- starting parameters (metres at ~51 px per metre, read off the drawing)
P0 = dict(
    # footing (turned bt about the post's axis): lower block half-sizes / height, upper block
    lbx=.95, lbz=.95, lbh=.95, ubx=.62, ubz=.62, ubh=.55, bt=.35,
    # post
    pw=.32, ptop=6.0,
    # beam: front face at z = bz, back at -bz; top / bottom at the post and at the tip; tip x
    bz=.3, bt0=5.85, bb0=5.2, bt1=5.75, bb1=5.4, bx1=-4.6,
    # brace: on the beam's underside at x = brx, on the post's -x face at y = bry; width (perpendicular), half depth
    brx=-1.9, bry=3.7, brw=.42, brz=.2,
    # iron cap round the post at the beam (outset ct), its bolt
    ct=.05,
    # pulley: centre x / y, z of the front flange's face, flange radius, flange thickness, groove width, groove radius share
    pcx=-2.85, pcy=4.55, pz=.36, pr=.6, pft=.13, pg=.2, prg=.62,
    # plate on the beam's front: centre x, half width
    plx=-2.6, plw=.24,
    # rope radius; ring: centre y, radius, tube radius, turn; knot drop below the ring
    rr=.085, ry=3.55, rR=.27, rt=.065, rturn=-.6, kd=.38,
    # cage: half side, height, post half, rail height, rail depth, slat half width, floor top, irons
    ca=1.0, cH=1.95, cp=.15, crh=.3, crd=.14, csw=.12, cfy=.18, cio=.035, cil=.42,
    cturn=0.0, cy0=0.0)
def frame_parts(P):
    out = {}; pw = P['pw']; bt = P['bt']; ft = P['lbh'] + P['ubh']
    lo = box(-P['lbx'], P['lbx'], 0, P['lbh'], -P['lbz'], P['lbz'], drop=('-y',))
    up = box(-P['ubx'], P['ubx'], P['lbh'], ft, -P['ubz'], P['ubz'], drop=('-y',))
    out['stones'] = G.merge([turned(lo, bt), turned(up, bt)])
    # tufts: one on the lower block's top at its right-front corner, one on the ground off its right-front side
    R = rot_y(bt)
    c1 = R @ np.array([P['lbx'] - .22, P['lbh'], P['lbz'] - .28]); c2 = R @ np.array([P['lbx'] + .12, 0, P['lbz'] - .35])
    out['grass'] = G.merge([tuft(c1, .42, .3, BLADES[0]), tuft(c2, .45, .32, BLADES[1])])
    # post: three rings (foot, the cut below the brace's foot, top) so the code can stretch only its lower length
    ycut = P['bry'] - .35
    V = [];
    for y in (ft, ycut, P['ptop']):
        V += [(-pw, y, -pw), (-pw, y, pw), (pw, y, pw), (pw, y, -pw)]
    F = G.band(0, 4, 4) + G.band(4, 8, 4) + [(8, 9, 10), (8, 10, 11)]
    out['post'] = G.orient_out(np.array(V, F32), np.array(F, np.int64), (0, (ft + P['ptop']) / 2, 0))
    # beam: tapered box from the post's centre to the tip
    bz = P['bz']; x0, x1 = P['bx1'], 0.0
    out['beam'] = hexa([(x0, P['bb1'], -bz), (x0, P['bb1'], bz), (x0, P['bt1'], -bz), (x0, P['bt1'], bz),
                        (x1, P['bb0'], -bz), (x1, P['bb0'], bz), (x1, P['bt0'], -bz), (x1, P['bt0'], bz)], drop=('+x',))
    # brace: a square-ended timber from the beam's underside to the post's -x face, in the beam's middle plane
    yb = beam_bottom(P, P['brx']); a = np.array([P['brx'], yb, 0.]); b = np.array([-pw, P['bry'], 0.])
    d = (b - a) / np.linalg.norm(b - a); nrm = np.array([-d[1], d[0], 0.]); w = P['brw'] / 2; z = P['brz']
    # extend the ends into the beam and the post so they meet them flat
    a2 = a - d * w * 1.2; b2 = b + d * w * 1.2
    C = [a2 - nrm * w, a2 + nrm * w, b2 - nrm * w, b2 + nrm * w]
    out['brace'] = hexa([C[0] + (0, 0, -z), C[0] + (0, 0, z), C[1] + (0, 0, -z), C[1] + (0, 0, z), C[2] + (0, 0, -z), C[2] + (0, 0, z), C[3] + (0, 0, -z), C[3] + (0, 0, z)])
    ct = P['ct']; yb0, yt0 = P['bb0'] - .05, P['bt0'] + .05
    out['cap'] = box(-pw - ct, pw + ct, yb0, yt0, -pw - ct, pw + ct, drop=('+y', '-y'))
    out['capbolt'] = bolt((0, (yb0 + yt0) / 2, pw + ct), np.array([0, 0, 1.]), .1, .08)
    # plate: iron strap down the beam's front face to the pulley's axle (a little proud of the pulley's front flange)
    pz = P['pz']; zf = max(bz, pz) + .045; xl, xr = P['plx'] - P['plw'], P['plx'] + P['plw']
    ytop = beam_top(P, P['plx']) + .04
    out['plate'] = box(xl, xr, P['pcy'] - .2, ytop, zf - .045, zf, drop=('-z',))
    out['pbolts'] = G.merge([bolt((P['plx'], ytop - .32, zf), np.array([0, 0, 1.]), .09, .07),
                             prism((P['pcx'], P['pcy'], zf - .02), (P['pcx'], P['pcy'], zf + .1), .13, 6, np.array([0, 1., 0]), caps=(False, True))])
    # pulley: two flanges and the groove core between them (axle along z)
    r, t, g = P['pr'], P['pft'], P['pg']; c = np.array([P['pcx'], P['pcy'], 0.])
    f1 = prism(c + (0, 0, pz - t), c + (0, 0, pz), r, 8, np.array([0, 1., 0]), caps=(True, True), ph=np.pi / 8)
    f2 = prism(c + (0, 0, pz - t - g - t), c + (0, 0, pz - t - g), r, 8, np.array([0, 1., 0]), caps=(True, True), ph=np.pi / 8)
    out['flanges'] = G.merge([f1, f2])
    out['core'] = prism(c + (0, 0, pz - t - g - .01), c + (0, 0, pz - t + .01), r * P['prg'], 6, np.array([0, 1., 0]), caps=(False, False), ph=np.pi / 6)
    return out
def beam_top(P, x): k = x / P['bx1']; return P['bt0'] + (P['bt1'] - P['bt0']) * k
def beam_bottom(P, x): k = x / P['bx1']; return P['bb0'] + (P['bb1'] - P['bb0']) * k
def rope_x(P): return P['pcx'] - P['pr'] * P['prg'] - P['rr'] * .6
def rope_z(P): return P['pz'] - P['pft'] - P['pg'] / 2
def cage_centre(P): return np.array([rope_x(P), P['cy0'], rope_z(P)])
def cage_parts(P):
    """the cage in its own frame (centre of its foot at the origin), then turned cturn and moved under the ring"""
    a, H, p, rh, rd, sw = P['ca'], P['cH'], P['cp'], P['crh'], P['crd'], P['csw']; out = {}
    q = a - p; posts = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            posts.append(box(sx * q - p, sx * q + p, rh * .5, H, sz * q - p, sz * q + p))      # feet sunk in the bottom tray
    out['cposts'] = G.merge(posts)
    # the bottom: one tray (the bottom rails and the floor boards as one block; its top is the floor Pip stands on)
    out['floor'] = box(-a, a, 0, rh, -a, a)
    rails = []; slats = []
    y0, y1 = H - rh, H
    for s in (-1, 1):
        rails.append(box(-q, q, y0, y1, s * a - rd if s > 0 else -a, s * a if s > 0 else -a + rd))     # along x, at z = +-a
        rails.append(box(s * a - rd if s > 0 else -a, s * a if s > 0 else -a + rd, y0, y1, -q, q))     # along z, at x = +-a
    out['rails'] = G.merge(rails)
    for s in (-1, 1):
        zc = s * (a - rd * .55); slats.append(box(-sw, sw, rh - .02, H - rh + .02, zc - rd * .4, zc + rd * .4))
        xc = s * (a - rd * .55); slats.append(box(xc - rd * .4, xc + rd * .4, rh - .02, H - rh + .02, -sw, sw))
    out['slats'] = G.merge(slats)
    # iron plates on the corners' front / back (z) faces, bottom and top (as drawn: dark plates on the faces turned right in the
    # drawing, bolts on the timber of the other faces); each plate reaches cil along the side from the corner
    o, L = P['cio'], P['cil']; irons = []; bolts = []
    for (y0, y1) in ((.0, rh + .03), (H - rh - .03, H)):
        ym = (y0 + y1) / 2
        for sx in (-1, 1):
            for sz in (-1, 1):
                xa, xb = sorted((sx * a, sx * (a - L))); za, zb = sorted((sz * a, sz * (a + o)))
                irons.append(box(xa, xb, y0, y1, za, zb, drop=('-y', '-z' if sz > 0 else '+z')))
                bolts.append(bolt((sx * (a - L * .45), ym, sz * (a + o)), np.array([0, 0, sz * 1.]), .075, .06, K=3))
                bolts.append(bolt((sx * a, ym, sz * (a - p)), np.array([sx, 0, 0.]), .075, .06, K=3))
    out['irons'] = G.merge(irons); out['cbolts'] = G.merge(bolts)
    R = rot_y(P['cturn']); C = cage_centre(P)
    for k in list(out): v, f = out[k]; out[k] = ((np.asarray(v) @ R.T + C).astype(F32), f)
    # ring, knot, sling (in the model frame)
    rx, rz = rope_x(P), rope_z(P); rc = np.array([rx, P['ry'], rz]); n = rot_y(P['rturn']) @ np.array([0, 0, 1.])
    out['ring'] = torus(rc, n, P['rR'], P['rt'], N=6, K=3)
    kc = rc - (0, P['rR'] + P['kd'] * .5, 0)
    out['knot'] = G.octa(kc, np.eye(3), (P['rr'] * 1.7, P['kd'] * .5 + .05, P['rr'] * 1.7))
    sl = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            top = R @ np.array([sx * (q - .02), H - .02, sz * (q - .02)]) + C
            sl.append(prism(kc + (0, -P['kd'] * .3, 0), top, P['rr'] * .9, 3, np.array([0, 1., 0]) if abs(top[1] - kc[1]) < 1e-3 else np.array([1., 0, 0]), caps=(False, False), ph=np.pi / 2))
    out['sling'] = G.merge(sl)
    return out
def rope_part(P):
    """main rope: straight from inside the ring's top up to the groove's -x tangent, then over the sheave's top (3 bends) in the groove"""
    rx, rz = rope_x(P), rope_z(P); rr = P['rr']; rg = P['pr'] * P['prg'] + rr * .6; cx, cy = P['pcx'], P['pcy']
    bot = np.array([rx, P['ry'] + P['rR'] * .55, rz])
    pts = [bot, np.array([rx, cy, rz])]
    for ang in (np.radians(150), np.radians(115), np.radians(80)):
        pts.append(np.array([cx + rg * np.cos(ang), cy + rg * np.sin(ang), rz]))
    C = np.array(pts); K = 4; V = []
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); e2 = np.array([0, 0, 1.])
    for i in range(len(C)):
        e1 = np.cross(T[i], e2); e1 /= np.linalg.norm(e1)
        for k in range(K): t = 2 * np.pi * k / K; V.append(C[i] + rr * (np.cos(t) * e1 + np.sin(t) * e2))
    F = []
    for i in range(len(C) - 1): F += G.band(i * K, (i + 1) * K, K)
    F += [(len(C) * K - K, len(C) * K - K + k, len(C) * K - K + k + 1) for k in range(1, K - 1)]
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); d2 = ((cen[:, None] - C[None]) ** 2).sum(-1)
    near = C[np.argmin(d2, 1)]; v, f = G.orient_out(V, F, near)
    return {'rope': (v, f)}
def parts(P):
    out = frame_parts(P); out.update(cage_parts(P)); out.update(rope_part(P)); return out
BASE = ['stones', 'grass']
POST = ['post']
HEAD = ['beam', 'brace', 'cap', 'capbolt', 'plate', 'pbolts']
PULLEY = ['flanges', 'core']
ROPE = ['rope']
CAGE = ['cposts', 'rails', 'slats', 'floor', 'irons', 'cbolts', 'ring', 'knot', 'sling']
ORDER = BASE + POST + HEAD + PULLEY + ROPE + CAGE
if __name__ == '__main__':
    p = parts(P0)
    for k in ORDER: print('%-9s %4d tris' % (k, len(p[k][1])))
    print('total', sum(len(f) for v, f in p.values()))
