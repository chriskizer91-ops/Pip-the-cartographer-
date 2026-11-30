# Paint the dense glimmerwing from the reference art (sheet B): every view is projected onto the vertices it can see (depth-tested),
# blended by |n.d|^4, colour-guarded per kind of part; what no view shows is filled from the nearest painted vertex of the same part.
#  body, shards, feet, antennae: folded front view (main), side view and the side view mirrored for the right side, and the spread
#    view only where the folded wings hide the body in the front view (the spread view is drawn 1.18x bigger; mapped to the same units)
#  wings: front faces from the spread view (their own wing in the art), back faces = the same pattern seen through the wing (no view shows them)
# Also: the eye-spot glow mask per wing vertex (1 = yellow/orange core, .55 = the cream ring) for the "flash" move.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
ME = V.ME; WEXP = 4; F32 = np.float32
RIG = json.load(open(ME + 'out/rig.json')); SUB = RIG['sub']; WF = json.load(open(ME + 'out/wings.json'))
def load():
    d = np.load(ME + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], sub=d[n + '_s'])
    return G
def fold(G, n):
    """vertices and normals of part n in the folded (rest) pose"""
    g = G[n]; grp = RIG['parts'][n]
    if not grp.startswith('w'): return g['v'], g['n']
    Rm = Rot.from_quat(WF[grp]['q']).as_matrix().astype(F32); hg = np.array(RIG['pivots'][grp], F32)
    return (g['v'] - hg) @ Rm.T + np.array(WF[grp]['p'], F32), g['n'] @ Rm.T
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
# view: name, direction it looks FROM, projection, pose ('fold' or 'spread'), priority, sheet region
VIEWS = [('front', np.array([0, 0, 1.], F32), V.front, 'fold', 1.0, V.F_REG),
         ('side', np.array([1., 0, 0], F32), V.side, 'fold', 1.0, V.S_REG),
         ('sideM', np.array([-1., 0, 0], F32), V.sideM, 'fold', .9, V.S_REG),
         ('spread', np.array([0, 0, 1.], F32), V.spread, 'spread', 1.0, V.P_REG)]
def guards(rgb, fg, C):
    Hh, S, Vv = V.hsv(rgb)
    ant = fg & (S > .6) & (Vv > .84) & (Hh > 26) & ~C['wing']
    wingd = ndi.binary_dilation(C['wing'], iterations=2)
    G = {'fur': fg & ~wingd & ~ant & ~C['brown'] | (fg & ~wingd & C['dark']), 'shard': fg & ~wingd & ~ant & ~C['dark'] & ~C['brown'],
         'foot': C['brown'] | (fg & ~wingd & (Hh < 30) & (S > .45) & (Vv < .75)),
         'stalk': fg & ~wingd & (Hh < 34) & (S > .45) & (Vv < .9), 'leaf': fg & ~wingd & ((S > .3) | (Vv > .9)) & ~C['dark'],
         'wingF': C['wing'], 'wingB': C['wing']}
    return G
def paint(G, dbg=True):
    t = time.time(); rgb, fg, bg, C = V.sheet(); GU = guards(rgb, fg, C)
    img_body = V.bleed(rgb, fg & ~ndi.binary_dilation(C['wing'], iterations=1)); img_wing = V.bleed(rgb, C['wing'], 1)
    names = list(G); pose = {'fold': {n: fold(G, n) for n in names}, 'spread': {n: (G[n]['v'], G[n]['n']) for n in names}}
    proj = {}
    for vn, d, fn, ps, prio, reg in VIEWS:
        allv = np.concatenate([pose[ps][n][0] for n in names]); u, v, dep = fn(allv); zb = zbuf(u, v, dep, rgb.shape[:2], 2)
        proj[vn] = zb
    for n in names:
        g = G[n]; sub = SUB[g['sub'][0]]; nv = len(g['v'])
        acc = np.zeros((nv, 3), F32); wsum = np.zeros(nv, F32); acc2 = acc.copy(); wsum2 = wsum.copy(); front_seen = np.zeros(nv, F32)
        glow = np.zeros(nv, F32); gw = np.zeros(nv, F32)
        for vn, d, fn, ps, prio, reg in VIEWS:
            wing = sub in ('wingF', 'wingB')
            if wing and vn != 'spread': continue
            p, nr = pose[ps][n]; u, vv, dep = fn(p)
            rm = (u >= reg[0]) & (u < reg[2]) & (vv >= reg[1]) & (vv < reg[3])
            if sub == 'wingB':      # the back face takes the pattern seen through the wing: no depth test against its own front face
                vis = (dep >= sample(proj[vn], u, vv) - .12) & rm; nd = np.abs(nr @ d)
            else:
                vis = (dep >= sample(proj[vn], u, vv) - .015) & rm; nd = np.clip(nr @ d, 0, 1)
            gd = sample(GU[sub], u, vv) & sample(ndi.binary_dilation(fg, iterations=1) if not wing else C['wing'], u, vv)
            c = sample(img_wing if wing else img_body, u, vv).astype(F32)
            w = nd ** WEXP * prio * vis * gd
            y = g['v'][:, 1]
            if vn in ('side', 'sideM') and sub in ('fur', 'shard'):
                face = (y > .55) & (y < 1.2); w = w * np.where(face, np.clip((.55 - nr[:, 2]) / .35, 0, 1), 1.)   # the face belongs to the front drawing
            if vn == 'front': front_seen = np.maximum(front_seen, (vis * gd).astype(F32) * (nd > .05))
            if vn == 'spread' and not wing: w = w * (1 - front_seen)          # spread view only where the folded front view could not see
            acc += c * w[:, None]; wsum += w
            w2 = nd * prio * vis * gd * (1 - front_seen if (vn == 'spread' and not wing) else 1); acc2 += c * w2[:, None]; wsum2 += w2
            if wing:
                cc = c.astype(np.int32); Rr, Gg, Bb = cc[:, 0], cc[:, 1], cc[:, 2]
                core = (Rr > 200) & (Gg > 105) & (Bb < 140); ring = ~core & ~((Bb > Gg + 18) & (Rr > Gg + 10)) & (Rr > 190) & (Gg > 150)
                m = np.where(core, 1., np.where(ring, .55, 0.)).astype(F32); glow += m * (w + 1e-6); gw += w + 1e-6
        good = wsum > .02; fb = ~good & (wsum2 > .05)
        col = np.zeros((nv, 3), F32); col[good] = acc[good] / wsum[good][:, None]; col[fb] = acc2[fb] / wsum2[fb][:, None]; good = good | fb
        dst = ~good
        if sub in ('fur', 'shard') and dst.any():
            # the back (always under the folded wings in the sheet) borrows the art's own fur: the spread view's belly band (y .15-.57), same x
            x, y = g['v'][dst, 0], g['v'][dst, 1]; yb = .15 + np.mod(y * .97, .42)
            u, vv = V.P_CX + x * V.SP * .92, V.P_G - yb * V.SP; c = sample(img_body, u, vv).astype(F32); ok = sample(GU['shard'], u, vv)
            idx = np.nonzero(dst)[0][ok]; col[idx] = c[ok]; good[idx] = True; dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .1]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
        elif not good.any():
            same = [m for m in names if G[m]['sub'][0] == g['sub'][0] and 'col' in G[m]]
            if same: col[:] = np.median(np.concatenate([G[m]['col'] for m in same]), 0)
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        gl = np.where(gw > 0, glow / np.maximum(gw, 1e-9), 0).astype(F32)
        if sub in ('wingF', 'wingB') and (~good).any() and good.any():
            tr = cKDTree(g['v'][good]); _, ix = tr.query(g['v'][~good]); gl[~good] = gl[good][ix]
        g['glow'] = gl
        if dbg: print('%-7s painted from art %.1f%% (fallback %.1f%%)' % (n, 100 * good.mean(), 100 * fb.mean()), round(time.time() - t, 1), flush=True)
def silhouettes(G, path=None):
    """outline overlap of the dense sculpt with the art in the three views (folded in front/side, spread in the spread view)"""
    rgb, fg, bg, C = V.sheet(); out = {}; vis = rgb.copy()
    for vn, d, fn, ps, prio, reg in [x for x in VIEWS if x[0] != 'sideM']:
        allv = np.concatenate([fold(G, n)[0] if ps == 'fold' else G[n]['v'] for n in G]); u, v, dep = fn(allv)
        zb = zbuf(u, v, dep, fg.shape, 2); m = ndi.binary_closing(zb > -1e8, iterations=1); m = V.region(m, reg); ref = V.region(fg, reg)
        out[vn] = round(float((m & ref).sum() / (m | ref).sum()), 3)
        edge = m & ~ndi.binary_erosion(m, iterations=1); vis[edge] = (0, 255, 255)
        a = ref & ~m; b = m & ~ref
        vis[a] = (vis[a] * .4 + np.array([255, 0, 0]) * .6).astype(np.uint8); vis[b] = (vis[b] * .4 + np.array([0, 0, 255]) * .6).astype(np.uint8)
    if path: cv2.imwrite(path, cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    return out
def views_img(G, path):
    """the painted sculpt splatted at the sheet's three views, same scale, beside the sheet"""
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (227, 184, 140)
    for vn, d, fn, ps, prio, reg in [x for x in VIEWS if x[0] != 'sideM']:
        allv = np.concatenate([fold(G, n)[0] if ps == 'fold' else G[n]['v'] for n in G]); allc = np.concatenate([G[n]['col'] for n in G])
        u, v, dep = fn(allv); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= reg[0]) & (ui < reg[2]) & (vi >= reg[1]) & (vi < reg[3])
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    print('silhouette IoU', silhouettes(G, ME + 'out/sil.png'))
    paint(G); views_img(G, ME + 'out/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'sub', 'col', 'glow')})
