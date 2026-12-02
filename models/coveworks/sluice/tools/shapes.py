# Faceted game shapes of the sluice gate (fit units: base at y = 0, the gate's front face at z = 0, front = +z, x across the gate;
# sculpt.py scales the whole to 3 m wide). Every builder returns (v, f) wound outward.
# The shapes are built from picture measurements of the K2 drawing (sheet px, M below) and designed depths (Z): each box's front face
# is the drawn front face back-projected onto its own front plane z = zf with the camera of fit.py; its depth runs back from there.
# So the drawn front faces always land where drawn; the camera (yaw, pitch) and the depths decide the drawn top / side faces.
#  static body: stones (two stepped stone piers), beam (the lintel), caps (two timber blocks on top), uprights (two iron gate posts),
#               brackets (iron straps round the beam at the posts), nut (the dark block under the beam), bbolts (two bracket bolts),
#               grass (three tufts on the pier stones)
#  gate (slides up and down): planks (four), bands (two iron straps), gbolts (six bolts), stem (the lifting stem up through the nut)
#  wheel (turns about its axle): rim, spokes (eight), hub, grip (brass collar + wooden crank grip, offset from the axle)
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
S_PX, U0, V0 = 150.0, 260.5, 643.0          # px per fit unit; picture position of the origin (the gate's front-bottom centre)
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
# ---- picture measurements (sheet px): front face left / right edge, front-top edge (at the left corner), front-bottom edge (hung boxes)
M = dict(
    A=(64, 108, 616), B=(108, 170, 621), C=(100, 128, 540), D=(128, 168, 547), E=(128, 168, 493), F=(130, 168, None),
    G=(330, 405, 630), H=(405, 472, 625), J=(350, 400, 556), K=(350, 398, 500), L=(350, 398, None),
    beam=(127, 366, 409, 447), capL=(160, 205, 392), capR=(313, 350, 395), brkL=(160, 190, 411, 451), brkR=(314, 340, 415, 453),
    upL=(168, 190), upR=(322, 343), nut=(243, 295, None, 472), stem=(260, 280),
    planks=[(199, 230, 488), (231, 263, 489), (264, 297, 490), (298, 322, 491)], bands=[(196, 325, 507, 540), (196, 325, 585, 619)],
    gbolts=[(207, 523), (258, 524), (309, 525), (207, 602), (258, 603), (309, 604)], bbolts=[(175, 430), (327, 434)],
    wheel=(408, 450, 63), hub=(420, 447), gripend=(503, 483), tufts=[(106, 604, 'A', .2, .4), (398, 618, 'G', .19, .4), (455, 612, 'H', .13, .22)])
SUPPORT = dict(A=None, B=None, C='A', D='B', E=None, F='E', G=None, H=None, J='G', K=None, L='K')   # what each stone sits on (None = the ground)
SHALLOW = set('ABCH')     # buttress stones that stand out beside the columns: their backs stop just inside the column's front
# ---- designed depths (fit units): front plane zf and depth dz per box (fit.py refines them within bounds)
Z0 = dict(zA=.42, zB=.42, zC=.32, zD=.32, zcol=.24, zG=.42, zH=.34, zJ=.32, back=-.5,
          beam_dz=.17, cap_z0=.075, cap_dz=.27, brk_t=.02, up_zf=.25, up_dz=.41, gate_dz=.14, band_t=.035,
          wd0=.07, wR=.42, wal=.6, wbe=.12, rimw=.065, rimd=.07, hubr=.085, hubl=.12, gripr=.095, gripoff=.21, griplen=.9)
def cam_xy(cam, u, v, zf):
    """(x, y) of the picture point (u, v) on the plane z = zf"""
    th, ph = cam['th'], cam['ph']; c, sn, sp, cp = np.cos(th), np.sin(th), np.sin(ph), np.cos(ph); s, u0, v0 = cam['s'], cam['u0'], cam['v0']
    x = ((u - u0) / s + zf * sn) / c; y = (v0 - v + s * (x * sn * sp + zf * c * sp)) / (s * cp); return x, y
def cam_xz(cam, u, v, y):
    """(x, z) of the picture point (u, v) on the plane y = y"""
    th, ph = cam['th'], cam['ph']; c, sn, sp, cp = np.cos(th), np.sin(th), np.sin(ph), np.cos(ph); s, u0, v0 = cam['s'], cam['u0'], cam['v0']
    # u - u0 = s (x c - z sn);  v - v0 = s (x sn sp - y cp + z c sp)
    A = np.array([[c, -sn], [sn * sp, c * sp]]); b = np.array([(u - u0) / s, (v - v0) / s + y * cp]); x, z = np.linalg.solve(A, b); return x, z
def box(x0, x1, y0, y1, z0, z1, bottom=True):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    if bottom: fc['-y'] = (0, 4, 5, 1)
    for q in fc.values(): F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def boxes(cam, Z):
    """every box of the model as (x0, x1, y0, y1, z0, z1), by name"""
    B = {}; bk = Z['back']
    zf = dict(A=Z['zA'], B=Z['zB'], C=Z['zC'], D=Z['zD'], E=Z['zcol'], F=Z['zcol'], G=Z['zG'], H=Z['zH'], J=Z['zJ'], K=Z['zcol'], L=Z['zcol'])
    # beam: front plane zcol, drawn top and bottom edges
    uL, uR, vT, vB = M['beam']; z1 = Z['zcol']; x0, y1 = cam_xy(cam, uL, vT, z1); _, y0 = cam_xy(cam, uL, vB, z1); x1, _ = cam_xy(cam, uR, vT, z1)
    B['beam'] = (x0, x1, y0, y1, z1 - Z['beam_dz'], z1); beam_y0, beam_y1 = y0, y1
    for n in 'ABCDEFGHJKL':
        uL, uR, vT = M[n]; z = zf[n]; sup = SUPPORT[n]; y0 = 0.0 if sup is None else B[sup][3]
        x0, y1 = cam_xy(cam, uL, vT, z) if vT is not None else (cam_xy(cam, uL, 500, z)[0], beam_y0)
        x1, _ = cam_xy(cam, uR, 500, z); B[n] = (x0, x1, y0, y1, Z['zcol'] - .1 if n in SHALLOW else bk, z)
    # the piers' inner faces meet the iron posts (the posts stand in the piers' gate grooves)    # brackets: straps round the beam at the posts (a little bigger than the beam section)
    t = Z['brk_t']
    for n in ('brkL', 'brkR'):
        uL, uR, vT, vB = M[n]; z = Z['zcol'] + t; x0, _ = cam_xy(cam, uL, vT, z); x1, _ = cam_xy(cam, uR, vT, z)
        B[n] = (x0, x1, beam_y0 - t, beam_y1 + t, B['beam'][4] - t, z)
    for n, br in (('capL', 'brkL'), ('capR', 'brkR')):
        uL, uR, vT = M[n]; z0 = Z['cap_z0']; z = z0 + Z['cap_dz']; x0, y1 = cam_xy(cam, uL, vT, z); x1, _ = cam_xy(cam, uR, vT, z)
        B[n] = (x0, x1, B[br][3], y1, z0, z)
    for n in ('upL', 'upR'):
        uL, uR = M[n]; z = Z['up_zf']; x0, _ = cam_xy(cam, uL, 550, z); x1, _ = cam_xy(cam, uR, 550, z)
        B[n] = (x0, x1, 0.0, beam_y1, z - Z['up_dz'], z)
    for n in 'DEF': B[n] = B[n][:1] + (B['upL'][0] + .01,) + B[n][2:]
    for n in 'GJKL': B[n] = (min(B[n][0], B['upR'][1] - .01),) + B[n][1:]
    xR = wheel_corner_x(cam, Z)
    for n in 'KL': B[n] = B[n][:1] + (xR,) + B[n][2:]
    uL, uR, _, vB = M['nut']; z = Z['zcol'] - .02; x0, y0 = cam_xy(cam, uL, vB, z); x1, _ = cam_xy(cam, uR, vB, z)
    B['nut'] = (x0, x1, y0, beam_y0 + .01, B['beam'][4], z)
    # gate planks (front face z = 0), into the post grooves at both ends
    gz0 = -Z['gate_dz']; xin_l = B['upL'][1] - .05; xin_r = B['upR'][0] + .05; gap = 0.0       # the planks butt together (the drawn dark joints are painted)
    for i, (uL, uR, vT) in enumerate(M['planks']):
        x0, y1 = cam_xy(cam, uL, vT, 0.0); x1, _ = cam_xy(cam, uR, vT, 0.0)
        if i == 0: x0 = min(x0, xin_l)
        if i == 3: x1 = max(x1, xin_r)
        B['plank%d' % i] = (x0 + (gap if i else 0), x1 - (gap if i < 3 else 0), 0.0, y1, gz0, 0.0)
    for i, (uL, uR, vT, vB) in enumerate(M['bands']):
        x0, y1 = cam_xy(cam, uL, vT, Z['band_t']); _, y0 = cam_xy(cam, uL, vB, Z['band_t']); x1, _ = cam_xy(cam, uR, vT, Z['band_t'])
        B['band%d' % i] = (max(x0, B['upL'][1] - .04), min(x1, B['upR'][0] + .04), y0, y1, -.01, Z['band_t'])
    uL, uR = M['stem']; x0, _ = cam_xy(cam, uL, 480, .1); x1, _ = cam_xy(cam, uR, 480, .1)
    gtop = min(B['plank%d' % i][3] for i in range(4))
    B['stem'] = (x0, x1, gtop - .05, beam_y1 - .012, -.06, .15)
    return B
def bolt(c, n, r, h):
    """a round-headed bolt as a low four-sided pyramid standing on a face (normal n)"""
    t = np.cross(n, [0, 1, 0]) if abs(n[1]) < .9 else np.array([1., 0, 0]); return G.pyramid(np.asarray(c, np.float64), n, t, r, h, K=4, rot=np.pi / 4)
BLADES = {0: [(.0, 1.0), (1.0, .7), (2.1, .85), (3.2, .6), (4.3, .9), (5.3, .65)], 1: [(.4, 1.0), (1.4, .75), (2.5, .9), (3.6, .6), (4.6, .85), (5.5, .7)],
          2: [(.6, 1.0), (2.2, .8), (3.8, .7), (5.2, .85)]}
def tuft(c, h, sp, blades, lean=.85):
    """a grass tuft as one closed faceted solid: K blades, each an outer leaf face from two ground points up to the leaning blade
    tip, and two inner faces from the tip to the tuft's low centre top (as the conch post's)"""
    K = len(blades); c = np.asarray(c, np.float64); V = []
    for ang, hh in blades: V.append(c + np.array([np.sin(ang) * sp * lean, h * hh, np.cos(ang) * sp * lean]))
    for k in range(K):
        a0 = blades[k][0]; a1 = blades[(k + 1) % K][0] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c + np.array([np.sin(am) * sp * .45, -.02, np.cos(am) * sp * .45]))
    V.append(c + np.array([0, h * .3, 0])); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k; F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    return G.orient_out(np.array(V, F32), np.array(F, np.int64), c + np.array([0, h * .12, 0]))
def wheel_frame(Z):
    al, be = Z['wal'], Z['wbe']; a = np.array([np.cos(al) * np.cos(be), np.sin(be), np.sin(al) * np.cos(be)])   # axle, pointing out (+x, a little +z and up)
    e1 = np.cross([0, 1, 0], a); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1); return a, e1, e2                 # e2 ~ up in the wheel's plane
def wheel_corner_x(cam, Z):
    """x of the right column's outer face: the wheel's centre (drawn) sits wd0 along the axle off the column's front-right corner"""
    a, _, _ = wheel_frame(Z); th = cam['th']; zc = Z['zcol'] + a[2] * Z['wd0']; u = M['wheel'][0]
    return ((u - cam['u0']) / cam['s'] + zc * np.sin(th)) / np.cos(th) - a[0] * Z['wd0']
def wheel_centre(cam, Z):
    a, _, _ = wheel_frame(Z); zc = Z['zcol'] + a[2] * Z['wd0']; u, v, _ = M['wheel']; x, y = cam_xy(cam, u, v, zc); return np.array([x, y, zc])
def ring_solid(c, a, e1, e2, r_out, r_in, d, N, ph=0.0):
    """a flat ring (the wheel's rim): N segments, rectangular section r_in..r_out by d along the axle"""
    V = []
    for k in range(N):
        t = ph + 2 * np.pi * k / N; dr = np.cos(t) * e1 + np.sin(t) * e2
        for rr, dd in ((r_out, d / 2), (r_out, -d / 2), (r_in, -d / 2), (r_in, d / 2)): V.append(c + dr * rr / np.cos(np.pi / N) + a * dd)
    F = []
    for k in range(N):
        j = (k + 1) % N
        for q in range(4): F += quad(4 * k + q, 4 * k + (q + 1) % 4, 4 * j + (q + 1) % 4, 4 * j + q)
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1)
    rel = cen - c; ax = rel @ a; rad = rel - ax[:, None] * a; rn = np.linalg.norm(rad, axis=1, keepdims=True); mid = c + rad / rn * (r_out + r_in) / 2     # the rim's core circle
    return G.orient_out(V, F, mid)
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
def wheel(cam, Z):
    c = wheel_centre(cam, Z); a, e1, e2 = wheel_frame(Z); R = Z['wR']; rw, rd = Z['rimw'], Z['rimd']; out = {}
    out['rim'] = ring_solid(c, a, e1, e2, R, R - rw, rd, 12, ph=np.pi / 12)
    sp = []
    for k in range(8):
        t = np.pi / 8 + 2 * np.pi * k / 8; dr = np.cos(t) * e1 + np.sin(t) * e2
        sp.append(prism(c + dr * (Z['hubr'] * .6), c + dr * (R - rw * .6), .026, 3, a, caps=(False, False), ph=np.pi / 2))
    out['spokes'] = G.merge(sp)
    out['hub'] = prism(c - a * (Z['wd0'] + .06), c + a * Z['hubl'], Z['hubr'], 6, e2, caps=(False, True))     # axle stub from inside the column + hub
    g0 = c - e2 * Z['gripoff']; L = Z['griplen']
    col = prism(g0 + a * .01, g0 + a * .2, Z['gripr'] * .78, 6, e2, caps=(False, False))
    grip = prism(g0 + a * .2, g0 + a * L, Z['gripr'] * .92, 6, e2, caps=(True, True), r1=Z['gripr'])
    out['grip'] = G.merge([col, grip])
    return out, c, a
def parts(cam, Z):
    B = boxes(cam, Z); out = {}
    st = [box(*B[n], bottom=SUPPORT[n] is not None) for n in 'ABCDEFGHJKL']; out['stones'] = G.merge(st)
    out['beam'] = box(*B['beam']); out['caps'] = G.merge([box(*B['capL']), box(*B['capR'])])
    out['uprights'] = G.merge([box(*B['upL'], bottom=False), box(*B['upR'], bottom=False)])
    out['brackets'] = G.merge([box(*B['brkL']), box(*B['brkR'])]); out['nut'] = box(*B['nut'])
    bb = []
    for u, v in M['bbolts']:
        z = B['brkL'][5]; x, y = cam_xy(cam, u, v, z); bb.append(bolt((x, y, z), np.array([0, 0, 1.]), .04, .035))
    out['bbolts'] = G.merge(bb)
    tf = []
    for k, (u, v, on, h, spr) in enumerate(M['tufts']):
        y = B[on][3]; x, z = cam_xz(cam, u, v, y); z = min(z, B[on][5] - .04); tf.append(tuft((x, y, z), h, spr, BLADES[k]))
    out['grass'] = G.merge(tf)
    out['planks'] = G.merge([box(*B['plank%d' % i]) for i in range(4)])
    out['bands'] = G.merge([box(*B['band%d' % i]) for i in range(2)])
    gb = []
    for u, v in M['gbolts']:
        z = Z['band_t']; x, y = cam_xy(cam, u, v, z); gb.append(bolt((x, y, z), np.array([0, 0, 1.]), .036, .03))
    out['gbolts'] = G.merge(gb); out['stem'] = box(*B['stem'])
    w, c, a = wheel(cam, Z); out.update(w)
    return out, B, (c, a)
STATIC = ['stones', 'beam', 'caps', 'uprights', 'brackets', 'nut', 'bbolts', 'grass']
GATE = ['planks', 'bands', 'gbolts', 'stem']
WHEEL = ['rim', 'spokes', 'hub', 'grip']
CAM0 = dict(th=np.radians(20), ph=np.radians(14), s=S_PX, u0=U0, v0=V0)
if __name__ == '__main__':
    p, B, (c, a) = parts(CAM0, Z0)
    for k, (v, f) in p.items(): print('%-9s %4d tris' % (k, len(f)))
    print('total', sum(len(f) for v, f in p.values()), 'wheel centre', np.round(c, 3), 'axle', np.round(a, 3))
    for n, b in B.items(): print(n, np.round(b, 3))
