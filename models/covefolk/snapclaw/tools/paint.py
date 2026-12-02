# Paint the dense snapclaw from the drawings: project every dense vertex into each drawing it faces (depth-tested), blend by |n.d|^4,
# keep only colours that can belong to that part (sandstone for the block, crab red / cream / dark for the crab, dark for the opening),
# use the mirrored drawings for the crab's right side (all drawings look at its left side), let the tucked drawing fill the block's
# front where the eyes hide it, then fill whatever no drawing shows from the nearest painted vertex of the same piece.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; WEXP = 4
CF = json.load(open(ME + 'out/crab_fit.json')); FS = json.load(open(ME + 'out/shell_fit.json')); RIG = json.load(open(ME + 'out/rig.json'))
CAMS = dict(CF['cams']); CAMS['tuck'] = FS['cams'].get('tuck_rest', FS['cams']['tuck'])   # the tucked drawing's camera, fitted to the resting block
def load():
    d = np.load(ME + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], sub=d[n + '_sub'])
    return G
def kind(n):
    if n == 'shell': return 'shell'
    if n == 'gap': return 'gap'
    if n.startswith('eye'): return 'eye'
    if n.startswith('leg'): return 'leg'
    return 'crab'
def zbuf(u, v, depth, shape, k=3):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, np.float32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
MIR = np.array([-1, 1, 1], np.float32)
# (name, camera key, mirrored, priority)
VIEWS = [('front', 'front', False, 1.), ('q1', 'q1', False, 1.), ('side', 'side', False, 1.), ('q3', 'q3', False, 1.), ('back', 'back', False, 1.),
         ('q1M', 'q1', True, .9), ('sideM', 'side', True, .9), ('q3M', 'q3', True, .9)]
def guard(k, c):
    """True where the drawn colour can belong to this kind of piece"""
    hsv = cv2.cvtColor(c.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)
    H, S_, Vv = hsv[:, 0] * 360 / 256, hsv[:, 1] / 255, hsv[:, 2] / 255
    sand = (H >= 24.5) & (H < 52) & (Vv > .55) & ((S_ > .3) | (Vv > .9))
    red = (H < 24.5) & (S_ > .45)
    dark = Vv < .45
    if k == 'shell': return sand & (S_ > .3) & ~((S_ < .5) & (Vv < .8))
    if k == 'gap': return dark | ((Vv < .6) & (H < 30))
    if k == 'eye': return ~(sand & (S_ > .55))
    if k == 'leg': return red | dark
    return ~(sand & (S_ > .55)) | red                     # body, claws, pincers: crab red, cream, dark
def paint(G):
    t = time.time(); rgb, fg, bg = V.sheet(); C = V.classes(rgb, fg)
    ok_img = ndi.binary_erosion(fg, iterations=1)
    img = V.bleed(rgb, fg, 1)
    shm = ndi.binary_opening(C['shell'], iterations=1)
    img_shell = V.bleed(rgb, shm, 1)                          # the block's own colours spread over the eyes and crab (refused anyway)
    # never paint the block from right beside the drawn eyes, pupils and the dark opening (their pale rims look like sandstone)
    Hh, Ss, Vv = V.hsv(rgb); eyeish = fg & (((Ss < .3) & (Vv > .8)) | (Vv < .45)); eyeish[400:] = False
    lab, nl = ndi.label(eyeish); szs = ndi.sum(eyeish, lab, range(1, nl + 1)); eyeish = np.isin(lab, 1 + np.nonzero(szs > 25)[0])
    near_eye = ndi.binary_dilation(eyeish, iterations=7)
    sh_in = ndi.binary_erosion(ndi.binary_opening(C['shell'], iterations=2), iterations=3)    # the block is painted only from well inside the drawn block
    # the dark opening: the front drawing with the eyes, stalks and anything not dark painted out from the dark around them
    notdark = ~((Vv < .45) | ((Vv < .6) & (Hh < 30))); notdark[:150] = False; notdark[300:] = False; notdark[:, :150] = False; notdark[:, 380:] = False
    img_gap = cv2.inpaint(rgb, ndi.binary_dilation(notdark, iterations=2).astype(np.uint8), 6, cv2.INPAINT_TELEA)
    names = list(G); occl = [n for n in names if n != 'gap']
    allv = np.concatenate([G[n]['v'] for n in occl])
    Z = {}
    for vn, ck, mir, pr in VIEWS:
        P = V.make_proj(CAMS[ck]); u, v, d = P(allv * MIR if mir else allv); Z[vn] = (zbuf(u, v, d, fg.shape), P)
    # the tucked drawing: the block resting on its bottom face
    tk = RIG['tuck']; Rx = np.array([[1, 0, 0], [0, np.cos(tk['rx']), -np.sin(tk['rx'])], [0, np.sin(tk['rx']), np.cos(tk['rx'])]], np.float32)
    PT = V.make_proj(CAMS['tuck']); sv = G['shell']['v'] @ Rx.T + np.array([0, tk['dy'], 0], np.float32); u, v, d = PT(sv); ZT = zbuf(u, v, d, fg.shape)
    # shift the block's colours by the small difference to the stepping blocks of the cove kit (the crab hides among them)
    k2 = V.seg.load(V.K2); sub = k2[830:975, 470:710].reshape(-1, 3).astype(np.float32); sub = sub[~((sub[:, 1] > 200) & (sub[:, 0] < 100) & (sub[:, 2] < 100))]
    c2 = rgb[V.region(C['shell'], (30, 40, 2172, 400))].astype(np.float32); SHIFT = sub.mean(0) - c2.mean(0)
    print('block colour shift toward the cove stepping block (R,G,B):', SHIFT.round(1))
    for n in names:
        g = G[n]; k = kind(n); vtx = g['v']; nr = g['n']; acc = np.zeros((len(vtx), 3), np.float32); ws = np.zeros(len(vtx), np.float32)
        acc2 = acc.copy(); ws2 = ws.copy()
        for vn, ck, mir, pr in VIEWS:
            if k == 'gap' and vn != 'front': continue
            zb, P = Z[vn]; p = vtx * MIR if mir else vtx; nn = nr * MIR if mir else nr
            if mir: sel = vtx[:, 0] < .02      # mirrored drawings paint only the crab's right side
            else: sel = vtx[:, 0] > -.02 if vn in ('q1', 'side', 'q3') else np.ones(len(vtx), bool)
            u, vv, d = P(p); vis = sel & sample(ok_img, u, vv)
            if k == 'shell': vis &= ~sample(near_eye, u, vv) & sample(sh_in, u, vv)
            if k != 'gap': vis &= d >= sample(zb, u, vv) - .025
            c = sample(img_shell if k == 'shell' else img_gap if k == 'gap' else img, u, vv).astype(np.float32)
            gd = guard(k, c) if k != 'gap' else np.ones(len(c), bool)
            if g['sub'].any():      # the pincer fingers: drawn cream-tan; only cream paints them
                hs = cv2.cvtColor(c.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)
                cream = (hs[:, 1] / 255 < .6) & (hs[:, 2] / 255 > .72); fsel = g['sub'] == 1; gd = np.where(fsel, cream, gd & ~cream if k == 'crab' and n.startswith('claw') else gd)
            nd = np.clip(nn @ P.D, 0, 1); w = nd ** WEXP * pr * vis * gd
            if k == 'eye' and vn == 'front': w = w * 3          # the eye faces belong to the front drawing
            acc += c * w[:, None]; ws += w; w2 = nd * pr * vis * gd; acc2 += c * w2[:, None]; ws2 += w2
        good = ws > .03; fb = ~good & (ws2 > .08); src = np.where(good, 0, np.where(fb, 1, 3)).astype(np.uint8)
        col = np.zeros((len(vtx), 3), np.float32); col[good] = acc[good] / ws[good][:, None]; col[fb] = acc2[fb] / ws2[fb][:, None]; good |= fb
        if k == 'shell':        # what the eyes and claws hide on the block: from the tucked drawing (the same block, nothing in front)
            u, vv, d = PT(sv); vis = (d >= sample(ZT, u, vv) - .025) & sample(ok_img, u, vv)
            # and the block's front below its ridge: the standing drawings show it in the crab's shadow, the tucked drawing shows it lit
            lowfront = (vtx[:, 1] < FS['shell'].get('yM', .78)) & (vtx[:, 2] > 0) & ((nr[:, 2] > .3) | (nr[:, 1] < -.2))
            nt = nr @ Rx.T; c = sample(img_shell, u, vv).astype(np.float32); ok = vis & guard(k, c) & (~good | lowfront) & (nt @ PT.D > .15)
            ok &= vv < V.TUCK_G - 8          # not the drawn block's bottom rim (its ground shadow)
            col[ok] = c[ok]; good |= ok; src[ok] = 2
            stale = lowfront & ~ok; good &= ~stale; src[stale] = 3     # lower front the tucked drawing can't see: filled from its lit neighbours
            col += SHIFT
            # the block's top: every drawing of the crab sees it almost edge-on, so it is painted from the top of the cove kit's
            # stepping block (K2, bottom row, second), the block the crab hides among: a homography from the top face to that drawn top
            top = nr[:, 1] > .9
            if top.any():
                hw = float(np.abs(vtx[top, 0]).max()); z0, z1 = float(vtx[top, 2].min()), float(vtx[top, 2].max())
                srcp = np.float32([[hw, z1], [-hw, z1], [hw, z0], [-hw, z0]]); dstp = np.float32([[590, 892], [485, 862], [697, 857], [598, 829]])
                c_ = np.float32(dstp.mean(0)); dstp = c_ + (dstp - c_) * .9        # keep off the bright drawn rim
                Hm = cv2.getPerspectiveTransform(srcp, dstp); xy = cv2.perspectiveTransform(vtx[top][:, [0, 2]].reshape(-1, 1, 2).astype(np.float32), Hm).reshape(-1, 2)
                col[top] = sample(k2, xy[:, 0], xy[:, 1]).astype(np.float32); good[top] = True; src[top] = 1
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([vtx, nr * .15, g['sub'][:, None] * 10.])     # fill from the same kind of surface (finger from finger)
            if (good & (g['sub'] == 1)).any() or not g['sub'].any():
                tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
            else:
                tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
                fs = dst & (g['sub'] == 1); col[fs] = (236, 196, 150)
        if g['sub'].all() and not good.any(): col[:] = (236, 196, 150)
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['src'] = src
        print('%-7s painted from the art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def views_img(G, path):
    """the painted dense sculpt splatted at the five drawings' cameras, above the sheet"""
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (222, 179, 138)
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g['col'] for g in G.values()])
    for vn in V.ORDER:
        P = V.make_proj(CAMS[vn]); u, v, d = P(allv); o = np.argsort(d); x0, y0, x1, y1 = V.REG[vn]
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= x0) & (ui < x1) & (vi >= y0) & (vi < y1)
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.vstack([canvas[40:400], rgb[40:400]]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    paint(G); views_img(G, ME + 'dbg/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'src')})
    if '--src' in sys.argv:
        pal = np.array([(60, 120, 255), (0, 220, 220), (40, 220, 40), (255, 40, 40)], np.uint8)
        for g in G.values(): g['col'] = pal[g['src']]
        views_img(G, ME + 'dbg/dense_src.png')
