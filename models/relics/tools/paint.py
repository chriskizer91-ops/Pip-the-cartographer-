# Paint the dense relics from the reference art. Each view is projected onto the vertices it can see (depth-tested), blended by |n.d|^4
# and guarded by colour per part; each part reads its own cleaned copy of the sheet (other parts' colours bled over from its own pixels),
# so leaves, vines and rivets drawn on top of the brass, wood or rim are not painted twice. What no drawing shows takes the drawing that
# faces the same way through the object (front art seen from behind, side art seen from the other side) at lower priority.
#  lantern: front + side drawings (+ see-through copies). Rivets and vines take their colours from the drawn rivets / vines (shaded by facet).
#    glow mask: mushroom cap and stem (by brightness), glass (soft), moss (faint).
#  shield: front + back + side drawings; the rim's outer band and the thorns' outer faces are round the shield, so each one also reads the
#    side drawing turned to the angle where the side view shows that part face-on. Strap rivets take the drawn rivets' colours.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
ME = V.ME; F32 = np.float32; WEXP = 4
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def zbuf_tris(v, f, proj, shape):
    """depth buffer from the game (low) triangles, depth interpolated per pixel (no gaps between the dense vertices)"""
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
LOW = {}
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); Gd = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; Gd[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
    return Gd
def flipz(proj):
    def f(p): u, v, d = proj(p); return u, v, -d
    return f
def paint(Gd, names, views, occl, src, guard, glowfn, double=()):
    """views: (name, dir, proj, prio, through, rot). rot: None or fn(p, n) -> (p', n') turning a part to where that view shows it face-on.
    occl: names of the parts that hide others (depth test). src[n] = image per part, guard[n][view] = bool mask (or one mask)."""
    t = time.time(); shape = next(iter(src.values())).shape[:2]
    if not LOW: L = np.load(ME + 'out/low_exact.npz'); LOW.update({k[:-2]: (L[k], L[k[:-2] + '_f']) for k in L.files if k.endswith('_v')})
    lv, lf = G.merge([LOW[n] for n in occl]); zbs = {}
    for vn, d, proj, prio, thr, rot in views:
        if rot is None: zbs[vn] = zbuf_tris(lv, lf, proj, shape)
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); gl = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy(); gl2 = gl.copy(); img = src[n]
        for vn, d, proj, prio, thr, rot in sorted(views, key=lambda x: x[4]):
            gm = guard[n].get(vn) if isinstance(guard[n], dict) else guard[n]
            if gm is None: continue
            p, nn = (g['v'], g['n']) if rot is None else rot(g['v'], g['n'])
            u, vv, dep = proj(p)
            vis = dep >= sample(zbs[vn], u, vv) - .006 if rot is None else np.ones(nv, bool)
            nd = np.abs(nn @ d) if n in double else np.clip(nn @ d, 0, 1)
            gd = sample(gm, u, vv)
            w = nd ** WEXP * prio * vis * gd
            if thr: w = w * (1 - seen)
            else: seen = np.maximum(seen, np.clip((vis * gd * nd) / .25, 0, 1))
            c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w; gl += glowfn(n, c) * w
            w2 = nd * prio * vis * gd * ((1 - seen) if thr else 1); acc2 += c * w2[:, None]; ws2 += w2; gl2 += glowfn(n, c) * w2
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; glow = np.zeros(nv, F32); glow[good] = gl[good] / ws[good]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; glow[fb] = gl2[fb] / ws2[fb]; good = good | fb
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .02]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]; glow[dst] = glow[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = glow.astype(F32)
        print('%-10s painted from art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
LIGHT = np.array([-.45, .75, .5], F32); LIGHT /= np.linalg.norm(LIGHT)
def palette_paint(g, cols, lo=.0, hi=1.):
    """colour each facet from an art palette (sorted dark -> light) by how much it faces the art's light (upper left, front)"""
    s = np.clip(.5 + .5 * (g['n'] @ LIGHT), 0, 1); s = lo + (hi - lo) * s
    i = np.clip((s * (len(cols) - 1)).round().astype(int), 0, len(cols) - 1); g['col'] = cols[i].astype(np.uint8); g['glow'] = np.zeros(len(s), F32)
def art_palette(rgb, m, k=7):
    f = rgb[m].astype(F32); L = f @ np.array([.299, .587, .114], F32); o = np.argsort(L)
    return np.array([np.median(f[o[int(len(o) * a / k):max(int(len(o) * (a + 1) / k), int(len(o) * a / k) + 1)]], 0) for a in range(k)])
# ---------------------------------------------------------------- lantern
def paint_lantern(Gd):
    rgb, fg, body, C, bg = V.lantern(); H, S, Vv = V.hsv(rgb); f = rgb.astype(np.int32); R, Gc, B = f[..., 0], f[..., 1], f[..., 2]
    allb = body['front'] | body['side']; L = np.load(ME + 'out/low_exact.npz')
    low = lambda n: (L['l_' + n + '_v'], L['l_' + n + '_f'])
    def proj_mask(names, dil):
        out = np.zeros(fg.shape, bool)
        for proj in (V.l_front, V.l_side):
            for n in names: out |= G.raster(*low(n), proj, fg.shape)
        return ndi.binary_dilation(out, iterations=dil) if dil else out
    # rivets drawn on the brim and base bands: bright gold blobs in those rows
    yy = np.mgrid[0:fg.shape[0], 0:fg.shape[1]][0]
    gold_hi = (H > 28) & (H < 56) & (S > .5) & (Vv > .72); band_rows = ((yy > 318) & (yy < 356)) | ((yy > 584) & (yy < 632))
    lab, n = ndi.label(gold_hi & band_rows & allb); rv = np.zeros_like(fg)
    for i, sl in enumerate(ndi.find_objects(lab)):
        m = lab[sl] == i + 1; a = m.sum(); h_, w_ = m.shape
        if 25 < a < 600 and h_ < 34 and w_ < 34: rv[sl] |= m
    rv = ndi.binary_dilation(rv, iterations=3)
    # vines drawn on the handle, roof and lower-left post: dark red-brown, inside boxes around where they are drawn
    vbox = np.zeros_like(fg)
    for x0, y0, x1, y1 in ((415, 120, 515, 300), (190, 500, 320, 615), (1000, 180, 1220, 300), (930, 480, 1060, 610)): vbox[y0:y1, x0:x1] = True
    vine = vbox & (H < 28) & (Vv < .52) & (S > .45) & allb
    green = C['green'] & allb
    glass = allb & (((S < .42) & (Vv > .55) & (H > 85) & (H < 200)) | ((S < .16) & (Vv > .84)))
    capc = allb & (((H > 150) & (H < 200) & (S > .35)) | ((S < .35) & (Vv > .75) & (H > 120) & (H < 200)))
    stemc = allb & (S < .5) & (Vv > .5) & (H > 90) & (H < 200)
    brassc = allb & ~green & ~vine & ~rv & ~((H > 85) & (H < 210)) & ~((S < .2) & (Vv > .8))
    src = {}; guard = {}; ones = np.ones(fg.shape, bool)
    img_brass = V.bleed(rgb, brassc, 2); img_glass = V.bleed(rgb, glass & ~green & ~capc | (glass & (S < .16)), 1)
    img_cap = V.bleed(rgb, capc & ~green, 1); img_stem = V.bleed(rgb, stemc & ~green, 1); img_green = V.bleed(rgb, green, 1)
    for n in ('finial', 'roof', 'posts', 'base', 'feet', 'handle'): src['l_' + n] = img_brass; guard['l_' + n] = ones
    # glass: what the drawing shows inside the glass panels' outline, away from the posts, the mushroom, the moss and the leaves
    gz = proj_mask(['glass'], 0) & ~proj_mask(['posts'], 2) & ~proj_mask(['cap', 'stem', 'moss'], 3) & ~ndi.binary_dilation(green, iterations=2)
    gz &= ~((H < 60) & (S > .5) & (Vv > .35)) & ~capc
    img_glass = V.bleed(rgb, gz | (glass & (S < .16) & ~proj_mask(['cap', 'stem', 'moss'], 3)), 1)
    src['l_glass'] = img_glass; guard['l_glass'] = ones
    capzone = proj_mask(['cap'], 2); stemzone = proj_mask(['stem'], 2) & ~capzone
    src['l_cap'] = img_cap; guard['l_cap'] = ~ndi.binary_dilation(brassc, iterations=2) | capc
    src['l_stem'] = img_stem; guard['l_stem'] = stemc & ~green
    src['l_moss'] = img_green; guard['l_moss'] = green
    src['l_leaves'] = img_green; guard['l_leaves'] = {'front': green}
    occl = ['l_' + n for n in ('finial', 'roof', 'posts', 'base', 'feet', 'handle', 'cap', 'stem', 'moss', 'vines', 'leaves', 'rivets')]
    views = [('front', np.array([0, 0, 1.], F32), V.l_front, 1., False, None), ('side', np.array([1., 0, 0], F32), V.l_side, 1., False, None),
             ('backF', np.array([0, 0, -1.], F32), flipz(V.l_front), .8, True, None), ('backS', np.array([-1., 0, 0], F32), flipz(V.l_side), .8, True, None)]
    def glowfn(n, c):
        if n == 'l_cap': return np.clip((c.mean(1) - 90) / 120, 0, 1) * .8 + .2
        if n == 'l_stem': return np.clip((c.mean(1) - 90) / 120, 0, 1) * .5 + .25
        if n == 'l_glass': return .3 + .4 * np.clip((c.min(1) - 170) / 60, 0, 1)
        if n == 'l_moss': return np.full(len(c), .18, F32)
        return np.zeros(len(c), F32)
    paint(Gd, ['l_finial', 'l_roof', 'l_posts', 'l_base', 'l_feet', 'l_handle', 'l_glass', 'l_cap', 'l_stem', 'l_moss', 'l_leaves'], views, occl, src, guard, glowfn, double=('l_leaves',))
    pal = {'rivet': art_palette(rgb, ndi.binary_erosion(rv, iterations=3) & gold_hi | (ndi.binary_erosion(rv, iterations=3) & (Vv > .45))),
           'vine': art_palette(rgb, ndi.binary_erosion(vine, iterations=1))}
    palette_paint(Gd['l_rivets'], pal['rivet']); palette_paint(Gd['l_vines'], pal['vine'], .1, .9)
    # glow-circle colours (the third drawing's teal ground glow): centre -> rim
    gm = (Gc > R + 8) & (yy > 600); gm[:, :1400] = False; gm &= ~body['glow']
    ys, xs = np.nonzero(gm); cx, cy = (xs.min() + xs.max()) / 2, 662.0; rx, ry = (xs.max() - xs.min()) / 2, 60.0
    rr = np.hypot((xs - cx) / rx, (ys - cy) / ry); ring = []
    for a, b in ((0, .35), (.35, .55), (.55, .72), (.72, .86), (.86, 1.0)):
        sel = (rr >= a) & (rr < b); ring.append(np.median(rgb[ys[sel], xs[sel]].astype(F32), 0) if sel.sum() > 20 else np.array(ring[-1]))
    pal['ring'] = np.array(ring); pal['ring_bg'] = bg[700, 1700]; pal['ring_size'] = [float(rx / V.LS), float(ry), float(cx), float(cy)]
    print('lantern rivet palette', pal['rivet'].round().astype(int).tolist()); print('vine palette', pal['vine'].round().astype(int).tolist())
    print('glow circle (centre -> rim)', pal['ring'].round().astype(int).tolist(), 'radius %.3f units' % (rx / V.LS))
    return pal
# ---------------------------------------------------------------- shield
def paint_shield(Gd):
    rgb, fg, body, C, bg = V.shield(); H, S, Vv = V.hsv(rgb); allb = body['front'] | body['side'] | body['back']
    L = np.load(ME + 'out/low_exact.npz'); low = lambda n: (L['s_' + n + '_v'], L['s_' + n + '_f'])
    def pm(names, proj, dil):
        out = np.zeros(fg.shape, bool)
        for n in names: out |= G.raster(*low(n), proj, fg.shape)
        return ndi.binary_dilation(out, iterations=dil) if dil else out
    green = C['green'] & allb; purple = C['purple'] & allb
    strapz = pm(['loop', 'tabs', 'strap', 'rivets'], V.s_back, 0)
    # rivets drawn on the straps: bright gold blobs inside the strap zone
    gold_hi = (H > 28) & (H < 60) & (S > .45) & (Vv > .62)
    lab, n = ndi.label(gold_hi & ndi.binary_dilation(strapz, iterations=6)); rv = np.zeros_like(fg)
    for i, sl in enumerate(ndi.find_objects(lab)):
        m = lab[sl] == i + 1
        if 60 < m.sum() < 2500: rv[sl] |= m
    rv = ndi.binary_dilation(rv, iterations=2)
    rimc = allb & ~green & ~purple & (H > 24) & (H < 60) & (S > .45)          # gold rim
    woodc = allb & ~green & ~purple & ~rimc
    emb = ndi.binary_dilation(green | purple, iterations=3)
    img_rim = V.bleed(rgb, rimc & ~ndi.binary_dilation(green, iterations=2), 2)
    img_woodF = V.bleed(rgb, woodc & ~emb & ~ndi.binary_dilation(rimc, iterations=1), 1)
    sz = ndi.binary_dilation(strapz, iterations=5) | ndi.binary_dilation(rv, iterations=2)
    img_woodB = V.bleed(rgb, woodc & ~sz & ~ndi.binary_dilation(rimc, iterations=1), 1)
    img_strap = V.bleed(rgb, ndi.binary_erosion(strapz, iterations=1) & ~rv & ~rimc, 1)
    img_green = V.bleed(rgb, green, 1); img_purple = V.bleed(rgb, purple, 1)
    ones = np.ones(fg.shape, bool); none = None
    src = {'s_rim': img_rim, 's_woodF': img_woodF, 's_woodB': img_woodB, 's_thorns': img_green, 's_flower': img_purple, 's_leaves': img_green,
           's_bulb': img_green, 's_stem': img_green, 's_loop': img_strap, 's_tabs': img_strap, 's_strap': img_strap}
    def rot_sector(p, n):
        """turn each vertex about the shield axis into the 0..45 degree sector (the side drawing shows the rim face-on near 0)"""
        a = np.arctan2(p[:, 1], p[:, 0]); k = np.floor(a / (np.pi / 4)); d = -k * np.pi / 4
        c, s = np.cos(d), np.sin(d); R = lambda q: np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], q[:, 2]], 1)
        return R(p).astype(F32), R(n).astype(F32)
    def rot_thorn(p, n):
        """turn each thorn onto the +x thorn (seen tip-on in the side drawing)"""
        a = np.arctan2(p[:, 1], p[:, 0]); k = np.round(a / (np.pi / 4)); d = -k * np.pi / 4
        c, s = np.cos(d), np.sin(d); R = lambda q: np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], q[:, 2]], 1)
        return R(p).astype(F32), R(n).astype(F32)
    views = [('front', np.array([0, 0, 1.], F32), V.s_front, 1., False, None), ('back', np.array([0, 0, -1.], F32), V.s_back, 1., False, None),
             ('side', np.array([1., 0, 0], F32), V.s_side, .9, False, None), ('sideM', np.array([-1., 0, 0], F32), flipz(V.s_side), .7, True, None),
             ('rimrot', np.array([1., 0, 0], F32), V.s_side, .8, False, rot_sector), ('thornrot', np.array([1., 0, 0], F32), V.s_side, .8, False, rot_thorn)]
    guard = {'s_rim': {'front': ones, 'back': ones, 'side': ones, 'sideM': ones, 'rimrot': ~ndi.binary_dilation(green, iterations=2)},
             's_thorns': {'front': green, 'back': green, 'side': green, 'sideM': green, 'thornrot': green},
             's_woodF': {'front': ones, 'side': ones, 'sideM': ones}, 's_woodB': {'back': ones, 'side': ones, 'sideM': ones},
             's_flower': {'front': purple, 'side': purple, 'sideM': purple}, 's_leaves': {'front': green, 'side': green, 'sideM': green},
             's_bulb': {'front': green, 'side': green, 'sideM': green}, 's_stem': {'front': green, 'side': green, 'sideM': green},
             's_loop': {'back': ones}, 's_tabs': {'back': ones}, 's_strap': {'back': ones}}
    occl = ['s_' + n for n in ('rim', 'woodF', 'woodB', 'thorns', 'flower', 'leaves', 'bulb', 'stem', 'loop', 'tabs', 'strap', 'rivets')]
    paint(Gd, list(src), views, occl, src, guard, lambda n, c: np.zeros(len(c), F32))
    pal = {'srivet': art_palette(rgb, ndi.binary_erosion(rv, iterations=2))}
    palette_paint(Gd['s_rivets'], pal['srivet'])
    print('strap rivet palette', pal['srivet'].round().astype(int).tolist())
    return pal
def silhouettes(Gd):
    out = {}; rl = V.lantern(); rs = V.shield()
    for obj, pre, vws, ref in (('lantern', 'l_', [('front', V.l_front), ('side', V.l_side)], rl[2]), ('shield', 's_', [('front', V.s_front), ('side', V.s_side), ('back', V.s_back)], rs[2])):
        L = np.load(ME + 'out/low_exact.npz'); lv, lf = G.merge([(L[k], L[k[:-2] + '_f']) for k in L.files if k.endswith('_v') and k.startswith(pre)])
        for vn, proj in vws:
            m = zbuf_tris(lv, lf, proj, ref[vn].shape) > -1e8
            out[obj + '_' + vn] = round(float((m & ref[vn]).sum() / (m | ref[vn]).sum()), 3)
    return out
def views_img(Gd, path):
    rows = []
    for (rgb, *_), pre, vws in ((V.lantern(), 'l_', [V.l_front, V.l_side]), (V.shield(), 's_', [V.s_front, V.s_side, V.s_back])):
        can = np.zeros_like(rgb); can[:] = (227, 184, 140)
        allv = np.concatenate([g['v'] for n, g in Gd.items() if n.startswith(pre)]); allc = np.concatenate([g['col'] for n, g in Gd.items() if n.startswith(pre)])
        allvn = np.concatenate([g['n'] for n, g in Gd.items() if n.startswith(pre)])
        for proj in vws:
            u, v, dep = proj(allv); o = np.argsort(dep)
            for dx in range(2):
                for dy in range(2):
                    ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= 0) & (ui < rgb.shape[1]) & (vi >= 0) & (vi < rgb.shape[0]); can[vi[ok], ui[ok]] = allc[o][ok]
        rows.append(np.vstack([can, rgb]))
    cv2.imwrite(path, cv2.cvtColor(np.hstack(rows), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    Gd = load(); print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    print('dense outline IoU', silhouettes(Gd))
    pl = paint_lantern(Gd); ps = paint_shield(Gd); views_img(Gd, ME + 'out/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'n', 'col', 'glow')})
    json.dump({k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in {**pl, **ps}.items()}, open(ME + 'out/palettes.json', 'w'), indent=1)
