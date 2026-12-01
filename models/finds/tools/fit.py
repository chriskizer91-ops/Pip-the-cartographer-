# Fit cameras and shape parameters to the drawn outlines (orthographic three-quarter cameras, see views.py).
#  chest: one camera angle (yaw, pitch) and scale for all three chest drawings; the closed drawing fits the body, lid, caps and plate,
#         the two open drawings fit their own picture position and lid angle.  Starting values were read off the zoomed drawings
#         (box edges: front bottom edge slope ~0.10, side bottom edge slope ~-0.6 -> yaw ~22-27 deg, pitch ~13-14 deg).
#  pedestal: its own camera from its box edges + the five stacked blocks.
# Output: out/cams.json, out/params.json, out/fit_*.png (outline overlays)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
def raster(parts, proj, shape, reg):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1)
        pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def shade(parts, proj, shape, reg, bgimg=None):
    """flat-shaded preview (painter's order) for checking"""
    x0, y0, x1, y1 = reg; img = np.full((y1 - y0, x1 - x0, 3), 200, np.uint8) if bgimg is None else bgimg[y0:y1, x0:x1].copy()
    L = np.array([-.4, .8, .45]); L /= np.linalg.norm(L); tris = []
    for v, f in parts:
        u, vv, d = proj(v); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        fd = (n @ proj.D) > 0
        for t, ok, nn in zip(f, fd, n):
            if ok: tris.append((d[t].mean(), np.stack([u[t] - x0, vv[t] - y0], 1), .35 + .65 * max(0, nn @ L)))
    tris.sort(key=lambda x: x[0])
    for _, P, l in tris: cv2.fillPoly(img, [np.round(P * 4).astype(np.int32)], (int(230 * l), int(170 * l), int(110 * l)), lineType=cv2.LINE_AA, shift=2)
    return img
def cam(th, ph, s, u0, v0): return V.make_proj(dict(th=float(th), ph=float(ph), s=float(s), u0=float(u0), v0=float(v0)))
# ---------------------------------------------------------------- chest
CK = ['D', 'Hb', 'lip', 'Hl', 'a', 'e', 'b']
ANG = {'chestMid': (.2, .7), 'chestOpen': (1.65, 1.85)}   # the open drawing shows the lid swung right back (its inside facing us): kept near 100 deg
def chest_fit():
    rgb, M, C, bg = V.masks(); P = dict(S.CHEST0)
    regs = {k: V.REG[k] for k in ('chest', 'chestMid', 'chestOpen')}
    ref = {k: M[k][r[1]:r[3], r[0]:r[2]] for k, r in regs.items()}
    th, ph, s = np.radians(24), np.radians(13.5), 312.
    pos = {'chest': [271, 412, 0.], 'chestMid': [765, 418, .4], 'chestOpen': [1253, 418, 1.75]}
    def unpack(x):
        q = dict(P); q.update({k: float(v) for k, v in zip(CK, x[5:5 + len(CK)])}); return x[0], x[1], x[2], x[3], x[4], q
    def loss_closed(x):
        th, ph, s, u0, v0, q = unpack(x)
        if min(q.values()) <= 0 or q['a'] >= 1 or q['b'] >= q['a']: return 2
        parts = list(S.chest_all(q, 0, False).values())
        return 1 - iou(raster(parts, cam(th, ph, s, u0, v0), None, regs['chest']), ref['chest'])
    x0 = np.r_[th, ph, s, pos['chest'][:2], [P[k] for k in CK]]
    sc = np.r_[.05, .04, 10, 4, 4, [P[k] * .12 for k in CK]]
    best = None
    for it in range(3):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss_closed, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=2500, xatol=1e-4, fatol=1e-5))
        x0 = r.x; sc = sc * .5; print('closed chest fit', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    th, ph, s, u0, v0, q = unpack(x0); P = q; out = {'chest': dict(th=th, ph=ph, s=s, u0=u0, v0=v0)}; res = {'chest': 1 - r.fun}
    for k in ('chestMid', 'chestOpen'):
        def loss_open(y):
            if not ANG[k][0] <= y[2] <= ANG[k][1]: return 2
            parts = list(S.chest_all(P, y[2], True).values()); return 1 - iou(raster(parts, cam(th, ph, s, y[0], y[1]), None, regs[k]), ref[k])
        y0 = np.array(pos[k]); bestk = (9, None)
        for a0 in (pos[k][2] - .08, pos[k][2], pos[k][2] + .08):
            y = np.array([y0[0], y0[1], a0]); init = np.vstack([y, y + [5, 0, 0], y + [0, 5, 0], y + [0, 0, .12]])
            r = minimize(loss_open, y, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=600, xatol=1e-4, fatol=1e-5))
            if r.fun < bestk[0]: bestk = (r.fun, r.x)
        out[k] = dict(th=th, ph=ph, s=s, u0=bestk[1][0], v0=bestk[1][1], ang=bestk[1][2]); res[k] = 1 - bestk[0]
        print(k, 'lid angle %.1f deg' % np.degrees(bestk[1][2]), 'IoU %.4f' % res[k], flush=True)
    return out, P, res
# ---------------------------------------------------------------- pedestal
PK = ['w1', 'h1', 'w2', 'h2', 'w3', 'h3', 'w4', 'h4', 'w5', 'h5']
def ped_fit():
    rgb, M, C, bg = V.masks(); P = dict(S.PED0); reg = V.REG['ped']; ref = M['ped'][reg[1]:reg[3], reg[0]:reg[2]]
    def unpack(x):
        q = dict(P); q.update({k: float(v) for k, v in zip(PK, x[5:])}); return x[0], x[1], x[2], x[3], x[4], q
    def loss(x):
        th, ph, s, u0, v0, q = unpack(x)
        if min(q[k] for k in PK) <= 0: return 2
        if not (q['w3'] + .04 < q['w2'] < q['w1'] - .04 and q['w3'] + .04 < q['w4'] < q['w5'] - .03): return 2   # the drawn steps
        pp = S.ped_parts(q); parts = [pp['stone'], pp['cap'], pp['disc']]
        return 1 - iou(raster(parts, cam(th, ph, s, u0, v0), None, reg), ref)
    # start: base front width 117..340 px, side 340..404, base footprint centre ~ (262, 925); height 0.9 = 957 - 695 px (+ top depth)
    # band heights read along the front-left edge (plinth 946-893, step 893-870, shaft 870-772, band 772-750, slab 750-716 px)
    P.update(w1=.77, h1=.19, w2=.70, h2=.08, w3=.58, h3=.35, w4=.70, h4=.08, w5=.77, h5=.12)
    x0 = np.r_[np.radians(20), np.radians(13), 290., 262, 935, [P[k] for k in PK]]
    sc = np.r_[.05, .04, 10, 4, 4, [P[k] * .12 for k in PK]]
    for it in range(3):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=2500, xatol=1e-4, fatol=1e-5))
        x0 = r.x; sc = sc * .5; print('pedestal fit', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    th, ph, s, u0, v0, q = unpack(x0)
    return dict(th=th, ph=ph, s=s, u0=u0, v0=v0), q, 1 - r.fun
def overlay(name, parts, proj, reg, refm):
    rgb = V.masks()[0]; img = shade(parts, proj, None, reg, rgb); x0, y0, x1, y1 = reg
    m = raster(parts, proj, None, reg); r = refm[y0:y1, x0:x1]
    e1 = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3))).astype(bool); e2 = r & ~cv2.erode(r.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[e2] = (255, 0, 0); img[e1] = (0, 255, 255)
    a = rgb[y0:y1, x0:x1]; return np.hstack([img, a])
if __name__ == '__main__':
    what = sys.argv[1:] or ['chest', 'ped']
    if what == ['boulder']: what = []
    cams = json.load(open(ME + 'out/cams.json')) if os.path.exists(ME + 'out/cams.json') else {}
    prm = json.load(open(ME + 'out/params.json')) if os.path.exists(ME + 'out/params.json') else {}
    rgb, M, C, bg = V.masks()
    if 'chest' in what:
        c, P, res = chest_fit(); cams.update(c); prm['chest'] = P; prm['chest_iou'] = res
        rows = []
        for k in ('chest', 'chestMid', 'chestOpen'):
            cc = c[k]; parts = list(S.chest_all(P, cc.get('ang', 0), k != 'chest').values())
            rows.append(overlay(k, parts, V.make_proj(cc), V.REG[k], M[k]))
        Wd = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, Wd - r.shape[1]), (0, 0))) for r in rows]
        cv2.imwrite(ME + 'out/fit_chest.png', cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
    if 'ped' in what:
        c, P, res = ped_fit(); cams['ped'] = c; prm['ped'] = P; prm['ped_iou'] = res
        pp = S.ped_parts(P); cv2.imwrite(ME + 'out/fit_ped.png', cv2.cvtColor(overlay('ped', [pp['stone'], pp['cap'], pp['disc']], V.make_proj(c), V.REG['ped'], M['ped']), cv2.COLOR_RGB2BGR))
    json.dump(cams, open(ME + 'out/cams.json', 'w'), indent=1); json.dump(prm, open(ME + 'out/params.json', 'w'), indent=1)
    print({k: (np.degrees(v['th']).round(1), np.degrees(v['ph']).round(1), round(v['s'], 1)) for k, v in cams.items() if 'th' in v})
def boulder_fit():
    import boulder as BO
    rgb, M, C, bg = V.masks(); reg = V.REG['boulder']; ref = M['boulder'][reg[1]:reg[3], reg[0]:reg[2]]
    W, cam = BO.build(); proj = V.make_proj(cam); hull = S.hull_tris(W)
    res = {'hull': iou(raster([hull], proj, None, reg), ref)}
    parts, _, meta = BO.chunks(W, cam)
    res['chunks'] = iou(raster(list(parts.values()), proj, None, reg), ref)
    print('boulder outline IoU hull %.4f chunks %.4f' % (res['hull'], res['chunks']), {k: len(f) for k, (v, f) in parts.items()}, 'hull tris', len(hull[1]))
    img = overlay('boulder', list(parts.values()), proj, reg, M['boulder']); cv2.imwrite(ME + 'out/fit_boulder.png', cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    np.save(ME + 'out/boulder_pts.npy', W)
    return cam, res, meta
if __name__ == '__main__' and 'boulder' in sys.argv[1:]:
    cams = json.load(open(ME + 'out/cams.json')); prm = json.load(open(ME + 'out/params.json'))
    c, res, meta = boulder_fit(); cams['boulder'] = c; prm['boulder_iou'] = res; prm['boulder'] = meta
    json.dump(cams, open(ME + 'out/cams.json', 'w'), indent=1); json.dump(prm, open(ME + 'out/params.json', 'w'), indent=1)
