# Paint the dense bucket lift from the drawing (K2 sheet, middle row right). The drawing is projected onto the dense vertices it can
# see (depth-tested against the game shapes), blended by |n.d|^4. Every part reads its own cleaned copy of the sheet: only the pixels
# where that part is the front-most game shape in the drawing (a depth-tested id buffer of the fitted shapes, eroded) AND that have the
# part's kind of colour (timber for the post, beam, brace, pulley and cage timbers; grey iron for the cap, plate, corner plates and ring;
# teal rope for the ropes; no timber for the stones...), with those colours bled outward over everything else - so the green screen or
# a neighbouring part never paints a part, and side-on faces near an outline get the part's own colours.
# The drawing shows the cage hanging rig.drawnLift up: for painting, the cage piece (and the rope's lower end) is raised to the drawn
# pose; the colours stay on the resting copy.
# What the drawing does not show is filled in a second stage, only where the drawing saw nothing:
#   frame: backs from fronts (mirrored through the beam's middle plane z), the post's and cap's hidden +x faces from the drawn -x ones,
#     the footing's hidden sides mirrored through its own (turned) middle planes
#   pulley: the back flange's back from the front flange's front (mirrored through the groove's middle plane), and turned round the axle
#   cage: turned round its vertical axis in quarter turns (the four sides repeat) and mirrored across its middle planes; the sling
#     ropes turned round the rope line; the ring mirrored through its own plane and turned round its axis
# The rest takes the nearest painted surface of the same part facing the same way.
# Output: out/dense_painted.npz (v, n, col per part, resting pose), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4
def zbuf_tris(v, f, proj, shape, reg):
    H, Wd = shape; zb = np.full((H, Wd), -1e9, F32); u, vv, d = proj(np.asarray(v, F32))
    for a, b, c in f:
        A, B, Cc = (u[a], vv[a]), (u[b], vv[b]), (u[c], vv[c])
        x0 = max(int(np.floor(min(A[0], B[0], Cc[0]))) - 1, reg[0]); x1 = min(int(np.ceil(max(A[0], B[0], Cc[0]))) + 1, reg[2] - 1)
        y0 = max(int(np.floor(min(A[1], B[1], Cc[1]))) - 1, reg[1]); y1 = min(int(np.ceil(max(A[1], B[1], Cc[1]))) + 1, reg[3] - 1)
        if x1 < x0 or y1 < y0: continue
        den = (B[1] - Cc[1]) * (A[0] - Cc[0]) + (Cc[0] - B[0]) * (A[1] - Cc[1])
        if abs(den) < 1e-9: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        l0 = ((B[1] - Cc[1]) * (xs - Cc[0]) + (Cc[0] - B[0]) * (ys - Cc[1])) / den; l1 = ((Cc[1] - A[1]) * (xs - Cc[0]) + (A[0] - Cc[0]) * (ys - Cc[1])) / den; l2 = 1 - l0 - l1
        e = -1.0 / max(1., np.sqrt(abs(den))); m = (l0 >= e) & (l1 >= e) & (l2 >= e)
        if not m.any(): continue
        z = l0 * d[a] + l1 * d[b] + l2 * d[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], z[m])
    return zb
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def bleed_reg(rgb, m, reg, pad=400, erode=1):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
# ---- symmetric copies: functions (p, n) -> (p, n)
def mirror_ax(ax, c=0.0):
    def m(p, n): p = p.copy(); n = n.copy(); p[:, ax] = 2 * c - p[:, ax]; n[:, ax] *= -1; return p, n
    return m
def mirror_plane(c, a):
    """reflect through the plane through c with normal a"""
    c = np.asarray(c, F32); a = np.asarray(a, F32) / np.linalg.norm(a)
    def m(p, n): k = (p - c) @ a; kn = n @ a; return p - 2 * k[:, None] * a, n - 2 * kn[:, None] * a
    return m
def turn_axis(c, a, ang):
    """turn about the line through c along a by ang (Rodrigues)"""
    a = np.asarray(a, np.float64) / np.linalg.norm(a); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = (np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K).astype(F32); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def compose(*fs):
    def m(p, n):
        for f in fs: p, n = f(p, n)
        return p, n
    return m
def paint(Gd, names, views, src, zb, reg):
    t = time.time()
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy()
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zb, u, vv) - .01).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][st] if st in src[n] else src[n][1]
                w = nd ** WEXP * vw['prio'] * vis * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
                w2 = nd * vw['prio'] * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; good = good | fb
        dst = ~good
        if dst.any() and good.any():      # nothing saw these: the nearest painted surface of the same part facing the same way
            key = np.hstack([g['v'], g['n'] * .08]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['seen'] = good
        print('%-7s painted from the art %.1f%% (the rest from the nearest painted surface)' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
TIMBER = {'post', 'beam', 'brace', 'flanges', 'core', 'cposts', 'floor', 'rails', 'slats'}
IRON = {'cap', 'plate', 'irons', 'ring'}
ROPES = {'rope', 'sling', 'knot'}
CAGE = {'cposts', 'floor', 'rails', 'slats', 'irons', 'cbolts', 'ring', 'knot', 'sling'}
def posed(n, p, rig):
    """the drawn pose: the cage piece raised drawnLift; the rope's straight part stretched to meet it"""
    L = rig['drawnLift']; p = p.copy()
    if n in CAGE: p[:, 1] += L
    elif n == 'rope':
        y = p[:, 1]; t = np.clip((rig['ropeTop'] - y) / (rig['ropeTop'] - rig['ropeBot']), 0, 1); p[:, 1] = y + L * t
    return p
def main():
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam)
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    rest = {n: d[n + '_v'] for n in names}
    Gd = {n: dict(v=posed(n, d[n + '_v'], rig), f=d[n + '_f'], n=d[n + '_n']) for n in names}; low = {n: (posed(n, L[n + '_v'], rig), L[n + '_f']) for n in names}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    rgb, fg, bgm = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    allv, allf = G.merge([low[n] for n in names]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best + 1e-4; best[b] = z[b]; ids[b] = i
    timber = (H < 50) & (Sa > .42) & ~C['grass'] & ~C['rope']; grey = ((Sa < .4) | (Vv < .36)) & ~C['rope'] & ~C['grass']
    rope = C['rope']                                     # teal only (the near-white glints bled the ropes pale)
    rule = {n: timber for n in TIMBER}; rule.update({n: grey for n in IRON}); rule.update({n: rope for n in ROPES})
    rule['stones'] = ~(C['wood'] & (Sa > .62)) & ~C['rope']; rule['grass'] = C['grass'] & (H > 64)                 # the green of the tufts (the yellow moss on the stones kept out)
    rule['ring'] = grey & (Vv < .8)                      # the ring's dark iron (its white glints left out: they bled it pale)
    rule['beam'] = timber & (Vv > .3)                    # (the pulley's shadow on the beam left out)
    ERODE = {'capbolt': 0, 'pbolts': 0, 'cbolts': 0, 'knot': 0, 'ring': 1, 'sling': 1, 'rope': 1, 'grass': 1, 'irons': 1, 'plate': 1, 'cap': 1,
             'slats': 1, 'cposts': 1, 'rails': 1, 'core': 1}
    src = {}
    for i, n in enumerate(names):
        er = ERODE.get(n, 2); sel = (ndi.binary_erosion(ids == i, iterations=er) if er else ids == i) & fg & rule.get(n, True)
        if sel.sum() < 30: sel = (ids == i) & fg & rule.get(n, True)
        if sel.sum() < 30: sel = (ids == i) & fg          # tiny parts: take what is there
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        print('  source %-9s %6d px' % (n, int(sel.sum())))
    D = lambda st, prio, mir=None, parts=None: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts)
    pc = np.array(rig['postC'], F32); zc = pc[2]; ax = np.array(rig['axle'], F32); zp = rig['pulleyMidZ']
    ft = rig['footTurn']; nx = np.array([np.cos(ft), 0, -np.sin(ft)], F32); nz = np.array([np.sin(ft), 0, np.cos(ft)], F32)
    rc = np.array(rig['ringC'], F32); rn = np.array(rig['ringN'], F32)
    cc = np.array([rig['floor']['x'], 0, rig['floor']['z']], F32); up = np.array([0, 1, 0], F32)
    FRAME = {'post', 'beam', 'brace', 'cap', 'capbolt', 'plate', 'pbolts'}
    views = [D(1, 1.)]
    views += [D(2, .9, mirror_ax(2, zc), FRAME), D(2, .8, mirror_ax(0, pc[0]), {'post', 'cap'}), D(2, .7, compose(mirror_ax(0, pc[0]), mirror_ax(2, zc)), {'post', 'cap'})]
    views += [D(2, .9, mirror_plane(pc, nx), {'stones'}), D(2, .85, mirror_plane(pc, nz), {'stones'}), D(2, .7, compose(mirror_plane(pc, nx), mirror_plane(pc, nz)), {'stones'})]
    views += [D(2, .9, mirror_ax(2, zp), {'flanges', 'core'})]
    views += [D(3, .85 - .05 * abs(k), turn_axis(ax, (0, 0, 1), k * np.pi / 4), {'flanges', 'core'}) for k in (1, -1, 2, -2, 3, -3, 4)]
    views += [D(3, .6, compose(turn_axis(ax, (0, 0, 1), k * np.pi / 2), mirror_ax(2, zp)), {'flanges', 'core'}) for k in (1, -1, 2)]
    CG = {'cposts', 'floor', 'rails', 'slats', 'irons', 'cbolts', 'sling', 'knot'}
    views += [D(2, .9 - .05 * j, turn_axis(cc, up, k * np.pi / 2), CG) for j, k in enumerate((1, -1, 2))]
    views += [D(3, .6, mirror_ax(0, cc[0]), CG), D(3, .55, mirror_ax(2, cc[2]), CG)]
    views += [D(2, .9, mirror_plane(rc, rn), {'ring', 'rope'})]
    views += [D(3, .8, turn_axis(rc, rn, k * np.pi / 3), {'ring'}) for k in (1, -1, 2, -2, 3)]
    views += [D(3, .7, turn_axis(rc, up, k * np.pi / 2), {'rope'}) for k in (1, -1)]
    paint(Gd, names, views, src, zb, reg)
    views_img(Gd, proj, rgb)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: (rest[n] if kk == 'v' else g[kk]) for n, g in Gd.items() for kk in ('v', 'n', 'col')})
def views_img(Gd, proj, rgb):
    """the painted dense model splatted at the drawing's camera, beside the drawing, and from the back"""
    x0, y0, x1, y1 = V.REG; out = []
    for mir in (None, S.rot_y(np.pi).astype(F32)):
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
        if mir is not None: P_ = P_ @ mir.T
        u, v, dep = proj(P_); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    im = np.hstack(out); cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
