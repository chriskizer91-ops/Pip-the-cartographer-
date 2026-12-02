# Paint the dense block stack from the drawing (K2 sheet, bottom row, first object): the drawing is projected onto the dense vertices
# it can see (depth-tested against all the game shapes), blended by |n.d|^4, from cleaned copies of the sheet, one per material:
# the stone parts read only the drawing's sandstone pixels and the grass caps only its grass pixels (each eroded 2 px off the green
# screen and off the other material, its colours bled outward), so the caps are clean green and the stone clean sandstone even
# where a modelled tuft and a drawn tuft do not line up.
# What the drawing does not show is filled in later stages, only where earlier ones saw nothing: stage 2 = the same block mirrored in
# its own frame (x, z, both: the drawn +x side paints the -x side, the drawn +z side the -z side); stage 3 = the same place on the other
# two blocks (and their mirrors), e.g. block a's +x side, hidden behind block b, from block b's drawn +x side.
# Output: out/dense_painted.npz (v, n, col), dbg/dense_views.png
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
# ---- copies between block frames: functions (p, n) -> (p, n)
def block_map(B, i, j, flip=(1, 1)):
    """the point of block i at the same place (in its own frame, scaled to size) on block j, mirrored in x / z by flip"""
    bi, bj = B[i], B[j]; Ri, Rj = S.rot_y(bi['yaw']), S.rot_y(bj['yaw']); ci, cj = np.array(bi['centre']), np.array(bj['centre'])
    si = np.array([bi['stone_w'] / 2, bi['h'], bi['stone_w'] / 2]); sj = np.array([bj['stone_w'] / 2, bj['h'], bj['stone_w'] / 2]); fl = np.array([flip[0], 1, flip[1]])
    def m(p, n):
        loc = (p.astype(np.float64) - ci) @ Ri / si * fl; nl = n.astype(np.float64) @ Ri * fl
        return (loc * sj @ Rj.T + cj).astype(F32), (nl @ Rj.T).astype(F32)
    return m
def paint(Gd, names, views, src, zb, reg):
    t = time.time(); zbx = ndi.maximum_filter(zb, size=5)
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32)
        acc2 = acc.copy(); ws2 = ws.copy()
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zbx, u, vv) - .04).astype(F32)     # zbx: nearest depth within 2 px (no colour from just past an occluding edge)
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
def main():
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam); B = rig['blocks']
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in names}; low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    print('dense triangles', sum(len(g['f']) for g in Gd.values()))
    rgb, fg, bgm = V.sheet(); reg = V.REG; shape = rgb.shape[:2]; C, _ = V.classes(rgb)
    allv, allf = G.merge([low[n] for n in names]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    src = {}; cache = {}
    for mat in ('stone', 'grass'):
        sel = ndi.binary_erosion(fg & (zb > -1e8), iterations=2) & ndi.binary_erosion(C[mat], iterations=1)
        cache[mat] = bleed_reg(rgb, sel, reg, pad=120); print('  source %-6s %6d px' % (mat, int(sel.sum())))
    for n in names: src[n] = {1: cache[n.split('_')[1]]}
    D = lambda st, prio, mir=None, parts=None: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts)
    views = [D(1, 1.)]
    for k in S.KEYS:
        mine = [k + '_stone', k + '_grass']
        views += [D(2, .9, block_map(B, k, k, (-1, 1)), mine), D(2, .9, block_map(B, k, k, (1, -1)), mine), D(2, .8, block_map(B, k, k, (-1, -1)), mine)]
        for j in S.KEYS:
            if j != k: views += [D(3, .8, block_map(B, k, j, fl), mine) for fl in ((1, 1), (-1, 1), (1, -1), (-1, -1))]
    paint(Gd, names, views, src, zb, reg)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, proj, rgb)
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
