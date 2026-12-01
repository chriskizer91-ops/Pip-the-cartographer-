# Paint the dense thornbug from the reference art: project each view onto the vertices it can see, blend by |n.d|^4,
# keep colours that belong to the part (colour guards), then fill what no view shows from the nearest painted vertex of the same part.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
ME = V.ME; WEXP = 4
RIG = json.load(open(ME + 'out/rig.json')); SUB = RIG['sub']
def load():
    d = np.load(ME + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], sub=d[n + '_s'])
    return G
P = json.load(open(ME + 'out/profiles.json'))
ZB0, ZF0 = min(P['side']['zb']), max(P['side']['zf']); XW0 = max(P['front']['xw'])
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, np.float32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
# view table: name, direction the camera looks FROM, pixel mapping p -> (u, v, depth), priority, region (u0, v0, u1, v1) of the sheet
VIEWS = [('front', np.array([0, 0, 1.]), lambda p: (V.F_CX + p[:, 0] * V.SF, V.F_G - p[:, 1] * V.SF, p[:, 2]), 1.0, (60, 0, 760, 470)),
         ('side', np.array([1., 0, 0]), lambda p: (V.S_CZ - p[:, 2] * V.SS, V.S_G - p[:, 1] * V.SS, p[:, 0]), 1.0, (60, 480, 760, 1024)),
         ('sideM', np.array([-1., 0, 0]), lambda p: (V.S_CZ - p[:, 2] * V.SS, V.S_G - p[:, 1] * V.SS, -p[:, 0]), .9, (60, 480, 760, 1024)),
         ('top', np.array([0, 1., 0]), lambda p: (V.T_CX + p[:, 0] / XW0 * V.T_HW, V.T_V0 + (p[:, 2] - ZB0) / (ZF0 - ZB0) * (V.T_V1 - V.T_V0), p[:, 1]), 1.0, (780, 470, 1536, 1024))]
def guard(sub, c):
    """True where the art colour can belong to this kind of part"""
    R_, G_, B_ = c[:, 0], c[:, 1], c[:, 2]
    green = (G_ > R_ + 6) & (G_ > B_ + 15)
    orange = (R_ > G_ + 45) & (R_ > 150) & (B_ < 70)
    brown = (R_ > G_ + 12) & (G_ < .72 * R_) & (R_ < 235) & (B_ < 110) & (R_ > B_ + 30) & ~((B_ < 16) & (R_ > 170))
    tan = (R_ > 150) & (B_ > 65) & (R_ - B_ > 55) & (G_ > 110)
    olive = (G_ > B_ + 30) & (R_ > G_ - 12) & (G_ >= .7 * R_) & (R_ < 205)
    s = SUB[sub]
    if s == 'shell': return green
    if s == 'spike': return orange
    if s == 'belly': return olive
    if s == 'head': return ~(green & (G_ > 118)) & ~tan & ~olive | ((R_ > 200) & (G_ > 120) & (B_ < 80))   # dark green face, yellow eyes, dark brows (never lime shell, mandible tan or belly olive)
    if s == 'mand': return tan
    return brown & ~orange
def paint(G, dbg=True):
    t = time.time(); rgb, fg, bg, C = V.sheet()
    ok_img = ndi.binary_dilation(fg, iterations=2); img = V.bleed(rgb, fg)
    # the drawn spikes, their dark rims and cast shadows: never paint these onto the shell (our spikes don't sit exactly where the drawing's do)
    Hh, Ss, Vv = V.CL.hsv(rgb); spk = fg & (Hh >= 10) & (Hh < 42) & (Ss > .86) & (Vv > .5)
    spk = ndi.binary_fill_holes(ndi.binary_closing(spk, iterations=2)); spk[310:480] = False; spk[815:] = False
    near_spike = ndi.binary_dilation(spk, iterations=6)
    # for the shell: the drawing with its spikes painted out (inpainted from the shell around them)
    ip = near_spike.copy(); ip[:470, int(V.F_CX) - 13:int(V.F_CX) + 14] = False; ip[470:, int(V.T_CX) - 13:int(V.T_CX) + 14] = False   # keep the dark centre seam (its spikes are refused by the guard and filled from the seam)
    img_shell = V.bleed(cv2.inpaint(rgb, ip.astype(np.uint8), 9, cv2.INPAINT_TELEA), fg)
    names = list(G); allv = np.concatenate([G[n]['v'] for n in names])
    # our spikes don't stand where the drawn ones do, so they don't hide the shell from the drawing (a drawn spike there is refused by the guard)
    nosp = np.concatenate([G[n]['v'] for n in names if SUB[G[n]['sub'][0]] != 'spike'])
    proj = {}
    for vn, d, fn, prio, reg in VIEWS:
        u, v, dep = fn(allv); zb = zbuf(u, v, dep, rgb.shape[:2], 2); u, v, dep = fn(nosp); zb2 = zbuf(u, v, dep, rgb.shape[:2], 2)
        rm = np.zeros(rgb.shape[:2], bool); rm[reg[1]:reg[3], reg[0]:reg[2]] = True; proj[vn] = (zb, rm, zb2)
    for n in names:
        g = G[n]; v = g['v']; nr = g['n']; sub = g['sub']; acc = np.zeros((len(v), 3), np.float32); wsum = np.zeros(len(v), np.float32)
        acc2 = acc.copy(); wsum2 = wsum.copy()
        for vn, d, fn, prio, reg in VIEWS:
            zb, rm, zb2 = proj[vn]; u, vv, dep = fn(v)
            if SUB[sub[0]] in ('shell', 'belly'): zb = zb2
            vis = (dep >= sample(zb, u, vv) - .02) & sample(rm, u, vv) & sample(ok_img, u, vv)
            c = sample(img_shell if SUB[sub[0]] == 'shell' else img, u, vv).astype(np.float32)
            gd = guard(sub[0], c)
            if SUB[sub[0]] == 'head' and vn in ('side', 'sideM'): w_head = np.clip((.45 - nr[:, 2]) / .3, 0, 1)   # the eyes belong to the front drawing
            else: w_head = 1.
            nd = np.clip(nr @ d.astype(np.float32), 0, 1)
            w = nd ** WEXP * prio * vis * gd * w_head
            if vn == 'top': w = w * np.clip((nr[:, 1] - .45) / .15, 0, 1)
            if vn == 'front' and SUB[sub[0]] in ('head', 'mand'): w = w * 3      # the face belongs to the front drawing
            acc += c * w[:, None]; wsum += w
            w2 = nd * prio * vis * gd * w_head; acc2 += c * w2[:, None]; wsum2 += w2   # broad fallback for surfaces no view faces
        good = wsum > .02; fb = ~good & (wsum2 > .05)
        col = np.zeros((len(v), 3), np.float32); col[good] = acc[good] / wsum[good][:, None]; col[fb] = acc2[fb] / wsum2[fb][:, None]
        good = good | fb
        dst = ~good
        if dst.any():
            src = good if good.any() else None
            if src is None:   # nothing of this part is drawn where we put it: borrow from the same kind of part
                same = [m for m in names if G[m]['sub'][0] == sub[0] and m != n and 'col' in G[m]]
                if same: col[:] = np.median(np.concatenate([G[m]['col'] for m in same]), 0)
            else:
                key = np.hstack([v, nr * .1]); tr = cKDTree(key[src]); _, ix = tr.query(key[dst]); col[dst] = col[src][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        if dbg: print('%-7s painted from art %.1f%% (fallback %.1f%%)' % (n, 100 * good.mean(), 100 * fb.mean()), round(time.time() - t, 1), flush=True)
def silhouettes(G, path=None):
    rgb, fg, bg, C = V.sheet(); allv = np.concatenate([g['v'] for g in G.values()]); out = {}; vis = rgb.copy()
    for vn, d, fn, prio, reg in [x for x in VIEWS if x[0] != 'sideM']:
        u, v, dep = fn(allv); zb = zbuf(u, v, dep, fg.shape, 2); m = ndi.binary_closing(zb > -1e8, iterations=1)
        ref = np.zeros_like(fg); ref[reg[1]:reg[3], reg[0]:reg[2]] = fg[reg[1]:reg[3], reg[0]:reg[2]]
        mm = np.zeros_like(m); mm[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; m = mm
        out[vn] = round(float((m & ref).sum() / (m | ref).sum()), 3)
        edge = m & ~ndi.binary_erosion(m, iterations=1); vis[edge] = (0, 255, 255)
        a = ref & ~m; b = m & ~ref
        vis[a] = (vis[a] * .4 + np.array([255, 0, 0]) * .6).astype(np.uint8); vis[b] = (vis[b] * .4 + np.array([0, 0, 255]) * .6).astype(np.uint8)
    if path: cv2.imwrite(path, cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    return out
def views_img(G, path):
    """the painted sculpt drawn at the sheet's four views, same scale, beside the sheet"""
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g['col'] for g in G.values()])
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (227, 184, 140)
    for vn, d, fn, prio, reg in [x for x in VIEWS if x[0] != 'sideM']:
        u, v, dep = fn(allv); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= 0) & (ui < rgb.shape[1]) & (vi >= 0) & (vi < rgb.shape[0])
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    # three-quarter: splat at yaw .62 centred on the sheet's 3/4 view
    im, _ = R.splat(allv, allc, .62, ppu=V.SF, size=(470, 700), center=(0, .95), bg=(227, 184, 140), k=2)
    canvas[0:470, 763:1463] = im
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    print('silhouette IoU', silhouettes(G, ME + 'out/sil.png'))
    paint(G); views_img(G, ME + 'out/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'sub', 'col')})
