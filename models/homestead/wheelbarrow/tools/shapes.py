# Faceted game shapes of the wheelbarrow (K3 farm kit, middle row right): a flared plank tray with a thick top rim, two shafts
# (a straight rail from the axle under the tray, then a handle sitting on its back end, both handles with an iron band), two
# raked legs with a low brace each, and the spoked wheel (iron-tyred wooden rim, six spokes, iron hub on the axle between the rails).
# Model frame: base at y = 0, wheel at the front (+z), handles at the back (-z), centred on the footprint, 1 unit = 1 m.
# The numbers below are "design metres", read off the drawing through the nominal camera (yaw 54 deg, pitch 20 deg, 300 px per
# design metre; picture points back-projected onto the planes x = const of each part). The whole is then scaled by SC so the
# barrow is 1.5 m long from the tyre's front to the handle ends (the card's size), and moved so its footprint is centred.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
P0 = dict(R=.227, Rin=.163, ww=.11,                 # tyre outer radius, rim inner radius, tyre width (axle at y = R, z = 0)
          hubr=.055, hubx=.17,                       # hub radius, hub half length (into the rails)
          spr=.02,                                   # spoke radius (three-sided)
          xr=.21, rw=.08, rh=.115, zf=.05, zrb=-.84, # rails: centre x, width, height, front end z, back end z (centre at axle height)
          yh0=.30, zh0=-.78, yh1=.355, zh1=-1.46, hw=.072, hh=.085,   # handles: front (y, z), end (y, z), width, height
          zband=-1.245, bl=.09, bt=.011,              # iron bands: centre z, length, thickness
          hwt=.265, zft=-.07, zbt=-.86, yt=.55,      # tray top rim outer: half width, front z, back z, height
          hwb=.20, zfb=-.25, zbb=-.80,               # tray bottom outer: half width, front z, back z (sits on the rails)
          rimw=.05, rimh=.07, rimo=.025, wt=.035,    # rim top width, rim band height, how far the rim stands out, wall thickness
          zl=-.74, xlf=.25, zlf=-.70, lw=.085,       # legs: top z (under the rail), foot x and z, section
          bx0=.0, by0=.29, bz0=-.43, byf=.03,        # braces: from under the tray (x, y, z) to the leg's inner side at height byf
          sty=.05, stz=-.89)                         # back struts: from the leg (height sty) up to the handle's underside at z = stz
SPOKES = 6
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def ring4(hx, z0, z1, y, x0=0.0):
    return np.array([(x0 - hx, y, z0), (x0 + hx, y, z0), (x0 + hx, y, z1), (x0 - hx, y, z1)], np.float64)
def beam(p0, p1, w, h, caps=(True, True), up=(0, 1, 0)):
    """a box beam from p0 to p1, section w (across, horizontal) by h (up)"""
    p0 = np.asarray(p0, np.float64); p1 = np.asarray(p1, np.float64); d = p1 - p0; d /= np.linalg.norm(d)
    e1 = np.cross(up, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); V = []
    for p in (p0, p1):
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(p + e1 * a * w / 2 + e2 * b * h / 2)
    F = G.band(0, 4, 4)
    if caps[0]: F += quad(0, 1, 2, 3)
    if caps[1]: F += quad(4, 5, 6, 7)
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); t = np.clip((cen - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0)), .01, .99)
    return G.orient_out(V, F, p0 + t[:, None] * (p1 - p0))
def prism(p0, p1, r, K, up, ph=0.0):
    """K-sided open prism from p0 to p1"""
    p0 = np.asarray(p0, np.float64); p1 = np.asarray(p1, np.float64); d = p1 - p0; d /= np.linalg.norm(d)
    e1 = np.cross(d, up); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); V = []
    for p in (p0, p1):
        for k in range(K): t = ph + 2 * np.pi * k / K; V.append(p + r * (np.cos(t) * e1 + np.sin(t) * e2))
    V = np.array(V); F = np.array(G.band(0, K, K), np.int64); cen = V[F].mean(1); t = (cen - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0))
    return G.orient_out(V, F, p0 + t[:, None] * (p1 - p0))
def wheel_ring(c, r_out, r_in, w, N, ph):
    """the tyre + wooden rim as one ring solid in the y-z plane (axle along x): N segments, rectangular section"""
    V = []
    for k in range(N):
        t = ph + 2 * np.pi * k / N; dr = np.array([0, np.sin(t), np.cos(t)]) / np.cos(np.pi / N)
        for rr, xx in ((r_out, w / 2), (r_out, -w / 2), (r_in, -w / 2), (r_in, w / 2)): V.append(c + dr * rr + np.array([xx, 0, 0]))
    F = []
    for k in range(N):
        j = (k + 1) % N
        for q in range(4): F += quad(4 * k + q, 4 * k + (q + 1) % 4, 4 * j + (q + 1) % 4, 4 * j + q)
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); rel = cen - c; rel[:, 0] = 0
    mid = c + rel / np.linalg.norm(rel, axis=1, keepdims=True) * (r_out + r_in) / 2
    return G.orient_out(V, F, mid)
def tray(P):
    t, b = P['yt'], P['yt'] - P['rimh']; yb = P['yt'] - (P['yt'] - (P['R'] + P['rh'] / 2))
    yb = P['R'] + P['rh'] / 2                                     # the tray bottom sits on the rails
    To = ring4(P['hwt'], P['zbt'], P['zft'], t)                   # rim top, outer
    Ti = ring4(P['hwt'] - P['rimw'], P['zbt'] + P['rimw'], P['zft'] - P['rimw'], t)
    Ro = ring4(P['hwt'], P['zbt'], P['zft'], b)                   # rim band bottom, outer
    k = P['rimh'] / (P['yt'] - yb)                                # the wall just under the rim (the flare interpolated), stepped in
    hw = P['hwt'] + (P['hwb'] - P['hwt']) * k; zf = P['zft'] + (P['zfb'] - P['zft']) * k; zb = P['zbt'] + (P['zbb'] - P['zbt']) * k
    Wt = ring4(hw - P['rimo'], zb + P['rimo'], zf - P['rimo'], b)
    Bo = ring4(P['hwb'], P['zbb'], P['zfb'], yb)
    Bi = ring4(P['hwb'] - P['wt'], P['zbb'] + P['wt'], P['zfb'] - P['wt'], yb + P['wt'])
    V = np.vstack([To, Ti, Ro, Wt, Bo, Bi])
    F = G.band(0, 4, 4) + G.band(0, 8, 4) + G.band(8, 12, 4) + G.band(12, 16, 4) + G.band(4, 20, 4) + quad(16, 17, 18, 19) + quad(20, 21, 22, 23)
    V = np.asarray(V, F32); F = np.asarray(F, np.int64)
    # orientation: outer surfaces away from the tray's core line, inner surfaces toward the inside (up and in)
    cen = V[F].mean(1); nf = len(F); inner = np.zeros(nf, bool); inner[32:40] = True                     # faces: top 0-7, rim 8-15, under rim 16-23, wall 24-31, inner wall 32-39, bottoms
    out = np.zeros(nf, bool)
    v, f = V, F.copy()
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    core = np.stack([np.zeros(nf), np.full(nf, (t + yb) / 2), np.full(nf, (P['zft'] + P['zbt']) / 2)], 1)
    want = np.where(inner[:, None], core - cen, cen - core)
    want[:8] = (0, 1, 0)                                          # rim top faces up
    want[16:24, 1] = -abs(want[16:24]).max()                      # under the rim: down and out
    want[-4:-2] = (0, -1, 0); want[-2:] = (0, 1, 0)               # outer bottom down, inner floor up
    bad = (n * want).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    return v, f
def parts(P=P0):
    out = {}
    out['tray'] = tray(P)
    rails, hands, bands, legs, braces = [], [], [], [], []
    for sx in (1, -1):
        x = sx * P['xr']
        rails.append(beam((x, P['R'], P['zf']), (x, P['R'], P['zrb']), P['rw'], P['rh']))
        h0 = np.array((x, P['yh0'], P['zh0'])); h1 = np.array((x, P['yh1'], P['zh1']))
        hands.append(beam(h0, h1, P['hw'], P['hh'], caps=(False, True)))
        d = (h1 - h0) / np.linalg.norm(h1 - h0); c = h0 + d * ((P['zband'] - P['zh0']) / d[2])
        bands.append(beam(c - d * P['bl'] / 2, c + d * P['bl'] / 2, P['hw'] + 2 * P['bt'], P['hh'] + 2 * P['bt'], caps=(False, False)))
        top = np.array((x, P['R'] - P['rh'] / 2 + .02, P['zl'])); foot = np.array((sx * P['xlf'], 0.0, P['zlf']))
        legs.append(beam(top, foot, P['lw'], P['lw'], caps=(False, False), up=(0, 0, 1)))
        a = np.array((sx * P['bx0'], P['by0'], P['bz0'])); tl = (P['byf'] - foot[1]) / (top[1] - foot[1]); bpt = foot + (top - foot) * tl
        bpt[0] -= sx * P['lw'] * .3
        braces.append(prism(a, bpt, .026, 3, (1, 0, 0), ph=np.pi / 2))
        tl = (P['sty'] - foot[1]) / (top[1] - foot[1]); s0 = foot + (top - foot) * tl
        k = (P['stz'] - P['zh0']) / (P['zh1'] - P['zh0']); s1 = h0 + (h1 - h0) * k - np.array((0, P['hh'] * .3, 0))
        braces.append(prism(s0, s1, .024, 3, (1, 0, 0), ph=np.pi / 2))
    out['rails'] = G.merge(rails); out['handles'] = G.merge(hands); out['bands'] = G.merge(bands)
    out['legs'] = G.merge(legs); out['legs'][0][:, 1] = np.maximum(out['legs'][0][:, 1], 0)     # feet flat on the ground
    out['braces'] = G.merge(braces)
    c = np.array((0, P['R'], 0.0))
    out['tyre'] = wheel_ring(c, P['R'], P['Rin'], P['ww'], 8, np.pi / 8)
    sp = []
    for k in range(SPOKES):
        t = 2 * np.pi * k / SPOKES; dr = np.array([0, np.cos(t), np.sin(t)])
        sp.append(prism(c + dr * P['hubr'] * .5, c + dr * (P['Rin'] + .01), P['spr'], 3, (1, 0, 0), ph=np.pi / 2))
    out['spokes'] = G.merge(sp)
    out['hub'] = prism(c - (P['hubx'], 0, 0), c + (P['hubx'], 0, 0), P['hubr'], 6, (0, 1, 0), ph=np.pi / 6)
    # scale to the card's length and centre the footprint (x, z bounding box) on the origin
    allv = np.concatenate([v for v, f in out.values()]); L = allv[:, 2].max() - allv[:, 2].min()
    sc = 1.5 / L; zc = (allv[:, 2].max() + allv[:, 2].min()) / 2; XF.update(sc=float(sc), zc=float(zc))
    for n, (v, f) in out.items(): v = np.asarray(v, np.float64).copy(); v[:, 2] -= zc; out[n] = (np.asarray(v * sc, F32), f)
    return out
XF = {}
WHEEL = ['tyre', 'spokes', 'hub']
BODY = ['tray', 'rails', 'handles', 'bands', 'legs', 'braces']
# nominal camera for the scaled model: picture of the design origin (wheel's ground point under the axle) was (840.3, 629.4) at
# 300 px per design metre; fit.py refines it.
def cam0(th=54.0, ph=20.0):
    if not XF: parts()
    sc, zc = XF['sc'], XF['zc']; t, p = np.radians(th), np.radians(ph); s = 300.0
    # picture of the model origin = design point (0, 0, zc)
    u0 = 840.3 - s * zc * np.sin(t); v0 = 629.4 + s * zc * np.cos(t) * np.sin(p)
    return dict(th=t, ph=p, s=s / sc, u0=u0, v0=v0)
CAM0 = None
if __name__ == '__main__':
    p = parts()
    for k, (v, f) in p.items(): print('%-8s %4d tris' % (k, len(f)))
    print('total', sum(len(f) for v, f in p.values()))
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def hub_centre():
    if not XF: parts()
    return np.array([0.0, P0['R'] * XF['sc'], -XF['zc'] * XF['sc']])
def tray_zc():
    if not XF: parts()
    return ((P0['zft'] + P0['zbt']) / 2 - XF['zc']) * XF['sc']
