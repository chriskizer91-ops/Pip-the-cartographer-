# Fit both drawings' cameras (orthographic, see views.py) and the clam's shape parameters (shapes.py) to the drawn outlines and the
# drawn colour areas: the outline overlap (IoU) plus the overlap of the cream rim bands, the dark gap between the shells (closed
# drawing) and the pearl (open drawing). Each drawing has its own camera; the shape is shared; the lid angle is fitted per drawing.
#   1. closed drawing: camera + outside shape (plan, scallops, band heights, dome, umbo, bottom bands) + closed lid angle
#   2. open drawing: camera + open lid angle + inside shape (lip widths, inner rings) + pearl, the outside held
#   3. both together, small steps
# Output: out/fit.json, dbg/fit.png (per drawing: model classes | drawing classes | outlines cyan = model, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; F32 = np.float32
DCMAX = float(os.environ.get('DCMAX', .05))
PEARL = (1282.0, 876.0, 40.5)      # the drawn pearl's circle (sheet px: centre u, v, radius), measured on the open drawing
def label(parts, proj, reg, view):
    """painter's raster of face classes (far to near); -1 = background"""
    x0, y0, x1, y1 = reg; m = np.full((y1 - y0, x1 - x0), -1, np.int8); T = []; Cs = []; D = []
    for k, (v, f, c) in parts.items():
        u, vv, d = proj(v); P = np.stack([u - x0, vv - y0], 1); T.append(P[f]); D.append(d[f].mean(1))
        cc = c.copy(); cc[cc == 4] = 2 if view == 'closed' else 0; Cs.append(cc)
    T = np.concatenate(T); Cs = np.concatenate(Cs); D = np.concatenate(D); o = np.argsort(D)
    pts = np.round(T[o] * 4).astype(np.int32)
    for t, c in zip(pts, Cs[o]): cv2.fillConvexPoly(m, t, int(c), lineType=cv2.LINE_8, shift=2)
    return m
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
REF = {}
def refs():
    if REF: return REF
    rgb, fgs, _ = V.sheet(); C = V.classes(rgb)
    for k, (x0, y0, x1, y1) in V.REGS.items():
        fg = fgs[k][y0:y1, x0:x1]; c = C[y0:y1, x0:x1].copy(); c[~fg] = -1
        yy, xx = np.mgrid[y0:y1, x0:x1]
        if k == 'open':
            pm = (xx - PEARL[0]) ** 2 + (yy - PEARL[1]) ** 2 <= PEARL[2] ** 2; c[(c == 3) & ~pm] = 1; c[pm & fg] = 3
        else: c[c == 3] = 1
        REF[k] = (fg, c)
    return REF
def posed(P, ang):
    p = S.parts(P); v, f, c = p['lid']; p['lid'] = (S.lid_pose(v, P, ang).astype(F32), f, c); return p
def score(P, cam, view, ang, w=(1., .35, .5, .6)):
    fg, c = refs()[view]; m = label(posed(P, ang), V.make_proj(cam), V.REGS[view], view)
    s = w[0] * iou(m >= 0, fg) + w[1] * iou(m == 1, c == 1) + w[2] * iou(m == 2, c == 2) * (view == 'closed') + w[3] * iou(m == 3, c == 3) * (view == 'open')
    return s / (w[0] + w[1] + (w[2] if view == 'closed' else w[3])), m
def nm(loss, x0, sc, rounds=2, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'score %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def ok(P):
    return (.055 <= P['amp'] < .08 and -.5 < P['zE'] < .3 and .5 < P['hz'] < 1.0 and P['hc'] > .05 and P['hd2'] > .01 and .6 < P['fD2'] < P['fC'] <= 1.03 and .2 < P['fD1'] < P['fD2']
            and P['yl'] + P['hc'] + P['hd2'] + .05 < P['yl'] + P['hd1'] < P['yU'] - .05 and P['hb1'] > .05 and P['hb2'] > .0 and .3 < P['fE'] < P['fB2'] <= 1.02
            and P['yl'] - P['hb1'] - P['hb2'] > .05 and 0 <= P['rh'] < .06 and -.95 * P['b'] < P['zU'] < .2
            and .6 < P['fI'] < .97 and .2 < P['fJ'] < P['fI'] - .1 and .05 < P['hj'] < P['hd1'] - .1 and P['hj'] + .05 < P['hk'] < P['yU'] - P['yl'] - .1
            and .6 < P['fI2'] < .97 and .2 < P['fJ2'] < P['fI2'] - .1 and .05 < P['hj2'] < P['hk2'] - .03 and P['hk2'] < P['yl'] - .08
            and .15 < P['rp'] < .5 and -.6 < P['zp'] < .3 and -.6 < P['zK'] < .2 and -.6 < P['zK2'] < .3 and .035 <= P['dc'] < DCMAX)
def overlay(P, cams, angs):
    rows = []; rgb, fgs, _ = V.sheet(); cols = np.array([(240, 120, 130), (250, 220, 170), (90, 20, 40), (120, 160, 255)], np.uint8)
    for view in ('closed', 'open'):
        fg, c = refs()[view]; _, m = score(P, cams[view], view, angs[view]); x0, y0, x1, y1 = V.REGS[view]
        A = np.zeros(m.shape + (3,), np.uint8); A[m >= 0] = cols[m[m >= 0]]; B = np.zeros_like(A); B[c >= 0] = cols[c[c >= 0]]
        O = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
        O[er(fg)] = (255, 0, 0); O[er(m >= 0)] = (0, 255, 255); rows.append(np.hstack([A, B, O]))
    w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(np.vstack(rows), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
KC = ['th', 'ph', 's', 'u0', 'v0']
def main():
    P = dict(S.P0, amp=.06, dc=.042)
    # starting cameras: 300 px across 2.4 m; origin under the drawings' centres
    cams = {'closed': dict(th=0.0, ph=np.radians(25), s=120., u0=920., v0=937.), 'open': dict(th=0.0, ph=np.radians(28), s=120., u0=1283., v0=945.)}
    angs = {'closed': P['dc'], 'open': P['do']}
    k1 = ['a', 'b', 'amp', 'hz', 'yl', 'hc', 'fC', 'hd2', 'fD2', 'hd1', 'fD1', 'rh', 'yU', 'zU', 'hb1', 'hb2', 'fB2', 'fE', 'zE', 'dc']
    def L1(x):
        cam = dict(zip(KC, x[:5])); q = dict(P); q.update(zip(k1, x[5:]))
        if not ok(q) or abs(cam['th']) > .3: return 2
        return 1 - score(q, cam, 'closed', q['dc'])[0]
    sc = np.r_[[.03, .05, 4, 3, 3], [max(abs(P[k]) * .12, .02) for k in k1]]
    x, r1 = nm(L1, np.r_[[cams['closed'][k] for k in KC], [P[k] for k in k1]], sc, rounds=3, fev=2500, name='closed')
    cams['closed'] = dict(zip(KC, map(float, x[:5]))); P.update(zip(k1, map(float, x[5:])))
    k2 = ['do', 'fI', 'hj', 'fJ', 'hk', 'zK', 'fI2', 'hj2', 'fJ2', 'hk2', 'zK2', 'zp', 'rp']
    def L2(x):
        cam = dict(zip(KC, x[:5])); q = dict(P); q.update(zip(k2, x[5:]))
        if not ok(q) or abs(cam['th']) > .3 or not (.9 < q['do'] < 2.2) or S.pearl_clear(q) < .03: return 2
        return 1 - score(q, cam, 'open', q['do'])[0]
    P['hk'] = min(P['yU'] - P['yl'] - .12, max(P['hk'], .5)); P['hj'] = min(P['hd1'] - .12, max(P['hj'], .25))
    while S.pearl_clear(P) < .03 and P['rp'] > .2: P['rp'] -= .01
    print('start: pearl clearance %.3f, radius %.3f' % (S.pearl_clear(P), P['rp']))
    best = None
    for do0 in (1.3, 1.65, 1.95):
        q0 = dict(P, do=do0); sc = np.r_[[.03, .05, 4, 3, 3], [max(abs(q0[k]) * .12, .02) for k in k2]]
        x, r2 = nm(L2, np.r_[[cams['open'][k] for k in KC], [q0[k] for k in k2]], sc, rounds=2, fev=1500, name='open lid %.2f' % do0)
        if best is None or r2 > best[1]: best = (x, r2)
    x = best[0]; cams['open'] = dict(zip(KC, map(float, x[:5]))); P.update(zip(k2, map(float, x[5:])))
    # 3: everything together
    ks = k1 + k2
    def L3(x):
        c1 = dict(zip(KC, x[:5])); c2 = dict(zip(KC, x[5:10])); q = dict(P); q.update(zip(ks, x[10:]))
        if not ok(q) or S.pearl_clear(q) < .03: return 2
        return 1 - .5 * (score(q, c1, 'closed', q['dc'])[0] + score(q, c2, 'open', q['do'])[0])
    x0 = np.r_[[cams['closed'][k] for k in KC], [cams['open'][k] for k in KC], [P[k] for k in ks]]
    sc = np.r_[[.01, .015, 1.5, 1, 1] * 2, [max(abs(P[k]) * .04, .008) for k in ks]]
    x, r3 = nm(L3, x0, sc, rounds=1, fev=3000, name='both')
    cams['closed'] = dict(zip(KC, map(float, x[:5]))); cams['open'] = dict(zip(KC, map(float, x[5:10]))); P.update(zip(ks, map(float, x[10:])))
    angs = {'closed': P['dc'], 'open': P['do']}
    res = {}
    for view in ('closed', 'open'):
        fg, c = refs()[view]; s_, m = score(P, cams[view], view, angs[view]); res[view] = dict(score=s_, sil=iou(m >= 0, fg), cream=iou(m == 1, c == 1), dark=iou(m == 2, c == 2), pearl=iou(m == 3, c == 3))
    json.dump(dict(cams=cams, P=P, res=res), open(ME + 'out/fit.json', 'w'), indent=1)
    for view in cams: print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(cams[view]['th']), np.degrees(cams[view]['ph']), cams[view]['s']), view, {k: round(v, 3) for k, v in res[view].items()})
    print({k: round(v, 3) for k, v in P.items()})
    overlay(P, cams, angs)
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'show':
        F = json.load(open(ME + 'out/fit.json')); overlay(F['P'], F['cams'], {'closed': F['P']['dc'], 'open': F['P']['do']})
    else: main()
