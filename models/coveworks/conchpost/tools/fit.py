# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the shape parameters (shapes.py) to the drawn outline.
# The starting camera comes from the lower post (front face ~30 px, side face ~23 px wide -> yaw ~37 deg) and the stone tops (pitch);
# then camera and shapes are refined together by outline overlap (IoU), in three stages:
#   1. camera + post / arm / stone size, scored with the chain-and-shell box left out
#   2. chain and shell (camera held), scored on the box right of the post
#   3. each stone and grass tuft (camera held), scored on the base
# The drawing is not a strict projection (the arm is drawn level although the camera sees its right end and looks down), so the
# fitted camera is a compromise; the overlap left over is reported.
# Output: out/fit.json (camera + params + stones + grass + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        if len(f) == 0: continue
        u, vv, _ = proj(v); P = np.stack([u - X0, vv - Y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def cam(c): return V.make_proj(dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])))
def nm(loss, x0, sc, rounds=3, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def build(P, ST, GR):
    p, top = S.parts_custom(P, ST, GR); return p, top
def overlay(parts, proj, ref, rgb):
    x0, y0, x1, y1 = V.REG; img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); m = raster(parts, proj)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
    yy, xx = np.mgrid[Y0:Y1, X0:X1]; box = (xx >= 238) & (yy >= 72); box2 = (xx >= 238) & (yy >= 116)          # the shell (the chain above is placed by measurement)          # the chain and shell
    base = yy >= 250
    P = dict(S.P0, spk=.12, lp=.15, lturn=.6, tipo=.12, ch=1.0); ST = [list(s) for s in S.STONES0]; GR = [list(g) for g in S.GRASS0]
    c0 = [np.radians(37), np.radians(22), 100., 183., 314.]
    # ---- stage 1
    k1 = ['y1', 'x2', 'y2', 'x3', 'yA', 'x4', 'wp', 'wz', 'ha', 'sc', 'bt', 'tw', 'y4', 'yr0', 'hr', 'tr']
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(k1, x[5:]))
        # the lower post shows its front and right faces about 30 : 23 px wide -> they turn 30-45 deg to the view (yaw - twist)
        if not (np.radians(30) < c[0] - q['tw'] < np.radians(45)) or not (.03 < q['tr'] < .07 and .08 < q['hr'] < .13) or abs(q['wp'] - q['wz']) > .05 or not (.25 < q['wp'] < .42 and .28 < q['ha'] < .45) or not (-.02 < q['y4'] < .15) or abs(q['tw']) > .35: return 2
        if not (0 < c[0] < 1.4 and np.radians(10) < c[1] < np.radians(35)) or q['wp'] < .1 or q['wz'] < .1 or q['x2'] > 0 or q['x3'] < q['x2'] or q['yA'] < q['y2'] or q['y2'] < q['y1']: return 2
        p, _ = S.parts_custom(q, ST, GR); m = raster([vf for k, vf in p.items() if k not in ('conch', 'spikes') and not k.startswith('link')], cam(c))
        return 1 - iou(m & ~box, ref & ~box)
    sc1 = np.r_[[.06, .05, 5, 4, 4], [max(abs(P[k]) * .1, .02) if k not in ('bt', 'tw', 'y4') else .15 for k in k1]]
    best = None
    for th0, tw0, bt0 in ((37, 0, 0), (25, -.2, -.2), (30, -.1, -.1)):   # (lower yaws fit the arm a little better but twist the post hard)   # multi-start: the arm's plane vs the lower post / base
        q0 = dict(P, tw=tw0, bt=bt0, y4=.05); c0[0] = np.radians(th0)
        x, r = nm(L1, np.r_[c0, [q0[k] for k in k1]], sc1, rounds=2, fev=1200, name='post start yaw %d' % th0)
        if best is None or r > best[1]: best = (x, r)
    x, r1 = nm(L1, best[0], sc1 * .3, rounds=2, name='post refine')
    if os.environ.get('FIT_FAST'): pass
    c = x[:5]; P.update(zip(k1, x[5:]))
    P['lturn'] = float(c[0])            # the face-on links face the drawing's camera, as drawn
    # ---- stage 2: chain + shell
    k2 = ['xr', 'ctop', 'tipo', 'ch', 'r0', 'r1', 'r2', 'r3', 'f0', 'f1', 'f2', 'f3', 'cph', 'lip', 'ctx']
    TIPS = [(270.8, 123.3), (308.3, 123.3), (242.5, 171.7), (255.0, 203.0), (341.7, 168.3)]   # drawn spike tips (sheet px)
    def tips3d(q, cc):
        _, _, bottom = S.chain_links(q); v, f, a, rings = S.conch_rings(q, bottom + .03); NN = S.CN; body = v[1 + NN:1 + 4 * NN]
        pr = cam(cc); u, vv, dep = pr(body); out = []
        nb = body - np.array([q['xr'] + q['ctx'], body[:, 1].mean(), 0]); nb[:, 1] = 0; front = nb @ pr.D > -.02
        for tu, tv in TIPS:
            j = int(np.argmin(np.where(front, (u - tu) ** 2 + (vv - tv) ** 2, 1e9))); camd = dict(th=cc[0], ph=cc[1], s=cc[2], u0=cc[3], v0=cc[4])   # shoulder ring and below
            out.append(V.pic_on_plane(camd, tu, tv, pr.D.astype(np.float64), float(body[j] @ pr.D)).tolist())
        return out
    def L2(x):
        q = dict(P); q.update(zip(k2, x)); q['spike_tips'] = tips3d(q, c)
        if min(q['ch'], q['r0'], q['r1'], q['r2'], q['r3']) <= .05 or q['r0'] > q['r1'] or not (.04 < q['f0'] < q['f1'] < q['f2'] < q['f3'] < .92) or abs(q['ctx']) > .12 or not (.8 < q['ch'] < 1.25) or not (-.05 < q['tipo'] < .35) or not (.03 < q['lip'] < .25): return 2
        lk, tp, _ = S.chain_links(q); pt = (tp[1] - q['lh'] + 1.2 * q['lr'] - (q['ctop'] - .03)) / 2
        if not (.08 < pt < .22): return 2
        p, top_ = S.parts_custom(q, ST, GR); m = raster([vf for k, vf in p.items() if k in ('conch', 'spikes')], cam(c))
        _, _, bottom = S.chain_links(q); v_, _, _, _ = S.conch_rings(q, bottom + .03); body = v_[1 + S.CN:1 + 4 * S.CN]
        long_ = sum(max(0, min(np.linalg.norm(body - np.asarray(t), axis=1)) - .16) for t in q['spike_tips'])   # spikes no longer than drawn
        return 1 - iou(m & box2, ref & box2) + long_
    P['ctop'] = float(V.pic_on_plane(dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4]), 292, 127, (0, 0, 1), 0.0)[1])
    best = None
    for cph0 in (.9, 1.3, 1.7):          # multi-start: which way the shell's lip column faces
        q0 = dict(P, cph=cph0); x, r2 = nm(L2, [q0[k] for k in k2], [max(abs(q0[k]) * .12, .03) for k in k2], rounds=2, fev=1200, name='shell lip %.1f' % cph0)
        if best is None or r2 > best[1]: best = (x, r2)
    x, r2 = nm(L2, best[0], [max(abs(P[k]) * .04, .01) for k in k2], rounds=1, name='shell refine')
    P.update(zip(k2, x)); P['spike_tips'] = tips3d(P, c)
    # ---- stage 3: stones and grass placed where the drawing shows them: each block's top-face centre (sheet px) back-projected onto
    # the plane of its top (height h), sizes read off its drawn faces; tufts stand on the ground under their drawn centres
    camd = dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4]); P['sc'] = 1.0
    def unturn(x, z):
        cb, sb = np.cos(P['bt']), np.sin(P['bt']); return cb * x - sb * z, sb * x + cb * z      # inverse of shapes.base_turn
    BLOCKS = [((143, 262), .46, .17, .16, 4), ((223, 260), .46, .17, .17, -3), ((158, 294), .3, .14, .15, 2), ((196, 297), .35, .24, .19, -2), ((236, 290), .3, .14, .16, 5)]
    TUFTS = [((136, 322), .36, .26), ((248, 322), .25, .16)]
    ST = []
    for (u, v), h, hx, hz, t in BLOCKS:
        p3 = V.pic_on_plane(camd, u, v, (0, 1, 0), h); x, z = unturn(p3[0], p3[2]); ST.append([x, z, hx, hz, h, t])
    GR = []
    for (u, v), h, sp in TUFTS:
        p3 = V.pic_on_plane(camd, u, v, (0, 1, 0), 0.0); x, z = unturn(p3[0], p3[2]); GR.append([x, z, h, sp])
    p, _ = S.parts_custom(P, ST, GR); m = raster(list(p.values()), cam(c)); r3 = iou(m & base, ref & base); print('base IoU placed %.4f' % r3)
    # then small moves only (each block within 12 cm and 8 cm of height of where it was placed, sizes 13-26 cm half-widths, near cubes)
    S0 = [list(s) for s in ST]; G0 = [list(g) for g in GR]
    def clear(g, st):
        for s in st:
            R = S.rot_y(-np.radians(s[5])); q = R @ np.array([g[0] - s[0], 0, g[1] - s[1]])
            if abs(q[0]) < s[2] + .035 and abs(q[2]) < s[3] + .035: return False
        return True
    for g in G0:                 # start each tuft clear of the stones: step it outward from the base centre until it is
        d = np.array([g[0], g[1]]); d /= np.linalg.norm(d)
        while not clear(g, S0): g[0] += d[0] * .01; g[1] += d[1] * .01
    def unpack3(x):
        st = [list(s) for s in S0]; gr = [list(g) for g in G0]; i = 0
        for s in st: s[0], s[1], s[2], s[3], s[4] = x[i:i + 5]; i += 5
        for g in gr: g[0], g[1], g[2], g[3] = x[i:i + 4]; i += 4
        return st, gr
    def L3(x):
        st, gr = unpack3(x)
        for s, s0 in zip(st, S0):
            if abs(s[0] - s0[0]) > .12 or abs(s[1] - s0[1]) > .12 or abs(s[4] - s0[4]) > .08 or not (.13 < s[2] < .26 and .13 < s[3] < .26 and .75 < s[2] / s[3] < 1.35): return 2
        for g, g0 in zip(gr, G0):
            if abs(g[0] - g0[0]) > .1 or abs(g[1] - g0[1]) > .1 or abs(g[2] - g0[2]) > .06 or abs(g[3] - g0[3]) > .06: return 2
        for g in gr:                         # a tuft must stand clear of every stone (or it is buried)
            for s in st:
                R = S.rot_y(-np.radians(s[5])); q = R @ np.array([g[0] - s[0], 0, g[1] - s[1]])
                if abs(q[0]) < s[2] + .03 and abs(q[2]) < s[3] + .03: return 2
        p, _ = S.parts_custom(P, st, gr); m = raster(list(p.values()), cam(c))
        return 1 - iou(m & base, ref & base)
    x = np.r_[[v for s in S0 for v in s[:5]], [v for g in G0 for v in g]]
    blocks = [list(range(5 * i, 5 * i + 5)) for i in range(len(S0))] + [list(range(5 * len(S0) + 4 * j, 5 * len(S0) + 4 * j + 4)) for j in range(len(G0))]
    for ps in range(3):
        for b in blocks:
            def Lb(y, b=b):
                z = x.copy(); z[b] = y; return L3(z)
            y, r3 = nm(Lb, x[b], np.full(len(b), .025 / (ps + 1)), rounds=1, fev=300, name='base pass %d' % ps); x[b] = y
    ST, GR = unpack3(x); print('base IoU %.4f' % r3)
    p, top = S.parts_custom(P, ST, GR); m = raster(list(p.values()), cam(c)); tot = iou(m, ref)
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: (v if k == 'spike_tips' else float(v)) for k, v in P.items()},
               stones=[[float(a) for a in s] for s in ST], grass=[[float(a) for a in g] for g in GR], iou=dict(post=r1, shell=r2, base=r3, all=tot))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU all %.3f' % tot, {k: round(v, 3) for k, v in P.items() if k != 'spike_tips'})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(list(p.values()), cam(c), ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
