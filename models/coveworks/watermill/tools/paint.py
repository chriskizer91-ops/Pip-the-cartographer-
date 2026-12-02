# Paint the dense watermill from the four drawings: every dense vertex is projected into each drawing that faces it (depth-tested against
# the game shapes), the drawings are blended by |n.d|^4, and each part only takes colours that can belong to it (roof tiles and wood take
# the warm oranges and browns, plaster the creams, stone the greys and pinks, plants the greens and pinks, glass the lit yellow...): its
# own colours are spread outward from where the drawing shows them, so a part seen side-on never picks up the background or a
# neighbour's colour. Hidden sides: the roof's left slope takes the right slope's tiles (same distance from the ridge), the left wall the
# right wall's plaster and quoins; anything else no drawing shows is filled from the nearest painted vertex of the same part.
# The rooster vane is a flat cut-out: both its faces take the front drawing's rooster and arrow directly.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, ivy as I
ME = V.ME; WEXP = 4
CAMS = json.load(open(ME + 'out/cams.json')); RIG = json.load(open(ME + 'out/rig.json')); OFF = np.array(RIG['off'], np.float32)
from shapes import P as SPW
NOQ = ('balcony', 'xbraces', 'vanepost', 'saddle')        # the three-quarter drawing's balcony does not line up: front and side only
PRIO = {'front': 1.0, 'side': 1.0, 'back': .9, 'q': .6}
def pixel_classes(rgb, fg):
    H, S, Vv = V.hsv(rgb); C = {}
    r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    C['water'] = fg & (((H > 180) & (H < 235) & (S > .25)) | ((S < .14) & (Vv > .88) & (b > r - 6)))
    C['leaf'] = fg & (H > 65) & (H < 170) & (S > .3)
    C['flower'] = fg & ((H > 300) | (H < 10)) & (S > .2) & (Vv > .55) & (r > g + 40) & (b > g + 5)
    C['glass'] = fg & (H > 36) & (H < 66) & (S > .4) & (Vv > .82)
    other = C['water'] | C['leaf'] | C['flower'] | C['glass']
    C['warm'] = fg & ((H < 45) | (H > 345)) & (S >= .45) & (Vv > .22) & ~other
    C['pale'] = fg & (((H >= 20) & (H <= 52)) | (S < .12)) & (S < .52) & (Vv >= .7) & ~other
    C['stone'] = fg & ((H < 45) | (H > 290) | (S < .15)) & (S < .55) & (Vv > .22) & (Vv < .86) & ~other
    C['dark'] = fg & (Vv < .3) & ~other
    C['iron'] = fg & (S < .38) & (Vv < .58) & ~other
    return C
ALLOW = {'plaster': ('pale',), 'stone': ('stone', 'pale', 'dark', 'iron'), 'chimney': ('pale', 'stone'), 'roof': ('warm', 'dark'),
         'wood': ('warm', 'dark', 'iron'), 'paddle': ('warm', 'dark'), 'wheelrim': ('warm', 'dark', 'iron', 'stone'), 'iron': ('iron', 'dark', 'stone'),
         'glass': ('glass', 'warm'), 'door': ('warm', 'dark', 'iron', 'glass'), 'plant': ('leaf', 'flower', 'dark'), 'water': ('water',), 'gold': ('warm', 'glass', 'dark'), 'dark': ('dark',)}
FIXED = {'doorway': (38, 24, 18), 'chimneyhole': (40, 30, 28)}
def zbuffer(L, proj, shape):
    """exact depth of the game shapes per picture pixel (max depth = nearest), water excluded"""
    H, W = shape; zb = np.full((H, W), -1e9, np.float32)
    for n in L['names']:
        if L['meta'][n]['piece'] == 'water': continue
        v = L[n + '_v']; f = L[n + '_f']; u, vv, d = proj(v)
        for t in f:
            A = np.array((u[t[0]], vv[t[0]])); B = np.array((u[t[1]], vv[t[1]])); C = np.array((u[t[2]], vv[t[2]]))
            x0 = max(int(np.floor(min(A[0], B[0], C[0]))), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]))), W - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]))), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]))), H - 1)
            if x1 < x0 or y1 < y0: continue
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            l0 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            m = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
            if not m.any(): continue
            dd = l0 * d[t[0]] + l1 * d[t[1]] + l2 * d[t[2]]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], dd[m])
    return zb
def sample(img, u, v):
    H, W = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, W - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); l = np.load(ME + 'out/low.npz'); meta = RIG['meta']
    L = {'names': list(meta), 'meta': meta}
    for n in meta: L[n + '_v'] = l[n + '_v']; L[n + '_f'] = l[n + '_f']
    G = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], p=d[n + '_p'], kind=meta[n]['kind'], piece=meta[n]['piece']) for n in meta}
    return L, G
def paint(L, G):
    t = time.time(); rgb, fg, bg = V.sheet(); C = pixel_classes(rgb, fg); inner = ndi.binary_erosion(fg, iterations=1)
    regm = {k: V.region(np.ones_like(fg), r) for k, r in V.REG.items()}
    imgs = {}; okm = {}
    for kind, al in ALLOW.items():
        m = np.zeros_like(fg)
        for a in al: m |= C[a]
        okm[kind] = m & inner
        if kind not in ('water', 'plant'): okm[kind] &= ~ndi.binary_dilation(C['water'], iterations=3)     # never the splash's grey foam
        imgs[kind] = V.bleed(rgb, okm[kind], 0)
        if kind == 'plaster':
            # the drawn plaster has darker grain specks: close small gaps so they count as wall; windows, boxes, ivy and roof edges stay out
            # and are filled by inpainting from the surrounding wall (no blotches)
            big = ndi.binary_opening(~m & fg, iterations=2)
            okm[kind] = ndi.binary_closing(m, iterations=2) & ~ndi.binary_dilation(big, iterations=1) & inner
            near = ndi.binary_dilation(fg, iterations=12) & ~okm[kind]
            imgs[kind] = cv2.inpaint(rgb, near.astype(np.uint8), 5, cv2.INPAINT_TELEA)
    print('kind images', round(time.time() - t, 1), flush=True)
    views = {}
    for k in V.ORDER:
        c = CAMS[k]; P = V.make_proj(c); views[k] = (P, zbuffer(L, P, fg.shape)); print('zbuffer', k, round(time.time() - t, 1), flush=True)
    # small drawn features (each window, the door) rarely sit exactly where the whole-drawing camera puts them: each is painted
    # through a small 2D shift + scale that lines its glass (or door) up with the drawn one
    from shapes import WINDOWS
    WV = {'front': 'front', 'side': 'side', 'back': 'back'}; ALIGN = {}
    for wn, (wall, gl, sh_, fb) in WINDOWS.items():
        k = wall; P, zb = views[k]; gv = G[wn + '_glass']['v']; u, vv, _ = P(gv)
        cu, cv = u.mean(), vv.mean(); hw, hh = (u.max() - u.min()) / 2, (vv.max() - vv.min()) / 2
        x0, x1, y0, y1 = int(cu - hw - 25), int(cu + hw + 25), int(cv - hh - 25), int(cv + hh + 25)
        m = ndi.binary_opening(C['glass'][y0:y1, x0:x1], iterations=1)
        if m.sum() < 20: continue
        ys, xs = np.nonzero(m)
        du, dv = x0 + (xs.min() + xs.max()) / 2, y0 + (ys.min() + ys.max()) / 2; su = (xs.max() - xs.min() + 1) / max(2 * hw, 1); sv = (ys.max() - ys.min() + 1) / max(2 * hh, 1)
        su = float(np.clip(su, .85, 1.2)); sv = float(np.clip(sv, .85, 1.2))
        ALIGN[(wn, k)] = (cu, cv, du, dv, su, sv); print('window', wn, k, 'shift %.1f %.1f px scale %.2f %.2f' % (du - cu, dv - cv, su, sv))
    def aligned(n, k, u, vv):
        a = ALIGN.get((n.split('_')[0], k)) if '_' in n else None
        if a is None: return u, vv
        cu, cv, du, dv, su, sv = a; return du + (u - cu) * su, dv + (vv - cv) * sv
    for n, g in G.items():
        kind = g['kind']; vtx = g['v']; nr = g['n']; N = len(vtx)
        col = np.zeros((N, 3), np.float32); src = np.full(N, 9, np.uint8); good = np.zeros(N, bool)
        if n in FIXED: col[:] = FIXED[n]; g['col'] = col.astype(np.uint8); g['src'] = np.full(N, 4, np.uint8); continue
        if kind == 'gold':     # the vane plate: straight from the front drawing's rooster
            u, vv = I.vane_pix(vtx + OFF); col = sample(imgs['gold'], u, vv).astype(np.float32); g['col'] = col.astype(np.uint8); g['src'] = np.zeros(N, np.uint8); continue
        acc = np.zeros((N, 3), np.float32); ws = np.zeros(N, np.float32); img = imgs[kind]; ok = okm[kind]
        if n == 'door': img = imgs['door']; ok = okm['door']        # the door's own lit panes
        for vi, k in enumerate(V.ORDER):
            if kind == 'water' and k == 'q': continue
            P, zb = views[k]; u, vv, d = P(vtx); nd = np.clip(nr @ P.D, 0, 1)
            if g['piece'] == 'wheel' and k in ('front', 'back'):
                # the drawn wheel edge: dark inner side, inner iron band, paddles, outer iron band; our rims carry the bands
                xb = vtx[:, 0] + OFF[0]; X0, X1 = SPW['wheelX0'], SPW['wheelX1']
                xr = np.interp(xb, [X0, X0 + .38, X1 - .38, X1], [4.04, 4.4, 5.24, 5.74]); vm = vtx.copy(); vm[:, 0] = xr - OFF[0]; u, vv, _ = P(vm)
            if kind == 'water': nd = np.abs(nr @ P.D)
            inreg = sample(regm[k], u, vv)
            vis = inreg & (nd > .05)
            if kind != 'water': vis &= d >= sample(zb, u, vv) - .045
            if n == 'walls' and k in ('side', 'q', 'front'):     # the wall behind the wheel: the drawn wheel never lines up exactly, keep it out
                q = vtx + OFF; vis &= ~((q[:, 0] > 2.8) & ((q[:, 2] - SPW['wheelZ']) ** 2 + (q[:, 1] - SPW['wheelY']) ** 2 < (SPW['wheelR'] + .25) ** 2))
            ua, va = aligned(n, k, u, vv); c = sample(img, ua, va).astype(np.float32); here = sample(ok, ua, va)
            if n in NOQ and k == 'q': continue
            w = nd ** WEXP * PRIO[k] * vis * np.where(here, 1., 0. if kind in ('plaster', 'stone') else .04)
            acc += c * w[:, None]; ws += w
            src = np.where((w > .03) & (src == 9), vi, src)
        good = ws > .02; col[good] = acc[good] / ws[good][:, None]
        g['col'] = col; g['good'] = good; g['src'] = np.where(good, src, 9).astype(np.uint8)
    print('projected', round(time.time() - t, 1), flush=True)
    # ---- surfaces no drawing shows truthfully: roof undersides (dark timber), the saddle under the balcony (roof tiles), Pip's balcony floor (planks)
    for n, g in G.items():
        if 'good' not in g: continue
        q = g['v'] + OFF; nr = g['n']
        if g['kind'] == 'roof':
            und = nr[:, 1] < -.3; g['col'][und] = swatch(rgb, 'wood', q[und], nr[und]) * .55; g['good'] |= und; g['src'][und] = 6
        if n == 'saddle':
            sel = nr[:, 1] > -.3; g['col'][sel] = swatch(rgb, 'roof', q[sel], nr[sel]); g['good'] |= sel; g['src'][sel] = 6
        if n in ('balcony', 'xbraces'):      # clean timber from the drawn deck beam, a little darker on the sides than on top
            sh = np.where(nr[:, 1] > .9, 1.0, .9)[:, None]; g['col'][:] = swatch(rgb, 'wood', q, nr) * sh; g['good'][:] = True; g['src'][:] = 6
        if g['kind'] == 'plaster':
            # clean cream: the drawn plaster tiled over the walls; the tan corner quoins come from the drawings (projected) near the corners
            ax = np.abs(nr); x0, x1, wz = SPW['wx0'], SPW['wx1'], SPW['wz']
            corner = ((ax[:, 2] > .9) & ((np.abs(q[:, 0] - x0) < .85) | (np.abs(q[:, 0] - x1) < .85))) | ((ax[:, 0] > .9) & (np.abs(q[:, 2]) > wz - .85))
            corner &= (q[:, 1] > SPW['plinth']) & (n == 'walls')
            keep = corner & g['good']; g['col'][~keep] = swatch(rgb, 'plaster', q[~keep], nr[~keep]); g['good'][:] = True; g['src'][~keep] = 6
            # the tan corner quoins: the back drawing's left corner column (alternating long and short blocks, with their outlines),
            # laid up every corner of the house by height and distance from the corner
            if n == 'walls':
                dx = np.minimum(np.abs(q[:, 0] - x0), np.abs(q[:, 0] - x1)); dz = wz - np.abs(q[:, 2])
                d = np.where(ax[:, 2] > .9, dx, dz); qs = ((ax[:, 2] > .9) | (ax[:, 0] > .9)) & (d < .88) & (q[:, 1] > .95) & (q[:, 1] < 5.25)
                uq = np.clip(np.round(262 + d[qs] * 46), 262, 302).astype(int); vq = np.clip(np.round(975 - q[qs, 1] * 46), 735, 932).astype(int)
                c = rgb[vq, uq].astype(np.float32); H_, S_, V_ = V.hsv(c[None].astype(np.uint8)); quo = (S_[0] > .3) | (V_[0] < .9)
                idx = np.nonzero(qs)[0][quo]; g['col'][idx] = c[quo]
    # ---- hidden sides from their painted twins
    def twin(dst_n, sel, key_dst, src_n, src_sel, key_src):
        gd = G[dst_n]; gs = G[src_n]; ok = src_sel & gs['good']
        if not ok.any() or not sel.any(): return
        tr = cKDTree(key_src[ok]); _, ix = tr.query(key_dst[sel]); gd['col'][sel] = gs['col'][ok][ix]; gd['good'] = gd['good'] | sel; gd['src'][sel] = 5
    from shapes import P as SP
    g = G['roof']; v = g['v'] + OFF; nr = g['n']; top = nr[:, 1] > .3
    left = top & (nr[:, 0] < -.2); right = top & (nr[:, 0] > .2)
    tL = np.stack([v[:, 0] / SP['rxL'] * 3, v[:, 2]], 1); tR = np.stack([v[:, 0] / SP['rxR'] * 3, v[:, 2]], 1)
    twin('roof', left & ~(g['good'] & (g['src'] < 4)), tL, 'roof', right, tR)
    # the left wall (no drawing shows it): plaster tiled from the back wall, with the back drawing's corner quoins up both corners
    g = G['walls']; v = g['v'] + OFF; nr = g['n']; lw = (nr[:, 0] < -.9) & ~(g['good'] & (g['src'] < 4))
    g['col'][lw] = swatch(rgb, 'plaster', v[lw], nr[lw]); g['good'] |= lw; g['src'][lw] = 6
    qz = lw & (np.abs(v[:, 2]) > SPW['wz'] - .84) & (v[:, 1] > SPW['plinth'])
    uq = 262 + np.clip((SPW['wz'] - np.abs(v[qz, 2])) * 46, 0, 37); vq = 975 - np.mod(v[qz, 1] * 46 - 40, 200) - 40
    g['col'][qz] = rgb[np.round(vq).astype(int), np.round(uq).astype(int)].astype(np.float32)
    # ---- everything else no drawing shows: small gaps (behind posts, under sills) from the nearest painted vertex of the same part;
    # larger hidden areas (the left wall, the porch's end wall, hidden sides of the plinth and piers) tiled from a clean patch of the
    # same material in the drawings, laid out in the face's own plane at the drawing's scale (no streaks)
    for n, g in G.items():
        if 'good' not in g: continue
        dst = ~g['good']; kind = g['kind']
        if dst.any() and g['good'].any():
            key = np.hstack([g['v'], g['n'] * .4]); tr = cKDTree(key[g['good']]); dd, ix = tr.query(key[dst]); g['col'][dst] = g['col'][g['good']][ix]
            if kind in SWATCH:
                far = np.zeros(len(dst), bool); far[np.nonzero(dst)[0][dd > .3]] = True
                if far.any(): g['col'][far] = swatch(rgb, kind, g['v'][far] + OFF, g['n'][far]); g['src'][far] = 6
        elif dst.any():
            g['col'][:] = swatch(rgb, kind, g['v'] + OFF, g['n']) if kind in SWATCH else (150, 110, 80)
        if n == 'walls':     # the wall behind the wheel is in the wheel's shadow in the side drawing
            q = g['v'] + OFF; sh = (q[:, 0] > 2.8) & ((q[:, 2] - SPW['wheelZ']) ** 2 + (q[:, 1] - SPW['wheelY']) ** 2 < (SPW['wheelR'] - .1) ** 2) & ~g['good']
            g['col'][sh] = swatch(rgb, 'plaster', q[sh], g['n'][sh]) * .92
        g['col'] = np.clip(g['col'], 0, 255).astype(np.uint8)
        print('%-14s %-8s painted from the art %5.1f%%' % (n, g['kind'], 100 * g['good'].mean()))
    print('paint done', round(time.time() - t, 1), flush=True)
SWATCH = {'plaster': (305, 752, 515, 800), 'stone': (270, 938, 540, 972), 'chimney': (488, 78, 534, 200), 'roof': (1000, 120, 1300, 190),
          'wood': (340, 414, 520, 431)}
def swatch(rgb, kind, p, nr):
    """tile a clean drawn patch of this material over points p (build frame) in their face's plane, mirrored at the patch edges"""
    x0, y0, x1, y1 = SWATCH[kind]; W = x1 - x0; H = y1 - y0; ax = np.abs(nr).argmax(1)
    a = np.where(ax == 0, p[:, 2], p[:, 0]); b = np.where(ax == 1, p[:, 2], p[:, 1])
    def mir(t, L): t = np.mod(t, 2 * L); return np.where(t < L, t, 2 * L - 1 - t)
    uu = x0 + mir(np.round(a * 46).astype(int), W); vv = y0 + mir(np.round(-b * 46).astype(int), H)
    return rgb[vv, uu].astype(np.float32)
def views_img(G, path, key='col'):
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (225, 179, 139)
    allv = np.concatenate([g['v'] for g in G.values() if g['piece'] != 'water']); allc = np.concatenate([g[key] for g in G.values() if g['piece'] != 'water'])
    for k in V.ORDER:
        P = V.make_proj(CAMS[k]); u, v, d = P(allv); o = np.argsort(d); x0, y0, x1, y1 = V.REG[k]
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= x0) & (ui < x1) & (vi >= y0) & (vi < y1)
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    L, G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()), flush=True)
    paint(L, G); views_img(G, ME + 'dbg/dense_views.png')
    if '--src' in sys.argv:
        pal = np.array([(255, 60, 60), (60, 200, 60), (60, 60, 255), (240, 200, 0), (0, 0, 0), (0, 220, 220), (0, 0, 0), (0, 0, 0), (0, 0, 0), (255, 0, 255)], np.uint8)
        for g in G.values(): g['srcc'] = pal[g['src']]
        views_img(G, ME + 'dbg/dense_src.png', 'srcc')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'p')})
