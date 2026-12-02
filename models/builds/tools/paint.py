# Paint the dense builds from the reference art (environment_kit_b.png). Each drawing is projected onto the dense vertices it can see
# (depth-tested against the game shapes posed as in that drawing), blended by |n.d|^4. Every part reads its own cleaned copy of the
# sheet: the pixels where that part is the front-most game shape in the drawing (an id buffer of the fitted shapes) and that have the
# part's colour (wood, iron, stone, red cap, cream spots, roof tiles, ivy ...), with those colours bled outward over everything else,
# so a stud never paints the wood behind it and the door never paints the tower's back.
# What the drawing does not show is filled in a second stage, only where the drawing saw nothing:
#   fence: mirrored left-right and front-back (the back is the front, the left post side is the right one's)
#   sign: post mirrored left-right / front-back; the board's back is its front mirrored through the board's middle plane
#   mushroom: cap, stem and spots turned about the upright axis in 45 deg steps (round), the spots from the cream only
#   torch: turned in 90 deg steps (square post, octagonal brazier)
#   windmill: tower, band, beam ends, roof, finial turned in 22.5 deg steps from plain stone / wood / tiles (no door, windows, ivy);
#             each sail is painted from its own drawn arm (posed to the drawn angle), its back from its front
# Glow (atlas alpha): the torch's fire bed by brightness, the windmill's lit window glass by its warm yellow.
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
def bleed_reg(rgb, m, reg, pad=60, erode=1):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
def load():
    d = np.load(ME + 'out/dense.npz'); Gd = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; Gd[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
    L = np.load(ME + 'out/low_exact.npz'); low = {k[:-2]: (L[k], L[k[:-2] + '_f']) for k in L.files if k.endswith('_v')}
    return Gd, low
def mirror_ax(ax, c=0.0):
    def m(p, n): p = p.copy(); n = n.copy(); p[:, ax] = 2 * c - p[:, ax]; n[:, ax] *= -1; return p, n
    return m
def mirror2(p, n): p = p.copy(); n = n.copy(); p[:, [0, 2]] *= -1; n[:, [0, 2]] *= -1; return p, n
def turn_y(a):
    R = S.rot_y(a).astype(F32)
    def m(p, n): return p @ R.T, n @ R.T
    return m
ident = lambda n, p, nn: (p, nn)
def paint(Gd, low, names, views, src, glowfn, occl, reg):
    """views: dicts(name, proj, stage, prio, pose(part, p, n), mir=None, parts=None (= all)). Depth buffer of a view: the game shapes
    of occl in the view's pose."""
    t = time.time(); shape = V.masks()[0].shape[:2]; zbs = {}
    for vw in views:
        key = vw['name'].split(':')[0]
        if key in zbs: continue
        parts = []
        for n in occl:
            v, f = low[n]; v2, _ = vw['pose'](n, np.asarray(v, F32), np.zeros_like(v)); parts.append((v2, f))
        lv, lf = G.merge(parts); zbs[key] = zbuf_tris(lv, lf, vw['proj'], shape, reg)
    stages = sorted(set(vw['stage'] for vw in views))
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); gl = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy(); gl2 = gl.copy()
        for st in stages:
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                p, nn = vw['pose'](n, p, nn); u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zbs[vw['name'].split(':')[0]], u, vv) - .008).astype(F32)
                nd = np.clip(nn @ vw['proj'].D, 0, 1); img = src[n][min(st, max(src[n]))] if isinstance(src[n], dict) else src[n]
                w = nd ** WEXP * vw['prio'] * vis * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); gv = glowfn(n, c, u, vv)
                acc += c * w[:, None]; ws += w; gl += gv * w
                w2 = nd * vw['prio'] * vis * (1 - seen); acc2 += c * w2[:, None]; ws2 += w2; gl2 += gv * w2
            seen = np.maximum(seen, seen_st)
        good = ws > .01; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]; glow = np.zeros(nv, F32); glow[good] = gl[good] / ws[good]
        fb = ~good & (ws2 > .03); col[fb] = acc2[fb] / ws2[fb][:, None]; glow[fb] = gl2[fb] / ws2[fb]; good = good | fb
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .03]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]; glow[dst] = glow[good][ix]
        elif dst.any():     # nothing of this part is seen from any view: the median of its own source colours
            s0 = src[n][1] if isinstance(src[n], dict) else src[n]; col[:] = np.median(s0[reg[1]:reg[3], reg[0]:reg[2]].reshape(-1, 3), 0)
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = glow.astype(F32); g['seen'] = good
        print('%-12s painted from art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def id_buffer(low, names, pose, proj, reg):
    shape = V.masks()[0].shape[:2]; best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        v, f = low[n]; v2, _ = pose(n, np.asarray(v, F32), np.zeros_like(v)); z = zbuf_tris(v2, f, proj, shape, reg)
        b = z > best; best[b] = z[b]; ids[b] = i
    return ids
def classes(rgb):
    H, Sa, Vv = V.hsv(rgb); C = {}
    C['grey'] = (Sa < .24) & (Vv > .42)
    C['iron'] = (Sa < .32) & (Vv < .62) & (Vv > .12)
    C['wood'] = (H < 42) & (Sa > .42) & (Vv < .95) & (Vv > .2)
    C['red'] = ((H < 18) | (H > 340)) & (Sa > .5)
    C['cream'] = (Sa < .45) & (Vv > .7) & (H > 12) & (H < 55)
    C['green'] = (H > 62) & (H < 150) & (Sa > .34)
    C['gold'] = (H > 30) & (H < 56) & (Sa > .55) & (Vv > .55)
    C['stone'] = (Sa < .42) & ~C['green']
    C['fire'] = (H < 62) & (Sa > .35) & (Vv > .72)
    C['cloth'] = (Vv > .88) & (Sa < .3)          # the sails' cream cloth (brighter than any wall stone)
    return C, (H, Sa, Vv)
def part_src(rgb, M, obj, ids, names, rules, reg, C):
    """src image per part: (id-buffer region of the part, eroded) & its colour class, bled outward. A rule may be a dict
    {stage: rule} (the drawing itself, and a plainer source for the symmetric fills)"""
    m = M[obj]; out = {}
    for i, n in enumerate(names):
        r = rules.get(n, None)
        if isinstance(r, dict):
            out[n] = {st: part_src(rgb, M, obj, ids, names, {n: rr}, reg, C)[n] for st, rr in r.items()}; continue
        cls = r; idm = ndi.binary_erosion(ids == i, iterations=3 if n in ('w_tower', 'w_roof') else 1) & m
        cm = cls(C) & m if callable(cls) else m
        ok = lambda q: ndi.binary_erosion(q).sum() >= 30          # enough left after the bleed's 1-px erosion
        sel = idm & cm
        if not ok(sel): sel = ndi.binary_dilation(ids == i, iterations=4) & cm & m
        if not ok(sel): sel = ndi.binary_dilation(ids == i, iterations=10) & cm & m
        if not ok(sel): sel = cm
        print('  src %-12s %6d px' % (n, int(sel.sum())))
        out[n] = bleed_reg(rgb, sel, reg)
    return out
def run(obj, pre, views_fn, rules, glowfn, Gd, low, cams, rig, pose_draw=ident, skip=()):
    rgb, M, bg = V.masks(); C, _ = classes(rgb); names = sorted(n for n in Gd if n.startswith(pre) and n not in skip); reg = V.REG[obj]
    proj = V.make_proj(cams[obj]); ids = id_buffer(low, names, pose_draw, proj, reg)
    src = part_src(rgb, M, obj, ids, names, rules, reg, C)
    views = views_fn(proj, names); paint(Gd, low, names, views, src, glowfn, names, reg)
    return ids, names, src
no_glow = lambda n, c, u, v: np.zeros(len(c), F32)
def main():
    Gd, low = load(); cams = json.load(open(ME + 'out/cams.json')); rig = json.load(open(ME + 'out/rig.json'))
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    D = lambda name, proj, st, prio, **k: dict(name=name, proj=proj, stage=st, prio=prio, pose=k.pop('pose', ident), **k)
    # fence
    wood = lambda C: C['wood'] & ~ndi.binary_dilation(C['grey'], iterations=2); grey = lambda C: C['grey']
    run('fence', 'f_', lambda pr, nm: [D('d', pr, 1, 1.)] + [D('d:' + k, pr, 2, .8, mir=m) for k, m in (('mx', mirror_ax(0)), ('mz', mirror_ax(2)), ('mxz', mirror2))],
        {'f_postL': wood, 'f_postR': wood, 'f_rails': wood, 'f_studs': grey}, no_glow, Gd, low, cams, rig)
    # sign
    zm = rig['sign']['zmid']
    run('sign', 's_', lambda pr, nm: [D('d', pr, 1, 1.), D('d:mx', pr, 2, .8, mir=mirror_ax(0), parts={'s_post'}), D('d:mz', pr, 2, .8, mir=mirror_ax(2), parts={'s_post'}),
                                      D('d:mxz', pr, 2, .7, mir=mirror2, parts={'s_post'}), D('d:mb', pr, 2, .9, mir=mirror_ax(2, zm), parts={'s_board', 's_studs'})],
        {'s_post': wood, 's_board': wood, 's_studs': grey}, no_glow, Gd, low, cams, rig)
    # mushroom
    yy = np.arange(1254)[:, None]
    run('mush', 'm_', lambda pr, nm: [D('d', pr, 1, 1.)] + [D('d:r%d' % k, pr, 2, 1 - .04 * min(k, 8 - k), mir=turn_y(np.radians(45 * k))) for k in range(1, 8)],
        {'m_cap': lambda C: C['red'] | (~C['cream'] & (yy < 1072)), 'm_spots': lambda C: C['cream'] & (yy < 1062), 'm_spotsb': lambda C: C['cream'] & (yy < 1062),
         'm_stem': lambda C: ~C['red'] & (yy > 1066)}, no_glow, Gd, low, cams, rig)
    # torch
    def tglow(n, c, u, v):
        if n != 't_embers': return np.zeros(len(c), F32)
        return np.clip((c.mean(1) - 140) / 80, 0, 1).astype(F32)
    rv = lambda C: C['grey'] & ~C['fire']; ir = lambda C: (C['iron'] | C['grey']) & ~C['fire'] & ~C['wood']
    run('torch', 't_', lambda pr, nm: [D('d', pr, 1, 1.)] + [D('d:r%d' % k, pr, 2, .85, mir=turn_y(np.radians(90 * k))) for k in (1, 2, 3)],
        {'t_stones': lambda C: ~C['iron'] | (yy > 1172), 't_iron': ir, 't_post': lambda C: C['wood'] & ~C['fire'], 't_brazier': ir, 't_slats': ir, 't_rivets': rv,
         't_embers': lambda C: C['fire'] & (yy > 835)}, tglow, Gd, low, cams, rig)
    # windmill: sails posed to their drawn arms for the drawing
    R = rig['mill']; hub = np.array(R['hub'], F32)
    def pose_mill(n, p, nn):
        if not (n.startswith('w_sail') or n.startswith('w_board')): return p, nn
        k = int(n[-1]); a = R['drawnAng'][k] - R['gameAng'][k]; M_ = S.rot_z(-a).astype(F32)
        return (p - hub) @ M_.T + hub, nn @ M_.T
    round_parts = {'w_tower', 'w_band', 'w_ends', 'w_roof', 'w_finial'}; sails = {'w_sail%d' % k for k in range(4)}
    def mviews(pr, nm):
        out = [D('d', pr, 1, 1., pose=pose_mill)]
        for k in range(1, 16): out.append(D('d:r%d' % k, pr, 2, 1 - .03 * min(k, 16 - k), mir=turn_y(np.radians(22.5 * k)), parts=round_parts, pose=pose_mill))
        out.append(D('d:sb', pr, 2, .9, mir=mirror_ax(2, R['hub'][2]), parts=sails | {'w_hub'}, pose=pose_mill))
        return out
    def mglow(n, c, u, v):
        if n != 'w_glass': return np.zeros(len(c), F32)
        h = cv2.cvtColor(c.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(F32)
        return (np.clip((h[:, 2] / 255 - .5) / .3, 0, 1) * (h[:, 1] / 255 > .45)).astype(F32)
    st = lambda C: C['stone'] & ~C['wood'] & ~C['cream'] | (C['stone'] & (yy > 1060))
    sailc = lambda C: (C['wood'] | C['cream']) & ~C['red'] & ~C['green']
    plain = lambda C: C['stone'] & ~ndi.binary_dilation(C['green'] | C['wood'] | C['gold'] | C['fire'], iterations=3)
    rules = {'w_tower': {1: lambda C: C['stone'] & ~C['wood'] & ~C['green'], 2: plain}, 'w_band': lambda C: C['wood'], 'w_ends': lambda C: C['wood'], 'w_roof': lambda C: C['red'],
             'w_finial': lambda C: C['gold'] | C['wood'], 'w_doorframe': lambda C: C['stone'] & ~C['green'], 'w_rocks': lambda C: C['stone'] & ~C['green'], 'w_ivy': lambda C: C['green'],
             'w_knock': lambda C: C['iron'] | C['grey'], 'w_door': lambda C: ~C['green'] & ~C['stone'] | C['iron'], 'w_frames': lambda C: ~C['green'], **{s: sailc for s in sails}}
    extra = [n for n in Gd if n.startswith('w_board')] + ['w_deck', 'w_rail', 'w_joists', 'w_axle']
    ids, mnames, msrc = run('mill', 'w_', mviews, rules, mglow, Gd, low, cams, rig, pose_draw=pose_mill, skip=extra)
    paint_extra(Gd, R, V.make_proj(cams['mill']), pose_mill, ids, mnames, msrc)
    views_img(Gd, cams, ME + 'out/dense_views.png', pose_mill)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'n', 'col', 'glow')})
    # flame colours for the torch's light (core -> tip), read from the drawn flames above the brazier
    rgb = V.masks()[0]; C, (H, Sa, Vv) = classes(rgb); m = V.masks()[1]['torch']; fl = m & (yy < 836) & C['fire']
    L_ = rgb.astype(F32) @ np.array([.3, .59, .11], F32); q = np.percentile(L_[fl], [10, 40, 70, 95]); pal = {}
    for k, (a, b) in enumerate(((0, q[0]), (q[0], q[1]), (q[1], q[2]), (q[2], 999))): pal['flame%d' % k] = np.median(rgb[fl & (L_ >= a) & (L_ < b)].astype(F32), 0).tolist()
    gm = V.masks()[1]['mill'] & C['gold'] & (Vv > .8) & (yy > 1080); pal['window'] = np.median(rgb[gm].astype(F32), 0).tolist() if gm.sum() > 20 else [255, 200, 90]
    pal['ground'] = V.masks()[2][1240, 30].tolist()
    print('flame colours (dark -> bright)', {k: np.round(v).astype(int).tolist() for k, v in pal.items()})
    json.dump(pal, open(ME + 'out/palettes.json', 'w'), indent=1)
def tri_wave(x):
    """0..1..0 every 2 units (mirrored repeats, so a repeated drawing has no seams)"""
    f = np.mod(x, 2.0); return np.where(f < 1, f, 2 - f)
def paint_extra(Gd, R, proj, pose, ids, names, src):
    """The upgrade's parts (not in the drawing) are painted by laying each of their dense points onto a drawn surface of the same
    material and reading the drawing there (no invented texture):
      sail boards -> their own sail's drawn timber: the board is three planks running out from the pin, each read along one of the
                     drawn long rails / the spar (the drawing's own wood grain and shading), from the sail's wood pixels only
      balcony deck -> the drawn timber band: the band's front (+-22.5 deg, mirrored repeats round the ring) laid along the deck's
                     circumference, its height repeated in three mirrored rows across the deck's 0.8 m (ring planks)
      rail, posts, joists, windshaft -> the drawn band read along each beam's length (grain along the beam)"""
    rgb = V.masks()[0]; m = V.masks()[1]['mill']; C, _ = classes(rgb); reg = V.REG['mill']
    hub = np.array(R['hub'], np.float64); bR, bY, bH = R['bandR'], R['bandY'], R['bandH']; yb0, yb1 = bY - bH / 2 + .025, bY + bH / 2 - .025
    arc = bR * np.pi / 4                                    # length of the band's drawn front used per repeat (45 deg)
    def band_pt(along, across):
        """a point on the drawn band: along (m, mirrored every arc), across 0..1 (bottom..top of the band)"""
        a = np.radians(-22.5) + tri_wave(along / arc) * np.radians(45); y = yb0 + np.clip(across, 0, 1) * (yb1 - yb0)
        return np.stack([bR * np.sin(a), y, bR * np.cos(a)], 1)
    def sample_at(img, P3):
        u, v, _ = proj(P3.astype(F32)); return sample(img, u, v)
    band = src['w_band']
    def beam_paint(p, segs, hw):
        """grain along the nearest of segs [(a, b)]; across = the offset from the beam's middle line (two directions mixed)"""
        p = np.asarray(p, np.float64); best = np.full(len(p), np.inf); L = np.zeros(len(p)); X = np.zeros(len(p))
        for si, (a, b) in enumerate(segs):
            a = np.asarray(a, np.float64); b = np.asarray(b, np.float64); d = b - a; ln = np.linalg.norm(d); d /= ln
            t = np.clip((p - a) @ d, 0, ln); q = p - (a + np.outer(t, d)); dist = np.linalg.norm(q, axis=1)
            e1 = np.cross(d, [0, 1., 0]) if abs(d[1]) < .9 else np.array([1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
            x = .5 + ((q @ e1) + (q @ e2)) / (4 * hw); sel = dist < best; best[sel] = dist[sel]; L[sel] = t[sel] + .37 * si; X[sel] = x[sel]
        return band_pt(L, X)
    B = R['balcony']; BA = R['balc']; N = R['N']; angs = np.radians(R['ph']) + 2 * np.pi * np.arange(N) / N
    for n in [k for k in Gd if k.startswith('w_board')] + ['w_deck', 'w_rail', 'w_joists', 'w_axle']:
        g = Gd[n]; p = np.asarray(g['v'], np.float64)
        if n.startswith('w_board'):
            k = int(n[-1]); a = R['gameAng'][k]; bd = R['board']; q = p - np.array(R['pins'][k])     # the board's own (level) frame
            w = bd['w']; z0, z1 = bd['z0'], bd['z0'] + bd['d']
            j = np.clip(np.floor((q[:, 0] + w / 2) / (w / 3)), 0, 2).astype(int); uu = np.mod(q[:, 0] + w / 2, w / 3) / (w / 3)
            xr = np.array([-R['sailW'] / 2, 0, R['sailW'] / 2])[j] + (uu - .5) * .04
            yr = R['sailIn'] + .06 + np.clip((q[:, 2] - z0) / (z1 - z0), 0, 1) * (R['sailR'] - R['sailIn'] - .12)
            flat = np.stack([xr, yr, np.full(len(q), .045)], 1) @ S.rot_z(-a).T + hub   # on its sail's drawn face, in the model frame
            flat, _ = pose(n.replace('board', 'sail'), flat.astype(F32), np.zeros_like(flat, F32))
            i = names.index('w_sail%d' % k); sel = ndi.binary_erosion(ids == i, iterations=2) & C['wood'] & ~ndi.binary_dilation(C['red'], iterations=2) & m   # the frame's timber, never the roof behind it
            if 'img' not in R.setdefault('_srcw', {}).get(k, {}): R['_srcw'][k] = {'img': bleed_reg(rgb, sel, reg)}
            col = sample_at(R['_srcw'][k]['img'], np.asarray(flat, np.float64))
        elif n == 'w_deck':
            rho = np.hypot(p[:, 0], p[:, 2]); th = np.arctan2(p[:, 0], p[:, 2])
            across = tri_wave((rho - B['rIn']) / (B['flat'] - B['rIn']) * 3)  # three ring planks across the deck
            col = sample_at(band, band_pt(th * (B['rIn'] + B['flat']) / 2, across))
        elif n == 'w_rail':
            ry = B['top'] - BA['rail_t'] / 2; rr = B['rr']
            ring = [((rr * np.sin(a0), ry, rr * np.cos(a0)), (rr * np.sin(a1), ry, rr * np.cos(a1))) for a0, a1 in zip(angs, np.roll(angs, -1))]
            posts = [((rr * np.sin(a0), B['y1'], rr * np.cos(a0)), (rr * np.sin(a0), B['top'], rr * np.cos(a0))) for a0 in angs]
            col = sample_at(band, beam_paint(p, ring + posts, BA['post'] / 2))
        elif n == 'w_joists':
            segs = []
            for a0 in np.radians(R['joistAng']):
                o = np.array([np.sin(a0), 0, np.cos(a0)]); segs.append((o * 1.2 + [0, B['y0'] - BA['joist_h'] / 2, 0], o * B['flat'] + [0, B['y0'] - BA['joist_h'] / 2, 0]))
            col = sample_at(band, beam_paint(p, segs, BA['joist_w'] / 2))
        else:
            col = sample_at(band, beam_paint(p, [((0, hub[1], 1.0), (0, hub[1], hub[2]))], .11))
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['glow'] = np.zeros(len(p), F32); g['seen'] = np.ones(len(p), bool)
        print('%-12s painted from the drawn %s' % (n, 'sail timber' if n.startswith('w_board') else 'timber band'), flush=True)
    R.pop('_srcw', None)
def views_img(Gd, cams, path, pose):
    rgb = V.masks()[0]; rows = []
    for obj, pre in (('fence', 'f_'), ('sign', 's_'), ('mush', 'm_'), ('torch', 't_'), ('mill', 'w_')):
        x0, y0, x1, y1 = V.REG[obj]; can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140); proj = V.make_proj(cams[obj])
        P_, C_ = [], []
        for n, g in Gd.items():
            if n.startswith(pre): p, _ = pose(n, g['v'], g['n']); P_.append(p); C_.append(g['col'])
        allv = np.concatenate(P_); allc = np.concatenate(C_); u, v, dep = proj(allv); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = allc[o][ok]
        rows.append(np.vstack([can, rgb[y0:y1, x0:x1]]))
    Hh = max(r.shape[0] for r in rows); rows = [np.pad(r, ((0, Hh - r.shape[0]), (0, 0), (0, 0)), constant_values=255) for r in rows]
    cv2.imwrite(path, cv2.cvtColor(np.hstack(rows), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
