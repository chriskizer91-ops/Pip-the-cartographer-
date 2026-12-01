# Star Compass: exact faceted game meshes + their dense copies (every facet split into ~1.5 px triangles) for painting.
# Units: origin = centre of the case, standing upright, face toward +z, hinge on top. 0.6 across (case radius 0.3).
# Three rigid groups: case (body, hinge knuckles, catch), lid (pivot = hinge axis; closed pose stored), needle (pivot = centre, turns
# about z). Each low face carries a paint id (bezel, face, lid inside, lid rim, lid outside, star, hinge gold / brown, plates, studs,
# needle, needle gem) so the painter keeps every part to its own drawn pixels and colours.
import numpy as np, sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
F32 = np.float32
N = 16                                  # sides of the case and lid
R = .30
HINGE = (0., .318, .046)                # hinge axis (along x): y, z of the lid's pivot
# Both drawings put the face (and the lid's inner ring) a little high in the case - the bezel is thinner at the top than at the bottom.
# The face and its lip are moved up by FACE_DY and the face is the drawn size (radius FACE_R); the needle turns about the face's centre.
FACE_DY = .0375; FACE_R = .2245
PIDS = ['bezel', 'face', 'lid_in', 'lid_rim', 'lid_out', 'star', 'hinge_g', 'hinge_b', 'plate', 'stud', 'needle', 'ngem']
GLOW = {'needle': 1., 'ngem': 1.}
def lab(f, name): return np.full(len(f), PIDS.index(name), np.int16)
def centroids(v, f): return v[f].mean(1)
def case_body():
    prof = [(-.060, .238), (-.048, .287), (-.030, R), (.012, R), (.032, .284), (.042, .257), (.031, .240)]
    v, f = P.lathe((0, 0, 0), (0, 0, 1), prof, n=N, spin=np.pi / N, hint=(0, 1, 0))
    c = centroids(v, f); r = np.hypot(c[:, 0], c[:, 1]); face = (np.abs(c[:, 2] - .031) < 1e-4) & (r < .239)
    rv = np.hypot(v[:, 0], v[:, 1]); inner = (rv < .26) & (v[:, 2] > 0)          # the lip ring and the face
    k = np.where(rv < .245, FACE_R / .240, (FACE_R + .017) / .257); v = v.copy(); v[inner, :2] *= k[inner, None]; v[inner, 1] += FACE_DY
    L = np.where(face, PIDS.index('face'), PIDS.index('bezel')).astype(np.int16)
    return v, f, L
def lid_body():
    prof = [(.062, .232), (.050, .249), (.046, .285), (.052, R), (.078, R), (.096, .272), (.102, .238)]
    v, f = P.lathe((0, 0, 0), (0, 0, 1), prof, n=N, spin=np.pi / N, hint=(0, 1, 0))
    c = centroids(v, f); r = np.hypot(c[:, 0], c[:, 1]); n = P.fnormals(v, f)
    L = np.full(len(f), PIDS.index('lid_out'), np.int16)
    L[(r < .249) & (c[:, 2] < .066)] = PIDS.index('lid_in')
    L[(r >= .245) & (n[:, 2] < -.3)] = PIDS.index('lid_rim')
    # the embossed four-point star on the lid (N/S arms longer than E/W, as drawn)
    z0, z1 = .1015, .117; tips = [(0, .158), (.122, 0), (0, -.158), (-.122, 0)]; inner = .042
    pts = []
    for k in range(4):
        pts.append(tips[k]); a = np.pi / 4 + k * np.pi / 2 * -1 + np.pi / 2 * 0
    ring = []
    for k in range(4):
        ring.append((tips[k][0], tips[k][1], z0)); a = np.arctan2(tips[k][1], tips[k][0]) - np.pi / 4
        ring.append((inner * np.cos(a), inner * np.sin(a), z0))
    sv = np.array(ring + [(0, 0, z1)], F32); sf = np.array([(i, (i + 1) % 8, 8) for i in range(8)], np.int32); sv, sf = P.orient(sv, sf, np.array((0, 0, z0 - .02), F32))
    return P.merge((v, f), (sv, sf)), np.concatenate([L, lab(sf, 'star')])
def pyramid(c, hx, hy, z0, z1, sgn=1):
    """square stud: base rectangle at z0 (half sizes hx, hy around c), apex at z1 (sgn = which way it faces)"""
    cx, cy = c; v = np.array([(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0), (cx, cy, z1)], F32)
    f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], np.int32); return P.orient(v, f, np.array((cx, cy, z0 - sgn * .01), F32))
def hinge():
    _, yh, zh = HINGE; out = []; L = []
    for (x0, x1, nm) in ((-.124, -.068, 'hinge_g'), (-.066, .066, 'hinge_b'), (.068, .124, 'hinge_g')):
        v, f = P.lathe((0, yh, zh), (1, 0, 0), [(x0, .021), (x1, .021)], n=6, spin=0, hint=(0, 1, 0)); out.append((v, f)); L.append(lab(f, nm))
    v, f = P.merge(*out); return v, f, np.concatenate(L)
def catch():
    # the catch on the case: a leather plate over the bottom of the bezel with a square gold stud (it overlaps the face's rim, as drawn)
    bv, bf = P.box((-.048, -.31, -.004), (.048, -.215, .047)); pv, pf = pyramid((0, -.262), .031, .031, .047, .068)
    v, f = P.merge((bv, bf), (pv, pf)); return v, f, np.concatenate([lab(bf, 'plate'), lab(pf, 'stud')])
def tab():
    # the lid's clasp: a plate wrapped over the lid's free edge, a stud on the outside and one on the inside (the open drawing shows
    # the inside one at the top of the lifted lid, the closed drawing the outside one at the bottom)
    bv, bf = P.box((-.05, -.312, .044), (.05, -.214, .108)); pf1 = pyramid((0, -.263), .032, .032, .108, .13, 1); pf2 = pyramid((0, -.263), .032, .032, .044, .022, -1)
    v, f = P.merge((bv, bf), pf1, pf2); return v, f, np.concatenate([lab(bf, 'plate'), lab(pf1[1], 'stud'), lab(pf2[1], 'stud')])
def needle():
    z0, z1 = .037, .060; tips = [(0, .155), (.15, 0), (0, -.155), (-.15, 0)]; inner = .05; ring = []
    for k in range(4):
        ring.append((tips[k][0], tips[k][1], z0)); a = np.arctan2(tips[k][1], tips[k][0]) - np.pi / 4
        ring.append((inner * np.cos(a), inner * np.sin(a), z0))
    v = np.array(ring + [(0, 0, z1)], F32); f = np.array([(i, (i + 1) % 8, 8) for i in range(8)], np.int32); v, f = P.orient(v, f, np.array((0, 0, z0 - .02), F32))
    gv, gf = P.lathe((0, 0, 0), (0, 0, 1), [(.042, .027), (.068, .012)], n=8, spin=np.pi / 8, cap0=False, cap1=True, hint=(0, 1, 0))
    vv, ff = P.merge((v, f), (gv, gf)); vv = vv + np.array((0, FACE_DY, 0), F32); return vv, ff, np.concatenate([lab(f, 'needle'), lab(gf, 'ngem')])
def build():
    t0 = time.time(); out = {}; info = {}
    (lv, lf), ll = lid_body(); tv, tf, tl = tab(); lv, lf = P.merge((lv, lf), (tv, tf)); ll = np.concatenate([ll, tl])
    cv, cf, cl = case_body(); hv, hf, hl = hinge(); kv, kf, kl = catch(); cv, cf = P.merge((cv, cf), (hv, hf), (kv, kf)); cl = np.concatenate([cl, hl, kl])
    nv, nf, nl = needle()
    for name, (v, f, L), grp in (('case', (cv, cf, cl), 'case'), ('lid', (lv, lf, ll), 'lid'), ('needle', (nv, nf, nl), 'needle')):
        dv, df, dn, src = P.densify_bisect(v, f, edge=float(os.environ.get("CP_EDGE", .0024)))
        out.update(**{name + '_v': dv, name + '_f': df, name + '_n': dn, name + '_pid': L[src], name + '_lv': v, name + '_lf': f, name + '_lpid': L})
        info[name] = dict(kind='exact', group=grp, low=len(f)); print(name, 'low', len(f), 'dense', len(df), round(time.time() - t0, 1), flush=True)
    np.savez(V.D + 'out/compass.npz', **out)
    tot = sum(len(out[k + '_f']) for k in info); low = sum(i['low'] for i in info.values())
    json.dump(dict(pieces=info, pids=PIDS, hinge=HINGE, needle=(0., FACE_DY, 0.), dense=tot, low=low), open(V.D + 'out/compass.json', 'w'), indent=1)
    print('compass dense triangles', tot, 'game triangles', low)
if __name__ == '__main__': build()
