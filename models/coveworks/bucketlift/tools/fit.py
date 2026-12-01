# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the shape parameters (shapes.py) to the drawn outline
# (green screen), by outline overlap (IoU), in three stages (the conch post's method):
#   1. camera + frame (footing, post, beam, brace, cap), scored with the pulley / rope / cage area left out
#   2. pulley + plate (camera held), scored on the box round the pulley
#   3. cage + ring + sling + rope line (the pulley's x / z with them, since the cage hangs straight under the groove), scored on the
#      box round the cage; then the pulley's own size once more
# The drawing is not a strict projection: the footing is drawn turned less than the post (so it is turned bt about the post's axis,
# like the conch post's base), and the beam is drawn nearly level although it reaches toward the viewer (so its tip may sit a little
# higher than its root). The fitted camera is a compromise; the overlap left over is reported.
# Output: out/fit.json (camera + params + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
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
def overlay(parts, proj, ref, rgb):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); m = raster(parts, proj)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
FRAME = ['stones', 'grass', 'post', 'beam', 'brace', 'cap']
PUL = FRAME + ['plate', 'pbolts', 'flanges', 'core', 'rope']
BOUNDS = dict(th=(-1.1, -.45), ph=(.04, .4), bt=(-.1, .7), pw=(.2, .45), lbh=(.6, 1.3), ubh=(.35, .8), lbx=(.6, 1.3), lbz=(.6, 1.3),
              ubx=(.4, .9), ubz=(.4, .9), bz=(.18, .45), brw=(.25, .6), pr=(.55, .68), pft=(.07, .2), pg=(.1, .3), plw=(.15, .35),
              ca=(.75, 1.25), cH=(1.5, 2.4), cp=(.1, .22), crh=(.18, .4), rR=(.18, .4), kd=(.2, .6), cy0=(-.2, .8), prg=(.45, .8))
def ok(q):
    if not all(lo <= q[k] <= hi for k, (lo, hi) in BOUNDS.items() if k in q): return False
    return q['bt0'] > q['bb0'] + .3 and q['bt1'] > q['bb1'] + .15 and q['ptop'] > q['bt0'] and q['bry'] < q['bb0'] - .5 and q['bx1'] < q['brx'] < -.6
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    reg1 = (xx >= 1322) | (yy <= 375)                       # frame: everything right of the cage / rope, and the beam's top above the pulley
    reg2 = (xx >= 1205) & (xx <= 1322) & (yy >= 345) & (yy <= 452)
    reg3 = (xx <= 1330) & (yy >= 425)
    P = dict(S.P0, rt=.07); c0 = [np.radians(-45), np.radians(12), 51., 1388., 648.]
    # ---- stage 1
    k1 = ['lbx', 'lbz', 'lbh', 'ubx', 'ubz', 'ubh', 'bt', 'pw', 'ptop', 'bz', 'bt0', 'bb0', 'bt1', 'bb1', 'bx1', 'brx', 'bry', 'brw']
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(k1, x[5:])); q['th'], q['ph'] = c[0], c[1]
        if not ok(q): return 2
        p = S.frame_parts(q); m = raster([p[k] for k in FRAME], cam(c))
        return 1 - iou(m & reg1, ref & reg1)
    sc1 = np.r_[[.06, .04, 3, 4, 4], [.08] * len(k1)]
    best = None
    for th0 in (-50, -40):
        c0[0] = np.radians(th0)
        x, r = nm(L1, np.r_[c0, [P[k] for k in k1]], sc1, rounds=2, fev=1500, name='frame start yaw %d' % th0)
        if best is None or r > best[1]: best = (x, r)
    x, r1 = nm(L1, best[0], sc1 * .3, rounds=2, fev=1500, name='frame refine')
    c = x[:5]; P.update(zip(k1, x[5:])); pr = cam(c)
    # ---- stage 2: pulley + plate
    k2 = ['pcx', 'pcy', 'pz', 'pr', 'pft', 'pg', 'prg']
    def L2(y):
        q = dict(P); q.update(zip(k2, y))
        if not ok(q) or q['pz'] > q['bz'] + .15 or q['pz'] - 2 * q['pft'] - q['pg'] < -q['bz'] - .1 or q['pcy'] + q['pr'] > S.beam_bottom(q, q['pcx']) + .05: return 2
        p = S.frame_parts(q); p.update(S.rope_part(q)); m = raster([p[k] for k in PUL], pr)
        return 1 - iou(m & reg2, ref & reg2)
    y, r2 = nm(L2, [P[k] for k in k2], [.1, .1, .08, .05, .02, .03, .04], rounds=2, fev=900, name='pulley')
    P.update(zip(k2, y))
    # ---- stage 3: cage, ring, sling (+ the rope line: pulley x / z)
    k3 = ['pcx', 'pz', 'ca', 'cH', 'cp', 'crh', 'crd', 'csw', 'rt', 'rr', 'cy0', 'cil']
    Uv = V.cam_vectors(c[0], c[1])[1]
    def ring_from_picture(q):
        # the ring and the knot are placed where drawn (sheet px), on the rope's line: ring centre (1238.5, 458.5), outer radius 16.5 px,
        # knot (where the four sling ropes fan out) at v = 480; the ring faces the camera (hanging straight)
        x, z = S.rope_x(q), S.rope_z(q); yv = lambda v: ((c[4] - v) / c[2] - x * Uv[0] - z * Uv[2]) / Uv[1]
        q['ry'] = yv(458.5); q['rR'] = 16.5 / c[2] - q['rt']; q['kd'] = 2 * max(.12, q['ry'] - q['rR'] - yv(480.)); q['rturn'] = float(c[0])
    def L3(y):
        q = dict(P); q.update(zip(k3, y)); ring_from_picture(q)
        if not ok(q) or q['pz'] > q['bz'] + .15 or q['pz'] - 2 * q['pft'] - q['pg'] < -q['bz'] - .1 or not (.05 < q['rr'] < .13) or not (.06 < q['crd'] < .25) or not (.06 < q['csw'] < .2): return 2
        if q['ry'] - q['rR'] - q['kd'] < q['cy0'] + q['cH'] + .2 or not (.06 < q['rt'] < .09) or not (.2 < q['cil'] < .6): return 2
        p = S.parts(q); m = raster(list(p.values()), pr)
        return 1 - iou(m & reg3, ref & reg3)
    y, r3 = nm(L3, [P[k] for k in k3], [.1, .08, .05, .08, .02, .03, .02, .02, .005, .01, .08, .05], rounds=3, fev=1500, name='cage')
    P.update(zip(k3, y)); ring_from_picture(P)
    k4 = ['pcy', 'pr', 'pft', 'pg', 'prg']
    y, r2 = nm(lambda z: L2([P['pcx'], z[0], P['pz']] + list(z[1:])), [P[k] for k in k4], [.05, .03, .01, .02, .03], rounds=1, fev=600, name='pulley again')
    P.update(zip(k4, y))
    # the iron strap: inside the beam's outline, so the outline cannot place it; measured instead: drawn 22 px wide, its centre 7 px
    # right of the axle nut (on the strap's plane)
    P['plw'] = 11 / (c[2] * np.cos(c[0])); P['plx'] = P['pcx'] + 7 / (c[2] * np.cos(c[0]))
    p = S.parts(P); m = raster(list(p.values()), pr); tot = iou(m, ref)
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: float(v) for k, v in P.items()},
               iou=dict(frame=r1, pulley=r2, cage=r3, all=tot))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU all %.3f' % tot, {k: round(v, 3) for k, v in P.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(list(p.values()), pr, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; c = [np.radians(-45), np.radians(12), 51., 1388., 648.]
        p = S.parts(S.P0); m = raster(list(p.values()), cam(c)); print('init IoU %.3f' % iou(m, ref))
        cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(list(p.values()), cam(c), ref, rgb), cv2.COLOR_RGB2BGR))
    else: main()
