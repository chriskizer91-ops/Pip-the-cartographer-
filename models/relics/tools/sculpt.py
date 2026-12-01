# Relics sculpt: exact faceted game shapes fitted to the measured outlines of the sheets, then densely subdivided (flat facets kept) so the
# art can be painted onto ~1 million triangles and baked back onto the game shapes.
#  Glowcap Lantern: octagonal roof/brim, glass, posts, base and feet (each ring's half-widths read from the front and side outlines), a gem
#    finial, the handle loop (diamond-section bar along the measured centre line), 20 rivets, the mushroom (cap, stem, moss), 3 vines and
#    4 ivy leaves (outlines taken from the leaves drawn in the front view, sheared in depth to where the side view shows them).
#  Thistle Shield: domed wooden disc (front + back), faceted gold rim (16 staggered segments), 8 thorn studs (octahedra placed once at
#    their measured angles), thistle emblem (flower + leaves as sheets triangulated from their drawn outlines and puffed by distance,
#    a faceted bulb, a stem), back straps (arm loop arch + hand strap) and 4 rivets.
# Output: out/dense.npz (per part: v, f, n, p), out/low_exact.npz (per part: v, f), out/rig.json, out/sculpt_fit.png
import numpy as np, json, sys, os, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
F32 = np.float32; RNG = np.random.default_rng(5)
# ============================ lantern ============================
def lantern_low():
    rgb, fg, body, C, _ = V.lantern(); S = V.LS
    mF, mS = body['front'], body['side']
    def half(m, c, v, k=2):
        vals = []
        for w in range(v - k, v + k + 1):
            xs = np.nonzero(m[w])[0]
            if len(xs): vals.append(min(c - xs.min(), xs.max() - c))
        return float(np.median(vals))
    hx = lambda v: half(mF, V.L_CX, v) / S; hz = lambda v: half(mS, V.L_SZ, v) / S
    y = lambda v: (V.L_V0 - v) / S
    P = {}; meta = {}
    # finial gem (between the handle legs: measured on the zoomed drawing; side widths from the side outline)
    ring = lambda v, a, b, **k: G.oct_ring(y(v), a, b, **k)
    fin = [ring(212, 49 / S, 52 / S), ring(223, 47 / S, 50 / S), ring(247, 37 / S, 40 / S)]
    v_ = np.vstack([[0, y(174), 0]] + fin); f_ = G.fan(0, 1, 8) + G.band(1, 9, 8) + G.band(9, 17, 8)
    P['finial'] = G.orient_out(v_, f_, (0, y(222), 0))
    # roof + brim: top cap, slope, brim band, underside to the glass
    rv = [(247, 57 / S, 53 / S), (318, hx(318), hz(318)), (346, hx(346), hz(346)), (364, hx(364), hz(364))]
    rings = [ring(v, a, b) for v, a, b in rv]
    v_ = np.vstack([[0, y(247), 0]] + rings); f_ = G.fan(0, 1, 8)
    for i in range(len(rings) - 1): f_ += G.band(1 + 8 * i, 1 + 8 * (i + 1), 8)
    P['roof'] = G.orient_out(v_, f_, (0, y(320), 0)); meta['roof_rings'] = rv
    # glass prism and the 8 corner posts
    gv = [(362, hx(366), hz(366)), (580, hx(552) * .99, hz(552) * .99)]      # the glass reaches the base's top edge (v 580 in the middle of the drawing)
    gr = [ring(v, a * .985, b * .985) for v, a, b in gv]
    P['glass'] = G.orient_out(np.vstack(gr), G.band(0, 8, 8), (0, y(460), 0))
    pr = [ring(v, a, b) for v, a, b in gv]; posts = []
    for k in range(8):
        Vt = []
        for r in pr:
            o = r[k]; t = r[(k + 1) % 8] - r[k - 1]; t[1] = 0; t /= np.linalg.norm(t); nr = np.array([o[0], 0, o[2]]); nr /= np.linalg.norm(nr)
            w = 9.5 / S; dd = 9 / S
            Vt += [o, o + t * w - nr * dd, o - t * w - nr * dd]
        f_ = [(0, 1, 4), (0, 4, 3), (0, 2, 5), (0, 5, 3), (1, 2, 5), (1, 5, 4)]
        c = np.mean(Vt, 0); posts.append(G.orient_out(np.array(Vt), f_, c))
    P['posts'] = G.merge(posts)
    # base: bevel, band, lower bevel, bottom
    bv = [(578, hx(552) * .99, hz(552) * .99), (598, hx(600), hz(600)), (626, hx(622), hz(622)), (647, hx(644), hz(644))]
    rings = [ring(v, a, b) for v, a, b in bv]
    v_ = np.vstack(rings + [[0, y(647), 0]]); f_ = []
    for i in range(3): f_ += G.band(8 * i, 8 * (i + 1), 8)
    f_ += G.fan(32, 24, 8)
    P['base'] = G.orient_out(v_, f_, (0, y(610), 0)); meta['base_rings'] = bv
    # feet under the 8 bottom corners
    br = rings[-1]; feet = []
    for k in range(8):
        p = br[k]; e1 = br[(k + 1) % 8] - p; e2 = br[k - 1] - p; w = .24
        top = [p, p + e1 * w, p + e2 * w]; c = np.mean(top, 0)
        bot = [c + (q - c) * .82 + np.array([0, -(666 - 647) / S, 0]) for q in top]
        v_ = np.array(top + bot); f_ = [(0, 1, 4), (0, 4, 3), (0, 2, 5), (0, 5, 3), (3, 4, 5)]
        feet.append(G.orient_out(v_, f_, c + np.array([0, -8 / S, 0]) - (p - c) * .3))
    P['feet'] = G.merge(feet)
    # rivets: brim band (2 per diagonal face) and base band (2 per axis face, 1 per diagonal face)
    riv = []; rpos = []
    def face_pt(ra, rb, k, t, s):
        a0, a1 = ra[k], ra[(k + 1) % 8]; b0, b1 = rb[k], rb[(k + 1) % 8]
        p = (1 - s) * ((1 - t) * a0 + t * a1) + s * ((1 - t) * b0 + t * b1)
        n = np.cross(a1 - a0, b0 - a0); n /= np.linalg.norm(n); cpt = np.array([p[0], 0, p[2]])
        if np.dot(n, cpt) < 0: n = -n
        return p, n, a1 - a0
    RR = [ring(v, a, b) for v, a, b in rv]; BR = [ring(v, a, b) for v, a, b in bv]
    # face k spans vertices k..k+1: with phase 22.5 face 7 is centred on +z (angle 0), face 1 on +x ... (k odd = axis faces? check by centre)
    for k in range(8):
        c = (RR[1][k] + RR[1][(k + 1) % 8]) / 2; ang = np.degrees(np.arctan2(c[0], c[2])) % 360; diag = abs((ang % 90) - 45) < 10
        if diag:
            for t in (.3, .7): riv.append(('brim', k, t))
            riv.append(('base', k, .5))
        else:
            for t in (.22, .78): riv.append(('base', k, t))
    for kind, k, t in riv:
        ra, rb = (RR[1], RR[2]) if kind == 'brim' else (BR[1], BR[2])
        p, n, tg = face_pt(ra, rb, k, t, .5 if kind == 'brim' else .45)
        r = (11 if kind == 'brim' else 12.5) / S; h = 8 / S
        rpos.append(p.tolist()); P.setdefault('_riv', []).append(G.pyramid(p, n, tg, r, h, K=6, rot=0))
    P['rivets'] = G.merge(P.pop('_riv')); meta['rivets'] = rpos
    # handle loop: diamond-section bar along the centre line traced on the front view (ends sunk into the roof)
    H_PX = [(276, 262), (247, 199), (245.5, 142), (303, 77), (361, 65), (419.5, 76), (466, 130), (474, 196), (443, 262)]
    Cl = np.array([((u - V.L_CX) / S, y(v), 0.) for u, v in H_PX])
    T = np.gradient(Cl, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    E1 = np.stack([-T[:, 1], T[:, 0], np.zeros(len(T))], 1); E1 /= np.linalg.norm(E1, axis=1, keepdims=True); E2 = np.tile([0, 0, 1.], (len(T), 1))
    hw = 22 / S; hzs = np.interp(np.arange(len(Cl)), [0, 2, 4, 6, 8], [36, 30, 24, 30, 36]) / S
    prof = np.array([[(hw, 0), (0, h), (-hw, 0), (0, -h)] for h in hzs])
    P['handle'] = G.tube(Cl, prof, E1, E2); meta['handle_px'] = H_PX
    # mushroom: cap (dome + rim + underside), stem, moss mound on the glass floor
    R, Rz = 91 / S, 77 / S
    cr = [(403, None), (425, .58), (470, 1.0), (500, .97)]
    rings = [G.oct_ring(y(425), R * .58, Rz * .58, phase=0), G.oct_ring(y(470), R, Rz, phase=22.5), G.oct_ring(y(500), R * .97, Rz * .97, phase=22.5),
             G.oct_ring(y(506), 24 / S, 24 / S, phase=22.5)]
    v_ = np.vstack([[0, y(403), 0]] + rings); f_ = G.fan(0, 1, 8) + G.band(1, 9, 8, stag=True) + G.band(9, 17, 8) + G.band(17, 25, 8)
    # band(1,9,stag): ring 2 sits half a step round from ring 1 (phase 0 vs 22.5)
    P['cap'] = G.orient_out(v_, f_, (0, y(470), 0))
    st = [G.oct_ring(y(503), 23 / S, 23 / S, N=6), G.oct_ring(y(580), 31 / S, 31 / S, N=6)]
    P['stem'] = G.orient_out(np.vstack(st), G.band(0, 6, 6), (0, y(540), 0))
    gx, gz = hx(552) * .93, hz(552) * .93
    outer = G.oct_ring(y(582), gx, gz, N=10, phase=0); mid = G.oct_ring(y(530), gx * .62, gz * .62, N=10, phase=18)
    th = np.arctan2(mid[:, 0], mid[:, 2]); mid[:, 1] = y(526 + 30 * np.maximum(0, np.cos(th)) ** 2) + RNG.uniform(-6, 6, 10) / S   # lumps: low in front of the stem
    v_ = np.vstack([outer, mid, [[0, y(566), 0]]]); f_ = G.band(0, 10, 10, stag=True) + G.fan(20, 10, 10)
    P['moss'] = G.orient_out(v_, f_, (0, y(600), 0))
    # vines (3-sided tubes): coil round the handle's right leg; over the roof to the back-right leaf; round the front-left post
    vr = 6 / S; tri3 = np.array([(vr * np.cos(a), vr * np.sin(a)) for a in np.radians([90, 210, 330])])
    hl = Cl[6:9]; ts = np.linspace(0, 1, 13)
    seg = np.array([np.interp(ts, np.linspace(0, 1, 3), hl[:, d]) for d in range(3)]).T
    Tl = np.gradient(seg, axis=0); Tl /= np.linalg.norm(Tl, axis=1, keepdims=True)
    n1 = np.stack([-Tl[:, 1], Tl[:, 0], np.zeros(len(Tl))], 1); n1 /= np.linalg.norm(n1, axis=1, keepdims=True); n2 = np.tile([0, 0, 1.], (len(Tl), 1))
    ang = 2 * np.pi * 1.6 * ts + 1.0; rad = 1.25 * hw + vr
    coil = seg + rad * (np.cos(ang)[:, None] * n1 + np.sin(ang)[:, None] * n2 * 1.5)
    vines = [G.tube(coil, tri3)]
    def on_roof(x, z, lift=8):
        # height of the roof slope at (x, z): between ring 0 (v=247) and ring 1 (v=318) by the octagon's normalised radius
        r0 = max(abs(x) / rv[0][1], abs(z) / rv[0][2]); r1 = max(abs(x) / rv[1][1], abs(z) / rv[1][2])
        rr = max(abs(x), abs(z) * rv[1][1] / rv[1][2]); a, b = rv[0][1], rv[1][1]; t = np.clip((rr - a) / (b - a), 0, 1)
        return y(247 + 71 * t) + lift / S
    rp = [(.088, -.02), (.11, -.06), (.125, -.095), (.13, -.12)]
    roofv = np.array([coil[-1]] + [(x, on_roof(x, z), z) for x, z in rp])
    vines.append(G.tube(roofv, tri3))
    # front-left post vine: points on the front-left diagonal panel (front px -> x, panel depth), then down onto the base band
    rg = ring(470, hx(470), hz(470))
    k0 = int(np.argmin([np.hypot(q[0] + .06, q[2] - .13) for q in rg]))
    def panel_z(x, v):
        rr = ring(v, hx(v), hz(v)); a = rr[np.argmin([np.hypot(q[0] + .06 * hx(v) / .147, q[2] - .13 * hz(v) / .131) for q in rr])]
        b = rr[np.argmin([np.hypot(q[0] + hx(v), q[2] - .054 * hz(v) / .131) for q in rr])]
        t = np.clip((x - a[0]) / (b[0] - a[0]), 0, 1); return a[2] + (b[2] - a[2]) * t
    LV = [(300, 520), (275, 516), (250, 526), (230, 548), (224, 572), (236, 596), (252, 606)]
    lv = []
    for u, v in LV:
        x = (u - V.L_CX) / S; vv = min(v, 552); z = panel_z(x, vv) + 9 / S
        if v > 556: z = panel_z(x, 552) * hz(600) / hz(552) + 11 / S
        lv.append((x, y(v), z))
    vines.append(G.tube(np.array(lv), tri3))
    P['vines'] = G.merge(vines)
    # ivy leaves: outlines of the leaves drawn in the front view, at the depth the side view shows them (sheared so they face outward)
    green = C['green'] & mF; LEAF = [  # front bbox (x0, y0, x1, y1), centre depth z (units), shear dz/dx, crease lift
        ((455, 96, 532, 164), -.067, -.78, 7), ((410, 176, 457, 222), -.03, -.5, 5), ((459, 262, 502, 309), -.119, -1.77, 5), ((194, 515, 253, 583), .126, 1.06, 6)]
    leaves = []; meta['leaves'] = []
    for (x0, y0, x1, y1), zc, k, lift in LEAF:
        m = np.zeros_like(green); m[y0:y1, x0:x1] = green[y0:y1, x0:x1]; m = V.largest(ndi.binary_closing(m, iterations=2)); m = ndi.binary_fill_holes(m)
        ol = G.outline(m, eps=2.2, step=60)
        if len(ol) > 9: ol = G.outline(m, eps=3.5, step=60)
        cyx = np.array(np.nonzero(m)).mean(1); ctr = np.array([[cyx[1], cyx[0]]])
        pts, T = G.sheet(ol, ctr, ndi.binary_dilation(m, iterations=2))
        xc = cyx[1]
        X = (pts[:, 0] - V.L_CX) / S; Y = (V.L_V0 - pts[:, 1]) / S; Z = zc + (pts[:, 0] - xc) / S * k
        nrm = np.array([-k, 0, 1.]); nrm /= np.linalg.norm(nrm)
        isc = np.all(np.isclose(pts, ctr), 1)
        vv = np.stack([X, Y, Z], 1) + isc[:, None] * nrm * lift / S
        vv, T = G.orient_dir(vv, T, nrm); leaves.append((vv, T)); meta['leaves'].append(len(T))
    P['leaves'] = G.merge(leaves)
    return P, meta
# ============================ shield ============================
def polar_profile(m, c, angles):
    """outer radius of mask m around centre c along each angle (deg, picture: 0 = right, 90 = up)"""
    out = []
    for a in angles:
        d = np.array([np.cos(np.radians(a)), -np.sin(np.radians(a))]); rr = 0
        for r in np.arange(150, 360, .5):
            u, v = c[0] + d[0] * r, c[1] + d[1] * r
            if 0 <= int(v) < m.shape[0] and 0 <= int(u) < m.shape[1] and m[int(v), int(u)]: rr = r
        out.append(rr)
    return np.array(out)
def shield_geom():
    rgb, fg, body, C, _ = V.shield(); S = V.SS
    # rim outer radius between the thorns (front and back views)
    angs = [a + o for a in range(0, 360, 45) for o in (-15, -11.25, 11.25, 15)] + [a + 22.5 for a in range(0, 360, 45)]
    rf = polar_profile(body['front'], V.S_FC, angs); rb = polar_profile(body['back'], V.S_BC, angs)
    r_out = float(np.median(np.r_[rf, rb]))
    # rim inner edge: wood (dark red-brown) begins; measured along the gaps between emblem parts in the front view and all round the back
    wood = C['wood']; ri = []
    for a in range(0, 360, 10):
        d = np.array([np.cos(np.radians(a)), -np.sin(np.radians(a))])
        for r in np.arange(r_out - 10, 150, -1):
            u, v = V.S_BC[0] + d[0] * r, V.S_BC[1] + d[1] * r
            if wood[int(v), int(u)]: ri.append(r); break
    r_in = float(np.median(ri))
    # side view: the rim's outer band, the wood bulges, the emblem's front
    sm = body['side']; row = sm[340:370].any(0); xs = np.nonzero(row)[0]
    GEO = dict(r_out=r_out, r_in=r_in)
    return GEO
def shield_low():
    rgb, fg, body, C, _ = V.shield(); S = V.SS; g = shield_geom(); GZ = V.GEO
    r_out, r_in = g['r_out'] / S * 1.02, g['r_in'] / S * .955     # the front drawing's rim is a little wider than the back's wood edge says
    # depths (units, +z = front) measured on the side view: rim band 1055..1125, wood front centre 1030, wood back centre 1175, emblem front 963
    U0 = 1090.0
    zr = lambda u: (U0 - u) / S
    rim_f, rim_b = zr(1055), zr(1125); wf_c, wb_c = zr(1031), zr(1173)
    P = {}; meta = dict(r_out=r_out, r_in=r_in)
    N = 16
    def rring(r, z, off):
        r = r / np.cos(np.pi / N) * .99       # vertex radius: the edges between them reach the measured outline
        a = np.radians(360 / N * (np.arange(N) + off)); return np.stack([r * np.cos(a), r * np.sin(a), np.full(N, z)], 1)
    r_mid = (r_in + r_out) / 2 + 3 / S
    rings = [rring(r_in, rim_f - 9 / S, 0), rring(r_mid, rim_f + 5 / S, .5), rring(r_out, rim_f - 3 / S, 0),
             rring(r_out, rim_b + 3 / S, 0), rring(r_mid, rim_b - 5 / S, .5), rring(r_in, rim_b + 9 / S, 0)]
    v_ = np.vstack(rings); f_ = []
    f_ += G.band(0, N, N, stag=True)          # inner -> ridge (front)
    for k in range(N):                         # ridge -> outer (front): ridge vertex k sits between outer k and k+1
        a, a1, b = 2 * N + k, 2 * N + (k + 1) % N, N + k; f_ += [(b, a, a1)]
        b1 = N + (k + 1) % N; f_ += [(b, a1, b1)]
    f_ += G.band(2 * N, 3 * N, N)              # outer band
    for k in range(N):                         # outer (back) -> ridge (back)
        a, a1, b, b1 = 3 * N + k, 3 * N + (k + 1) % N, 4 * N + k, 4 * N + (k + 1) % N; f_ += [(a, a1, b), (b, a1, b1)]
    f_ += G.band(5 * N, 4 * N, N, stag=True) if False else []
    for k in range(N):                         # ridge (back) -> inner (back)
        a, a1, b = 5 * N + k, 5 * N + (k + 1) % N, 4 * N + k; f_ += [(a, a1, b)]
        bm = 4 * N + (k - 1) % N; f_ += [(a, b, bm)]
    v_ = np.asarray(v_, F32); f_ = np.asarray(f_, np.int64)
    # orient: away from the rim's own centre circle
    c = v_[f_].mean(1); rc = (r_in + r_out) / 2; ang = np.arctan2(c[:, 1], c[:, 0]); zc = (rim_f + rim_b) / 2
    ins = np.stack([rc * np.cos(ang), rc * np.sin(ang), np.full(len(c), zc)], 1)
    P['rim'] = G.orient_out(v_, f_, ins)
    # wooden disc: domed front and back (12-gons), edges tucked under the rim
    rw = r_in + 12 / S; NW = 12
    def wring(r, z, off=0):
        a = np.radians(360 / NW * (np.arange(NW) + off)); return np.stack([r * np.cos(a), r * np.sin(a), np.full(NW, z)], 1)
    for nm, zc_, ze in (('woodF', wf_c, rim_f - 6 / S), ('woodB', wb_c, rim_b + 6 / S)):
        prof = lambda r: zc_ + (ze - zc_) * r ** 3.2      # flat-topped dome (the side view's lens keeps its thickness far out)
        v_ = np.vstack([[0, 0, zc_], wring(rw * .5, prof(.5), .5), wring(rw * .82, prof(.82), 0), wring(rw, ze, .5)])
        f_ = G.fan(0, 1, NW)
        for r0, r1, half_ahead in ((1, 1 + NW, False), (1 + NW, 1 + 2 * NW, True)):
            for k in range(NW):
                a, a1 = r0 + k, r0 + (k + 1) % NW
                if half_ahead: b, bm = r1 + k, r1 + (k - 1) % NW; f_ += [(a, a1, b), (a, b, bm)]
                else: b, b1 = r1 + k, r1 + (k + 1) % NW; f_ += [(a, b1, a1), (a, b, b1)]
        P[nm] = G.orient_dir(v_, f_, (0, 0, 1 if nm == 'woodF' else -1))
    def wood_z(x, yv, front=True):
        r = np.hypot(x, yv) / rw; zc_, ze = (wf_c, rim_f - 6 / S) if front else (wb_c, rim_b + 6 / S)
        return zc_ + (ze - zc_) * np.clip(r, 0, 1) ** 3.2
    meta['wood_z'] = (wf_c, wb_c, rim_f, rim_b)
    # thorns: octahedra centred on the rim's outer edge at the 8 measured angles
    th = []
    for k in range(8):
        # a diamond over the rim's edge, seen whole from the front AND from the back (both drawings show the full diamond in front of the
        # rim): outer tip at r 320 px on the rim's middle plane, equator at r 284 px, an inner tip at r 250 px lying on the rim's front and
        # another on its back
        a = np.radians(45 * k); rd = np.array([np.cos(a), np.sin(a), 0]); tg = np.array([-np.sin(a), np.cos(a), 0]); ez = np.array([0, 0, 1.])
        eq = rd * 284 / S; zt = 30 / S; za = 47 / S; zi = rim_f + 5 / S; hw = 28.5 / S
        O = rd * 320 / S; FA, BA = eq + ez * za, eq - ez * za; TFL, TFR, TBL, TBR = eq + tg * hw + ez * zt, eq - tg * hw + ez * zt, eq + tg * hw - ez * zt, eq - tg * hw - ez * zt
        IF, IB = rd * 250 / S + ez * zi, rd * 250 / S - ez * zi
        Vt = [O, FA, BA, TFL, TFR, TBL, TBR, IF, IB]
        Ft = [(0, 3, 1), (0, 1, 4), (7, 1, 3), (7, 4, 1), (0, 2, 5), (0, 6, 2), (8, 5, 2), (8, 2, 6), (0, 5, 3), (0, 4, 6)]
        th.append(G.orient_out(np.array(Vt), Ft, eq))
    P['thorns'] = G.merge(th)
    # emblem: flower + leaves = sheets from the front view outlines, puffed by distance to their edge; bulb = faceted ellipsoid; stem
    purple = C['purple'] & body['front']; purple = V.largest(ndi.binary_fill_holes(ndi.binary_closing(purple, iterations=2)))
    green = C['green'] & body['front']
    # bulb ellipse (measured on the front view below the flower and on the side view)
    bc = (451, 384); ba, bb = 77, 68; bz_c, bz_r = zr(1003), 38 / S
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    bulbm = ((xx - bc[0]) / ba) ** 2 + ((yy - bc[1]) / bb) ** 2 <= 1.0
    stemm = (np.abs(xx - 451) < 16) & (yy > 440) & (yy < 560)
    lm = green & ~ndi.binary_dilation(bulbm, iterations=2) & ~ndi.binary_dilation(stemm, iterations=1)
    lm[:, 100:260] = False; lm[:, 645:] = False; lm[:330] = False
    lab, n = ndi.label(ndi.binary_opening(lm, iterations=2)); sz = ndi.sum(lm, lab, range(1, n + 1)); keep = np.argsort(sz)[::-1][:2] + 1
    leaf_masks = [ndi.binary_fill_holes(lab == i) for i in keep]
    def puffed(m, z0fn, height, eps, step, grid):
        ol = G.outline(m, eps=eps, step=step); dt = ndi.distance_transform_edt(m)
        ys, xs = np.nonzero(ndi.binary_erosion(m, iterations=int(grid * .45)))
        sel = RNG.choice(len(xs), min(len(xs), 4000), replace=False); cand = np.stack([xs[sel], ys[sel]], 1).astype(float)
        inner = []
        for p in cand[np.argsort(-dt[cand[:, 1].astype(int), cand[:, 0].astype(int)])]:
            if all(np.hypot(*(p - q)) > grid for q in inner) and min(np.hypot(*(ol - p).T)) > grid * .6: inner.append(p)
        pts, T = G.sheet(ol, np.array(inner) if inner else np.zeros((0, 2)), ndi.binary_dilation(m, iterations=2))
        d = dt[np.clip(pts[:, 1].astype(int), 0, m.shape[0] - 1), np.clip(pts[:, 0].astype(int), 0, m.shape[1] - 1)]
        X = (pts[:, 0] - V.S_FC[0]) / S; Y = (V.S_FC[1] - pts[:, 1]) / S
        Z = z0fn(X, Y) + height * np.sqrt(np.clip(d / max(dt.max(), 1), 0, 1))
        vv = np.stack([X, Y, Z], 1); return G.orient_dir(vv, T, (0, 0, 1))
    P['flower'] = puffed(purple, lambda X, Y: np.maximum(wood_z(X, Y) + 2 / S, zr(1048) + (Y - (V.S_FC[1] - 330) / S) * 0), zr(966) - zr(1048), 2.0, 34, 26)
    lv = [puffed(m, lambda X, Y: wood_z(X, Y) + 3 / S, zr(1003) - zr(1045), 2.0, 30, 30) for m in leaf_masks]
    P['leaves'] = G.merge(lv); meta['leaf_tris'] = [len(f) for _, f in lv]
    # bulb: 8-sided faceted ellipsoid
    cx, cy = (bc[0] - V.S_FC[0]) / S, (V.S_FC[1] - bc[1]) / S
    lat = [(.72, 0), (0, .5), (-.72, 0)]
    rings = []
    for i, (s, off) in enumerate(lat):
        a = np.radians(45 * (np.arange(8) + off)); cs = np.sqrt(1 - s * s)
        rings.append(np.stack([cx + ba / S * cs * np.cos(a), cy + bb / S * s * np.ones(8), bz_c + bz_r * cs * np.sin(a) * 0 + bz_r * cs * np.cos(a) * 0], 1))
    # ellipsoid in x-y (front) with depth: z = centre + rz*sqrt(1 - (x/a)^2 - (y/b)^2) on the front, flatter at the back
    def ell(sx, sy):
        rr = np.clip(1 - sx ** 2 - sy ** 2, 0, 1); return bz_c + bz_r * np.sqrt(rr)
    BV = [[cx, cy + bb / S, ell(0, 1) - 4 / S]]
    for i, (s, off) in enumerate([(.75, 0), (.2, .5), (-.45, 0), (-.85, .5)]):
        a = np.radians(45 * (np.arange(8) + off)); cs = np.sqrt(1 - s * s)
        for aa in a:
            sx, sy = cs * np.cos(aa), s
            # front and back halves: z from the side view's bulb (front at 963, back against the wood)
            zf = bz_c + bz_r * cs * np.sin(aa)
            BV.append([cx + ba / S * sx, cy + bb / S * sy, zf])
    BV.append([cx, cy - bb / S, bz_c])
    BV = np.array(BV); f_ = G.fan(0, 1, 8)
    f_ += G.band(1, 9, 8, stag=True); f_ += [(a, c, b) for a, b, c in G.band(9, 17, 8, stag=True)] if False else []
    # bands between staggered rings 1(0)-2(.5), 2(.5)-3(0), 3(0)-4(.5)
    def sband(a0, b0, bh):  # bh: ring b is half a step ahead (+.5) of ring a
        F = []
        for k in range(8):
            a, a1 = a0 + k, a0 + (k + 1) % 8
            if bh: b, bm = b0 + k, b0 + (k - 1) % 8; F += [(a, a1, b), (a, b, bm)]
            else: b, b1 = b0 + k, b0 + (k + 1) % 8; F += [(a, a1, b1), (a, b1, b)]
        return F
    f_ = G.fan(0, 1, 8) + sband(1, 9, True) + [(b, a, c) for a, b, c in sband(17, 9, True)] + sband(17, 25, True) + G.fan(33, 25, 8)
    P['bulb'] = G.orient_out(BV, f_, (cx, cy, bz_c - 10 / S))
    # stem: 4-sided prism from the bulb down to the leaves' meeting point
    sc = [(451, 445), (451, 556)]; sw = 13 / S; sv = []
    for u, v in sc:
        x, yv = (u - V.S_FC[0]) / S, (V.S_FC[1] - v) / S; z = wood_z(x, yv) + 14 / S
        sv += [(x - sw, yv, z - 8 / S), (x, yv, z + 7 / S), (x + sw, yv, z - 8 / S), (x, yv, z - 16 / S)]
    P['stem'] = G.orient_out(np.array(sv), G.band(0, 4, 4), (0, (V.S_FC[1] - 500) / S, wood_z(0, 0) + 6 / S))
    # back: arm loop (arch, axis along x) with its two end tabs, hand strap, rivets.  back view: x = (BC_u - u) / S
    bx = lambda u: (V.S_BC[0] - u) / S; by = lambda v: (V.S_FC[1] - v) / S
    lx0, lx1 = bx(1655), bx(1547); ly0, ly1 = by(234), by(453); lyc = (ly0 + ly1) / 2; la = (ly0 - ly1) / 2; ld = 66 / S; lt = 10 / S
    lxc = (lx0 + lx1) / 2; zb = wood_z(lxc, lyc, False)
    phis = np.linspace(0, np.pi, 7)
    Cl = np.stack([np.full(7, lxc), lyc + la * np.cos(phis), zb - ld * np.sin(phis) + 2 / S], 1)
    Tl = np.gradient(Cl, axis=0); Tl /= np.linalg.norm(Tl, axis=1, keepdims=True); E1 = np.tile([1., 0, 0], (7, 1)); E2 = np.cross(Tl, E1)
    hwl = (lx1 - lx0) / 2
    prof = np.array([(hwl, 0), (hwl * .96, lt), (-hwl * .96, lt), (-hwl, 0)]) - np.array([0, lt / 2])
    P['loop'] = G.tube(Cl, prof, E1, E2)
    meta['origin'] = [float(lxc), float(lyc), float(zb - ld / 2)]
    # tabs: thin plates on the back surface above and below the arch
    def plate(u0, v0, u1, v1, th=7 / S):
        xa, xb_ = bx(u1), bx(u0); ya, yb = by(v1), by(v0); xs_ = [xa, xb_, xb_, xa]; ys_ = [ya, ya, yb, yb]
        zs = [wood_z(x, yv, False) for x, yv in zip(xs_, ys_)]
        Vp = [(x, yv, z + 1 / S) for x, yv, z in zip(xs_, ys_, zs)] + [(x, yv, z - th) for x, yv, z in zip(xs_, ys_, zs)]
        F = [(4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        c = np.mean(Vp, 0) + np.array([0, 0, th]); return G.orient_out(np.array(Vp), F, c)
    P['tabs'] = G.merge([plate(1563, 192, 1648, 236), plate(1563, 452, 1648, 503)])
    # hand strap: riveted at both ends, bowed out in the middle
    hx_ = np.array([bx(1711), bx(1760), bx(1818), bx(1876), bx(1926)]); hyc = by(340); hh = (by(311) - by(368)) / 2
    bow = np.array([0, 10, 14, 10, 0]) / S
    Ch = np.stack([hx_, np.full(5, hyc) - np.array([0, 3, 5, 3, 0]) / S, [wood_z(x, hyc, False) - 3 / S for x in hx_] - bow], 1)
    Th = np.gradient(Ch, axis=0); Th /= np.linalg.norm(Th, axis=1, keepdims=True); E1 = np.tile([0, 1., 0], (5, 1)); E2 = np.cross(Th, E1)
    ht = 8 / S; prof = np.array([(hh, -ht / 2), (hh, ht / 2), (-hh, ht / 2), (-hh, -ht / 2)])
    P['strap'] = G.tube(Ch, prof, E1, E2)
    # rivets (gold domes): two on the loop tabs, two on the strap ends
    rv = []
    for (u, v), base in (((1606, 214), 'tab'), ((1606, 478), 'tab'), ((1736, 349), 'strap'), ((1907, 349), 'strap')):
        x, yv = bx(u), by(v); z = wood_z(x, yv, False) - (7 / S if base == 'tab' else 8 / S + 1 / S)
        rv.append(G.pyramid((x, yv, z), (0, 0, -1), (1, 0, 0), 18 / S, 12 / S, K=5, rot=np.pi / 2))
    P['rivets'] = G.merge(rv)
    return P, meta
# ---------------- dense subdivision ----------------
ND = {'L': 28, 'S': 28}
def main():
    PL, ML = lantern_low(); PS, MS = shield_low()
    # shift the shield so the origin is the centre of the back loop
    o = np.array(MS['origin'], F32)     # the shield is kept in sheet coordinates here; lowbake moves its origin to the loop centre
    low = {**{'l_' + k: v for k, v in PL.items()}, **{'s_' + k: v for k, v in PS.items()}}
    out = {}; lo = {}; tot = 0; per = {}
    for n, (v, f) in low.items():
        v = np.asarray(v, F32); f = np.asarray(f, np.int64)
        P_, F_, N_, par = G.subdivide(v, f, ND[n[0].upper()]); out[n + '_v'] = P_; out[n + '_f'] = F_; out[n + '_n'] = N_; out[n + '_p'] = par
        lo[n + '_v'] = v; lo[n + '_f'] = f.astype(np.int32); tot += len(F_); per[n] = len(f)
    np.savez(V.ME + 'out/dense.npz', **out); np.savez(V.ME + 'out/low_exact.npz', **lo)
    tl = sum(v for k, v in per.items() if k.startswith('l_')); ts = sum(v for k, v in per.items() if k.startswith('s_'))
    print('game triangles per part', per); print('lantern', tl, 'shield', ts, '| dense total', tot)
    json.dump({'lantern': {k: (v if not isinstance(v, np.ndarray) else v.tolist()) for k, v in ML.items()}, 'shield': {k: v for k, v in MS.items()},
               'shield_origin_shift': o.tolist(), 'per': per}, open(V.ME + 'out/rig.json', 'w'), indent=1, default=float)
    # outline fit pictures
    rl = V.lantern(); rs = V.shield(); res = {}
    vis = (rl[0] * .5).astype(np.uint8)
    for nm, proj in (('front', V.l_front), ('side', V.l_side)):
        m = np.zeros(rl[0].shape[:2], bool)
        for n, (v, f) in PL.items(): m |= G.raster(v, f, proj, m.shape)
        ref = rl[2][nm]; res['lantern_' + nm] = round(G.iou(m, ref), 3)
        vis[ref & ~m] = (255, 0, 0); vis[m & ~ref] = (0, 120, 255); e = m & ~ndi.binary_erosion(m); vis[e] = (255, 255, 0)
    vis2 = (rs[0] * .5).astype(np.uint8)
    for nm, proj in (('front', V.s_front), ('side', V.s_side), ('back', V.s_back)):
        m = np.zeros(rs[0].shape[:2], bool)
        for n, (v, f) in PS.items(): m |= G.raster(v, f, proj, m.shape)
        ref = rs[2][nm]; res['shield_' + nm] = round(G.iou(m, ref), 3)
        vis2[ref & ~m] = (255, 0, 0); vis2[m & ~ref] = (0, 120, 255); e = m & ~ndi.binary_erosion(m); vis2[e] = (255, 255, 0)
    cv2.imwrite(V.ME + 'out/sculpt_fit.png', cv2.cvtColor(np.vstack([vis, vis2]), cv2.COLOR_RGB2BGR))
    print('game-shape outline IoU', res)
if __name__ == '__main__': main()
