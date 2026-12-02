# Fit both drawings' cameras (orthographic, see views.py) and the drawbridge's shape parameters (shapes.py) to the drawn outlines and
# drawn colour areas: outline overlap (IoU) plus the overlap of the orange banners, the wood (deck, plates, rods) and the iron (chains,
# rings, caps). The plants (green leaves, pink flower) are not part of the fitted shape: their pixels are left out of the score.
# Each drawing has its own camera; the shape is shared; the deck angle is fitted for the raised drawing (the lowered one is flat).
#   1. lowered drawing: camera + towers + deck     2. raised drawing: camera + deck angle (shape held)     3. both together, small steps
# Output: out/fit.json, dbg/fit.png (per drawing: model classes | drawing classes | outlines cyan = model, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; F32 = np.float32
GCLS = {'stone': 0, 'plate': 1, 'ring': 3, 'rod': 1, 'banner': 2, 'deck_top': 1, 'deck_side': 1, 'deck_under': 1, 'brace': 1, 'iron': 3, 'link': 3, 'leaf': 4, 'flower': 5}
GMAP = np.array([GCLS[g] for g in S.GR], np.int8)
def label(parts, proj, reg):
    x0, y0, x1, y1 = reg; m = np.full((y1 - y0, x1 - x0), -1, np.int8); T = []; Cs = []; D = []
    for v, f, g in parts:
        keep = ~np.isin(g, [S.GR.index('leaf'), S.GR.index('flower')]); f = f[keep]; g = g[keep]      # the plants are not fitted
        u, vv, d = proj(v); P = np.stack([u - x0, vv - y0], 1); T.append(P[f]); D.append(d[f].mean(1)); Cs.append(GMAP[g])
    T = np.concatenate(T); Cs = np.concatenate(Cs); D = np.concatenate(D); o = np.argsort(D)
    pts = np.round(T[o] * 4).astype(np.int32)
    for t, c in zip(pts, Cs[o]): cv2.fillConvexPoly(m, t, int(c), lineType=cv2.LINE_8, shift=2)
    return m
def iou(a, b, care): return float((a & b & care).sum() / max(1, ((a | b) & care).sum()))
REF = {}
def refs():
    if REF: return REF
    rgb, fgs, _ = V.sheet(); C = V.classes(rgb)
    for k, (x0, y0, x1, y1) in V.REGS.items():
        fg = fgs[k][y0:y1, x0:x1]; c = C[y0:y1, x0:x1].copy(); c[~fg] = -1
        care = ~ndi.binary_dilation((c == 4) | (c == 5), iterations=4)
        if k == 'lowered': care[(np.arange(y1 - y0)[:, None] + y0 > 840) & (np.arange(y1 - y0)[:, None] + y0 < 905) & (np.arange(x1 - x0)[None] + x0 > 1200) & (np.arange(x1 - x0)[None] + x0 < 1245)] = False   # a stray chain drawn off the right tower's inner side
        REF[k] = (fg, c, care)
    return REF
# hand-measured landmarks on the sheet (px): rings L/R, chain ends L/R (at the deck tip corners), deck corners
LM = {'lowered': dict(ring=[(967, 747), (1265, 745)], tip=[(1070, 957), (1345, 940)], near=[(1042, 1000), (1370, 975)], far=[(1005, 907), (1315, 897)]),
      'raised': dict(ring=[(237, 737), (507, 735)], tip=[(340, 802), (545, 767)], near=[(340, 775), (585, 775)], far=[(275, 940), (470, 935)])}
def landmarks(P, view):
    a = 0.0 if view == 'lowered' else P['ar']; an = S.anchors(P, a); W, L, td, zh = P['W'], P['L'], P['td'], P['zh']
    if view == 'lowered': near = [(-W / 2, td, zh + L), (W / 2, td, zh + L)]; far = [(-W / 2, td, zh), (W / 2, td, zh)]
    else: near = S.deck_pose([(-W / 2, td / 2, zh + L), (W / 2, td / 2, zh + L)], P, a); far = [(-W / 2, 0, zh), (W / 2, 0, zh)]
    return dict(ring=[x[0] for x in an], tip=[x[1] for x in an], near=list(near), far=list(far))
def lm_err(P, cam, view):
    proj = V.make_proj(cam); m = landmarks(P, view); e = []
    for k, pts in LM[view].items():
        u, v, _ = proj(np.array(m[k], np.float64)); e += list(np.hypot(u - np.array(pts)[:, 0], v - np.array(pts)[:, 1]))
    return float(np.mean(e))
def score(P, cam, view, w=(1., .3, .25, .2), lmw=.08):
    fg, c, care = refs()[view]; a = 0.0 if view == 'lowered' else P['ar']
    m = label(S.posed(P, a), V.make_proj(cam), V.REGS[view])
    s = w[0] * iou(m >= 0, fg, care) + w[1] * iou(m == 2, c == 2, care) + w[2] * iou(m == 1, c == 1, care) + w[3] * iou(m == 3, c == 3, care)
    return s / sum(w) - lmw * min(1.5, lm_err(P, cam, view) / 25.), m
def nm(loss, x0, sc, rounds=2, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'score %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def ok(P):
    if min(P[k] for k in ('hw', 'hd', 'hs', 'hc', 'ht', 'hst', 'W', 'L', 'td', 'pw', 'bw', 'bl', 'nd')) <= .05: return False
    for sd in ('L', 'R'):
        tx = P['tx' + sd]; inner = tx - P['hw'] - P['a1' + sd]
        if inner < P['W'] / 2 + .03 or P['a0' + sd] < -.3 or P['a1' + sd] < -P['hw'] or P['a0' + sd] > P['hw'] or tx - P['hw'] < .8: return False
    return (.2 < P['kt'] < .95 and 0 <= P['co'] < .2 and P['hst'] < 1.6 and -.5 < P['zs'] < 1.6 and .85 * P['hw'] < P['hd'] < 1.25 * P['hw'] and .15 < P['td'] < .38 and -1.6 < P['zh'] < .6 and (P['zh'] > -.02 or P['W'] / 2 + .03 < min(P['txL'], P['txR']) - P['hw'])
            and .15 < P['ar'] < 1.5 and .15 < P['pin'] < P['hw'] and 1 < P['yp'] < P['hs'] - .2 and .2 < P['bout'] < P['hw'] - .1
            and P['yb'] < P['hs'] and P['yb'] - P['bl'] > P['hst'] + .1 and P['nd'] < P['bl'] * .5 and P['bw'] < 1.2 and 2 < P['L'] < 9)
def overlay(P, cams):
    rows = []; rgb, fgs, _ = V.sheet(); cols = np.array([(150, 140, 120), (160, 90, 30), (255, 60, 20), (60, 120, 255), (40, 200, 40), (255, 120, 220)], np.uint8)
    for view in V.VIEWS:
        fg, c, care = refs()[view]; _, m = score(P, cams[view], view); x0, y0, x1, y1 = V.REGS[view]
        A = np.zeros(m.shape + (3,), np.uint8); A[m >= 0] = cols[m[m >= 0]]; B = np.zeros_like(A); B[c >= 0] = cols[c[c >= 0]]
        O = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
        O[er(fg)] = (255, 0, 0); O[er(m >= 0)] = (0, 255, 255); rows.append(np.hstack([A, B, O]))
    w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
KC = ['th', 'ph', 's', 'u0', 'v0']
KS = ['txL', 'txR', 'hw', 'hd', 'hs', 'hc', 'ht', 'kt', 'co', 'hst', 'zs', 'a0L', 'a1L', 'a0R', 'a1R', 'W', 'L', 'td', 'zh', 'pin', 'yp', 'pw', 'bout', 'yb', 'bw', 'bl', 'nd']
def stage0(P, cams):
    """least squares on the hand-measured landmarks of both drawings: both cameras + tower spacing, deck size, hinge, rings, raised angle"""
    from scipy.optimize import least_squares
    ks = ['W', 'L', 'yp', 'ar']
    TC = {'lowered': (920, 1318), 'raised': (190, 554)}       # drawn tower centres (u)
    def res(x):
        q = dict(P); q.update(zip(ks, x[10:])); out = []
        for i, vw in enumerate(V.VIEWS):
            cam = dict(zip(KC, x[i * 5:i * 5 + 5])); proj = V.make_proj(cam); m = landmarks(q, vw)
            for k, pts in LM[vw].items():
                u, v, _ = proj(np.array(m[k], np.float64)); out += list(u - np.array(pts)[:, 0]) + list(v - np.array(pts)[:, 1])
            u, v, _ = proj(np.array([(-q['txL'], 2, -q['hd']), (q['txR'], 2, -q['hd'])])); out += list(2 * (u - np.array(TC[vw])))
            out += [300 * (cam['ph'] - .21), 150 * (cam['th'] + .06)]
        out += [300 * (x[1] - x[6])]                                                           # one pitch for both drawings (same sheet)                      # soft prior: the kit's usual camera (about 15 deg down, a little from the left)
        out += [30 * min(0, q['tx' + sd] - q['hw'] - .3 - q['W'] / 2 + 1.2) for sd in 'LR']      # the deck may overlap the shafts' fronts a little at most
        return np.array(out)
    x0 = np.r_[[cams['raised'][k] for k in KC], [cams['lowered'][k] for k in KC], [P[k] for k in ks]]
    r = least_squares(res, x0, diff_step=1e-3); x = r.x
    cams['raised'] = dict(zip(KC, map(float, x[:5]))); cams['lowered'] = dict(zip(KC, map(float, x[5:10]))); P.update(zip(ks, map(float, x[10:])))
    rr = res(x)[:-2].reshape(-1); print('stage0 landmark rms px %.1f' % np.sqrt((rr ** 2).mean()), {k: round(P[k], 3) for k in ks},
        {vw: (round(np.degrees(c['th']), 1), round(np.degrees(c['ph']), 1), round(c['s'], 1)) for vw, c in cams.items()})
    return P, cams
def main(again=False):
    P = dict(S.P0)
    if again:
        F = json.load(open(ME + 'out/fit.json')); P = F['P']; cams = F['cams']; return finish(P, cams, rounds=3)
    cams = {'lowered': dict(th=np.radians(-9), ph=np.radians(17), s=79., u0=1119., v0=962.), 'raised': dict(th=np.radians(-9), ph=np.radians(17), s=73., u0=372., v0=955.)}
    P, cams = stage0(P, cams)
    if os.environ.get('STAGE0'): json.dump(dict(cams=cams, P=P, res={}), open(ME + 'out/fit.json', 'w'), indent=1); overlay(P, cams); return
    groups = [['txL', 'txR', 'hw', 'hd', 'hs', 'hc', 'ht', 'kt', 'co'], ['hst', 'zs', 'a0L', 'a1L', 'a0R', 'a1R'], ['W', 'L', 'td', 'zh', 'ar'],
              ['pin', 'yp', 'pw', 'bout', 'yb', 'bw', 'bl', 'nd']]
    def both(q, cl, cr):
        if not ok(q): return 2
        return 1 - .5 * (score(q, cl, 'lowered')[0] + score(q, cr, 'raised')[0])
    for it in range(2):
        for vw in V.VIEWS:
            def Lc(x, vw=vw):
                c = dict(zip(KC, x)); cl = c if vw == 'lowered' else cams['lowered']; cr = c if vw == 'raised' else cams['raised']
                if abs(c['th']) > .5 or not (.05 < c['ph'] < .5): return 2
                return both(P, cl, cr)
            x, r = nm(Lc, [cams[vw][k] for k in KC], [.03, .03, 2, 3, 3], rounds=1, fev=500, name='cam ' + vw); cams[vw] = dict(zip(KC, map(float, x)))
        for g in groups:
            def Lg(x, g=g):
                q = dict(P); q.update(zip(g, x)); return both(q, cams['lowered'], cams['raised'])
            x, r = nm(Lg, [P[k] for k in g], [max(abs(P[k]) * .1, .05) for k in g], rounds=1, fev=150 * len(g), name='shape ' + g[0]); P.update(zip(g, map(float, x)))
    return finish(P, cams)
def finish(P, cams, rounds=2):
    ks = KS + ['ar']
    def L3(x):
        c1 = dict(zip(KC, x[:5])); c2 = dict(zip(KC, x[5:10])); q = dict(P); q.update(zip(ks, x[10:]))
        if not ok(q): return 2
        return 1 - .5 * (score(q, c1, 'lowered')[0] + score(q, c2, 'raised')[0])
    x0 = np.r_[[cams['lowered'][k] for k in KC], [cams['raised'][k] for k in KC], [P[k] for k in ks]]
    sc = np.r_[[.015, .015, 1.5, 1.5, 1.5] * 2, [max(abs(P[k]) * .04, .02) for k in ks]]
    x, r3 = nm(L3, x0, sc, rounds=rounds, fev=int(os.environ.get('FEV', 3000)), name='both')
    cams['lowered'] = dict(zip(KC, map(float, x[:5]))); cams['raised'] = dict(zip(KC, map(float, x[5:10]))); P.update(zip(ks, map(float, x[10:])))
    res = {}
    for view in V.VIEWS:
        fg, c, care = refs()[view]; s_, m = score(P, cams[view], view)
        res[view] = dict(score=s_, lm_px=lm_err(P, cams[view], view), sil=iou(m >= 0, fg, care), banner=iou(m == 2, c == 2, care), wood=iou(m == 1, c == 1, care), iron=iou(m == 3, c == 3, care))
    json.dump(dict(cams=cams, P=P, res=res), open(ME + 'out/fit.json', 'w'), indent=1)
    for view in cams: print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(cams[view]['th']), np.degrees(cams[view]['ph']), cams[view]['s']), view, {k: round(v, 3) for k, v in res[view].items()})
    print({k: round(v, 3) for k, v in P.items()})
    overlay(P, cams)
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'show':
        F = json.load(open(ME + 'out/fit.json')); overlay(F['P'], F['cams'])
    elif len(sys.argv) > 1 and sys.argv[1] == 'init':
        cams = {'lowered': dict(th=np.radians(-9), ph=np.radians(17), s=79., u0=1119., v0=962.), 'raised': dict(th=np.radians(-9), ph=np.radians(17), s=73., u0=372., v0=955.)}
        import time; t = time.time(); print(score(S.P0, cams['lowered'], 'lowered')[0], time.time() - t); overlay(S.P0, cams)
    elif len(sys.argv) > 1 and sys.argv[1] == 'again': main(True)
    else: main()
