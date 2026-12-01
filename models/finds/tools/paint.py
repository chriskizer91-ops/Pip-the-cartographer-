# Paint the dense finds from the reference art (findables_a.png). Each drawing is projected onto the dense vertices it can see
# (depth-tested against the game shapes posed as in that drawing), blended by |n.d|^4 and guarded by colour per part; each part reads its
# own cleaned copy of the sheet (other parts' colours bled over from its own pixels), so the gold caps and plate are not painted onto
# the wood behind them, and the boulder's glowing window is not painted onto its back.
# What no drawing shows is filled in stages, each only where the earlier stages saw nothing:
#   chest: 1 closed drawing -> 2 half-open drawing (the inside of the box) -> 3 open drawing (the underside of the lid, without the
#          light rays: the rays are their own additive mesh) -> 4 the same drawings mirrored (left side from the right side, back from front)
#   pedestal: 1 its drawing -> 2 mirrored (left from right, back from front: the clover panel is carved on the back too)
#   boulder: 1 its drawing -> 2 the drawing seen through the stone (the back takes the front's stone and moss, never the crack's light)
# Glow (atlas alpha): the pedestal's disc by brightness, the boulder's crack window by its orange-gold light.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G, shapes as S
ME = V.ME; F32 = np.float32; WEXP = 4
def zbuf_tris(v, f, proj, shape):
    H, Wd = shape; zb = np.full((H, Wd), -1e9, F32); u, vv, d = proj(np.asarray(v, F32))
    for a, b, c in f:
        A, B, Cc = (u[a], vv[a]), (u[b], vv[b]), (u[c], vv[c])
        x0 = max(int(np.floor(min(A[0], B[0], Cc[0]))) - 1, 0); x1 = min(int(np.ceil(max(A[0], B[0], Cc[0]))) + 1, Wd - 1)
        y0 = max(int(np.floor(min(A[1], B[1], Cc[1]))) - 1, 0); y1 = min(int(np.ceil(max(A[1], B[1], Cc[1]))) + 1, H - 1)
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
def load():
    d = np.load(ME + 'out/dense.npz'); Gd = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; Gd[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
    L = np.load(ME + 'out/low_exact.npz'); low = {k[:-2]: (L[k], L[k[:-2] + '_f']) for k in L.files if k.endswith('_v')}
    return Gd, low
def flip(proj):
    def f(p): u, v, d = proj(p); return u, v, -d
    f.D = -proj.D; return f
def mirror(ax):
    def m(p, n): p = p.copy(); n = n.copy(); p[:, ax] *= -1; n[:, ax] *= -1; return p, n
    return m
def mirror2(p, n): p = p.copy(); n = n.copy(); p[:, [0, 2]] *= -1; n[:, [0, 2]] *= -1; return p, n
def paint(Gd, low, names, views, src, guard, glowfn, occl):
    """views: dicts(name, proj, stage, prio, pose(name, p, n) -> (p, n) [where the drawing shows that point], back=False, mir=None).
    The depth buffer of a view is built from the game shapes in the view's pose (occl parts). mir: mirror applied before the pose."""
    t = time.time(); shape = V.masks()[0].shape[:2]; zbs = {}
    for vw in views:
        key = vw['name'].split(':')[0]
        if key in zbs: continue
        parts = []
        for n in occl:
            v, f = low[n]; v2, _ = vw['pose'](n, np.asarray(v, F32), np.zeros_like(v)); parts.append((v2, f))
        lv, lf = G.merge(parts); zbs[key] = zbuf_tris(lv, lf, vw['proj'], shape)
    stages = sorted(set(vw['stage'] for vw in views))
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); gl = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy(); gl2 = gl.copy()
        for st in stages:
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st]:
                gm = guard[n].get(vw['name']) if isinstance(guard[n], dict) else guard[n]
                if gm is None: continue
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                p, nn = vw['pose'](n, p, nn); u, vv, dep = vw['proj'](p)
                vis = dep >= sample(zbs[vw['name'].split(':')[0]], u, vv) - .006
                nd = np.clip(nn @ vw['proj'].D, 0, 1); gd = sample(gm, u, vv).astype(F32)
                img = src[n][vw['name']] if isinstance(src[n], dict) else src[n]
                w = nd ** WEXP * vw['prio'] * vis * gd * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * gd * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); gv = glowfn(n, c, u, vv)
                acc += c * w[:, None]; ws += w; gl += gv * w
                w2 = nd * vw['prio'] * vis * gd * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2; gl2 += gv * w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; glow = np.zeros(nv, F32); glow[good] = gl[good] / ws[good]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; glow[fb] = gl2[fb] / ws2[fb]; good = good | fb
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .03]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]; glow[dst] = glow[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = glow.astype(F32); g['seen'] = good
        print('%-10s painted from art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
ident = lambda n, p, nn: (p, nn)
# ---------------------------------------------------------------- chest
def paint_chest(Gd, low, cams, rig):
    rgb, M, C, bg = V.masks(); H, S_, Vv = V.hsv(rgb); P = rig['chest']['P']
    allc = M['chest'] | M['chestMid'] | M['chestOpen']
    gold = allc & (H > 30) & (H < 60) & (S_ > .5) & (Vv > .6)
    light = allc & (Vv > .84) & (S_ < .8) & (H > 28) & (H < 62)             # the open drawing's light burst (and gold highlights)
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    burst = light & (xx > 1040) & ~ndi.binary_dilation(gold & ~light, iterations=1)
    burstzone = ndi.binary_dilation(burst, iterations=4) | ((xx > 1150) & (xx < 1420) & (yy > 100) & (yy < 330) & (Vv > .7) & (H > 26))
    wood = allc & ~ndi.binary_dilation(gold, iterations=2) & ~burstzone
    img_wood = V.bleed(rgb, wood, 1); img_gold = V.bleed(rgb, gold & ~burstzone, 1); img_all = V.bleed(rgb, allc & ~burstzone, 1)
    ones = np.ones(rgb.shape[:2], bool)
    proj = {k: V.make_proj(cams[k]) for k in ('chest', 'chestMid', 'chestOpen')}
    D2, Hb = P['D'] / 2, P['Hb']; lidparts = ('c_lid', 'c_straps', 'c_lidcaps')
    def pose(ang):
        def f(n, p, nn):
            if n not in lidparts or ang == 0: return p, nn
            q = p.astype(np.float64).copy(); q[:, 1] -= Hb; q[:, 2] += D2           # closed chest frame -> lid frame
            return S.lid_xform(q, P, ang), S.lid_nxform(nn, ang)
        return f
    views = []
    for st, k, ang in ((1, 'chest', 0.), (2, 'chestMid', cams['chestMid']['ang']), (3, 'chestOpen', cams['chestOpen']['ang'])):
        views.append(dict(name=k, proj=proj[k], stage=st, prio=1., pose=pose(ang)))
    for k, ang in (('chest', 0.), ('chestMid', cams['chestMid']['ang']), ('chestOpen', cams['chestOpen']['ang'])):
        for mn, mf in (('mx', mirror(0)), ('mz', mirror(2)), ('mxz', mirror2)):
            views.append(dict(name=k + ':' + mn, proj=proj[k], stage=4, prio=.8 if k == 'chest' else .5, pose=pose(ang), mir=mf))
    names = ['c_body', 'c_plate', 'c_caps', 'c_lid', 'c_straps', 'c_lidcaps']
    src = {'c_body': img_wood, 'c_lid': img_wood, 'c_straps': img_wood, 'c_plate': img_all, 'c_caps': img_gold, 'c_lidcaps': img_gold}
    nob = ~burstzone
    guard = {n: ones for n in names}
    guard['c_lid'] = guard['c_straps'] = nob; guard['c_body'] = nob
    guard['c_caps'] = guard['c_lidcaps'] = ndi.binary_dilation(gold, iterations=3) & nob
    occl = names
    paint(Gd, low, names, views, src, guard, lambda n, c, u, v: np.zeros(len(c), F32), occl)
    # the light burst's colours (rays: source -> tip; sparkle squares), read from the open drawing
    pal = {}
    src_pt = np.array([1250., 300.]); bm = burst & (yy < 320) & (yy > 60)
    ys, xs = np.nonzero(bm); r = np.hypot(xs - src_pt[0], ys - src_pt[1]); out = []
    for a, b in ((0, 40), (40, 90), (90, 150), (150, 210), (210, 300)):
        sel = (r >= a) & (r < b); out.append(np.median(rgb[ys[sel], xs[sel]].astype(F32), 0) if sel.sum() > 30 else out[-1])
    pal['burst'] = np.array(out); pal['bg'] = bg[30, 1500].tolist()
    sq = light & (xx > 1040) & ~allc | (light & ((xx < 1100) | (xx > 1420)))
    pal['spark'] = np.median(rgb[sq].astype(F32), 0) if sq.sum() > 20 else np.array([255, 240, 180.])
    print('burst colours (source -> tip)', pal['burst'].round().astype(int).tolist(), 'sparkle squares', np.round(pal['spark']).astype(int).tolist())
    return pal
# ---------------------------------------------------------------- pedestal
def paint_ped(Gd, low, cams, rig):
    rgb, M, C, bg = V.masks(); H, S_, Vv = V.hsv(rgb); m = M['ped']; f = rgb.astype(np.int32)
    excl = np.zeros(m.shape, bool)
    for p in V.EXCL['ped'][1:]: excl |= V.poly_mask(m.shape, p)
    moss = m & (H > 45) & (H < 110) & (S_ > .45) & (f[..., 1] > f[..., 2] + 25)
    clean = m & ~excl
    img_stone = V.bleed(rgb, clean, 1); img_moss = V.bleed(rgb, moss & ~excl, 1)
    proj = V.make_proj(cams['ped']); ones = np.ones(m.shape, bool)
    views = [dict(name='ped', proj=proj, stage=1, prio=1., pose=ident)]
    for mn, mf in (('mx', mirror(0)), ('mz', mirror(2)), ('mxz', mirror2)): views.append(dict(name='ped:' + mn, proj=proj, stage=2, prio=.8, pose=ident, mir=mf))
    names = ['p_stone', 'p_cap', 'p_disc', 'p_frames', 'p_drips', 'p_moss']
    src = {n: img_stone for n in names}; src['p_drips'] = img_moss; src['p_moss'] = img_moss
    guard = {n: ones for n in names}
    def glowfn(n, c, u, v):
        if n == 'p_disc': return np.clip((c.mean(1) - 175) / 55, 0, 1).astype(F32)
        if n == 'p_cap': return (np.clip((c.mean(1) - 205) / 40, 0, 1) * (c[:, 2] < c[:, 0] - 40)).astype(F32) * .6
        return np.zeros(len(c), F32)
    paint(Gd, low, names, views, src, guard, glowfn, names)
    # glow-disc colours (centre -> rim) for the light above it
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]; dz = m & (Vv > .85) & (yy < 730) & (S_ < .7)
    return {'discGlow': np.median(rgb[dz].astype(F32), 0) if dz.sum() > 20 else np.array([255, 240, 190.])}
# ---------------------------------------------------------------- boulder
def paint_boulder(Gd, low, cams, rig):
    rgb, M, C, bg = V.masks(); H, S_, Vv = V.hsv(rgb); m = M['boulder']
    excl = np.zeros(m.shape, bool)
    for p in V.EXCL['boulder']: excl |= V.poly_mask(m.shape, p)
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    win = V.poly_mask(m.shape, [(1279, 740), (1203, 776), (1210, 830), (1250, 832), (1292, 792)])
    glowc = m & win & (S_ > .45) & (Vv > .45) & (H > 18) & (H < 60)
    star = m & win & (Vv > .9) & (S_ < .55)
    crack = m & (Vv < .42) & (S_ > .25) & ~win
    clean = m & ~excl & ~ndi.binary_dilation(star, iterations=3)
    img_front = V.bleed(rgb, clean, 1)
    img_back = V.bleed(rgb, m & ~excl & ~ndi.binary_dilation(win | crack, iterations=3), 1)
    proj = V.make_proj(cams['boulder']); ones = np.ones(m.shape, bool)
    views = [dict(name='boulder', proj=proj, stage=1, prio=1., pose=ident), dict(name='back', proj=flip(proj), stage=2, prio=.8, pose=ident)]
    names = [n for n in Gd if n.startswith('b_')]
    src = {n: {'boulder': img_front, 'back': img_back} for n in names}; guard = {n: ones for n in names}
    def glowfn(n, c, u, v):
        h = sample(win.astype(F32), u, v); cc = c.astype(F32); lum = cc @ np.array([.3, .59, .11], F32)
        hot = np.clip((lum - 90) / 110, 0, 1) * (cc[:, 0] > cc[:, 2] + 60)
        return (h * hot).astype(F32)
    paint(Gd, low, names, views, src, guard, glowfn, names)
    # faces no drawing shows (the cut faces inside the boulder, seen only once it breaks): the drawing's shadowed stone, no glow
    stone = m & ~excl & ~win & ~crack & (S_ < .42) & (H < 40); L_ = rgb[stone].astype(F32) @ np.array([.3, .59, .11], F32)
    dark = np.median(rgb[stone][(L_ > np.percentile(L_, 8)) & (L_ < np.percentile(L_, 30))].astype(F32), 0)
    import shapes as SH
    hv, hf = SH.hull_tris(np.load(ME + 'out/boulder_pts.npy')); hn = np.cross(hv[hf[:, 1]] - hv[hf[:, 0]], hv[hf[:, 2]] - hv[hf[:, 0]])
    hn /= np.linalg.norm(hn, axis=1, keepdims=True); hb = -(hn * hv[hf[:, 0]]).sum(1)
    for n in names:
        g = Gd[n]; onhull = np.zeros(len(g['v']), bool)
        for i0 in range(0, len(g['v']), 200000):
            q = g['v'][i0:i0 + 200000]; onhull[i0:i0 + 200000] = ((q @ hn.T + hb).max(1) > -1.5e-3) | (q[:, 1] < 1.5e-3)
        hid = ~g['seen'] & ~onhull
        if hid.any():
            k = .9 + .1 * np.sin(g['n'][hid] @ np.array([5.1, 3.7, 4.3], F32))
            g['col'][hid] = np.clip(dark[None] * k[:, None], 0, 255).astype(np.uint8); g['glow'][hid] = 0
    print('boulder inner stone colour', dark.round().astype(int).tolist())
    # window light and star colours (for the hidden light and the star sprite)
    return {'winGlow': np.median(rgb[glowc].astype(F32), 0), 'star': np.median(rgb[star].astype(F32), 0) if star.sum() > 10 else np.array([255, 245, 200.])}
# ---------------------------------------------------------------- sparkle ring (no mesh to paint: read its colours)
# the sparkle ring drawing, measured on the 1.8x zoom: the ring's centre line is an ellipse centred (743, 877), radii 128 x 41 px
# (outer edge 137 px = 0.5 units: the ring is 1.0 across); the big star's tips at (751, 709) (751, 859) (693, 785) (809, 785);
# small stars (centre, size px) and sparkle squares
RING = dict(cx=743., cy=877., rx=128., ry=41., outer=137.)
RING_STARS = [((751, 785), 150, 116), ((659, 754), 44, 44), ((846, 754), 28, 28), ((801, 676), 30, 30)]
RING_SQUARES = [(701, 715), (673, 807), (830, 802)]
def ring_colours(cams):
    rgb, M, C, bg = V.masks(); H, S_, Vv = V.hsv(rgb); f = rgb.astype(F32)
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]; R = RING
    rr = np.hypot((xx - R['cx']) / R['rx'], (yy - R['cy']) / R['ry'])
    x0, y0, x1, y1 = V.REG['ring']; inreg = (xx > x0) & (xx < x1) & (yy > y0) & (yy < y1)
    grass = (f[..., 1] > f[..., 2] + 40) & (S_ > .5) & (f[..., 1] > f[..., 0] - 40); stone = (S_ < .3) & (Vv < .75)
    starz = np.zeros(rgb.shape[:2], bool)
    for (u, v), h, w in RING_STARS: starz |= (np.abs(xx - u) < w / 2 + 4) & (np.abs(yy - v) < h / 2 + 4) & (np.abs(xx - u) / (w / 2 + 4) + np.abs(yy - v) / (h / 2 + 4) < 1.15)
    prof = []
    for a, b in ((0, .55), (.55, .8), (.8, .9), (.9, .96), (.96, 1.04), (1.04, 1.1), (1.1, 1.2), (1.2, 1.35)):
        sel = inreg & (rr >= a) & (rr < b) & ~grass & ~stone & ~starz; prof.append(np.median(f[sel], 0))
    dbg = np.abs(f - bg).max(2) > 30
    core = starz & (Vv > .95) & (S_ < .32); tips = starz & dbg & (S_ >= .32) & (Vv > .8) & (H > 30) & (H < 62)
    out = dict(ringProfile=np.array(prof), ground=bg[int(R['cy']), int(R['cx'])], starCore=np.median(f[core], 0), starTip=np.median(f[tips], 0),
               ring=R, stars=RING_STARS, squares=RING_SQUARES, ringPitch=float(np.degrees(np.arcsin(R['ry'] / R['rx']))))
    print('ring: pitch %.1f deg (from the ellipse)' % out['ringPitch'], 'profile (centre -> outside)', out['ringProfile'].round().astype(int).tolist())
    print('star core', out['starCore'].round().astype(int).tolist(), 'tips', out['starTip'].round().astype(int).tolist(), 'ground', np.round(out['ground']).astype(int).tolist())
    return out
def views_img(Gd, cams, path, rig):
    rgb = V.masks()[0]; rows = []
    P = rig['chest']['P']
    for obj, pre, cam in (('chest', 'c_', 'chest'), ('ped', 'p_', 'ped'), ('boulder', 'b_', 'boulder')):
        x0, y0, x1, y1 = V.REG[cam]; can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140); proj = V.make_proj(cams[cam])
        allv = np.concatenate([g['v'] for n, g in Gd.items() if n.startswith(pre)]); allc = np.concatenate([g['col'] for n, g in Gd.items() if n.startswith(pre)])
        u, v, dep = proj(allv); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = allc[o][ok]
        rows.append(np.vstack([can, rgb[y0:y1, x0:x1]]))
    Hh = max(r.shape[0] for r in rows); rows = [np.pad(r, ((0, Hh - r.shape[0]), (0, 0), (0, 0))) for r in rows]
    cv2.imwrite(path, cv2.cvtColor(np.hstack(rows), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    Gd, low = load(); cams = json.load(open(ME + 'out/cams_game.json')); rig = json.load(open(ME + 'out/rig.json'))
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    pal = {}; pal.update(paint_chest(Gd, low, cams, rig)); pal.update(paint_ped(Gd, low, cams, rig)); pal.update(paint_boulder(Gd, low, cams, rig)); pal.update(ring_colours(cams))
    views_img(Gd, cams, ME + 'out/dense_views.png', rig)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'n', 'col', 'glow')})
    json.dump({k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in pal.items()}, open(ME + 'out/palettes.json', 'w'), indent=1, default=float)
