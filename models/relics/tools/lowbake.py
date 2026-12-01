# Bake the painted dense relics onto their game shapes with ONE shared atlas (nearest filtering in the game).
# The game shapes are the exact faceted solids the dense sculpt was subdivided from. Atlas alpha = glow mask (255 - 200*glow).
# A swatch strip under the atlas holds the lantern's glow-circle colours (read from the third lantern drawing) for the ground ring.
# Mesh groups: lantern -> lbody (brass, rivets, vines), lleaf (ivy leaves, two-sided), lglow (mushroom cap, stem, moss), lglass, lring;
#              shield  -> sbody (everything), moved so its origin is the centre of the arm loop.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('RL_RES', 1280)); F32 = np.float32
GROUP = {**{'l_' + n: 'lbody' for n in ('finial', 'roof', 'posts', 'base', 'feet', 'handle', 'rivets', 'vines')}, 'l_leaves': 'lleaf',
         'l_cap': 'lglow', 'l_stem': 'lglow', 'l_moss': 'lglow', 'l_glass': 'lglass',
         **{'s_' + n: 'sbody' for n in ('rim', 'woodF', 'woodB', 'thorns', 'flower', 'leaves', 'bulb', 'stem', 'loop', 'tabs', 'strap', 'rivets')}}
DENS = {'l_rivets': .6, 'l_vines': .5, 'l_feet': .7, 's_rivets': .6, 's_tabs': .9, 'l_glass': .9, 'l_moss': .8}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def ground_ring(R, y0):
    """flat faceted glow disc: 12-gon, 3 staggered rings; t = which glow-circle colour (centre -> rim), k = brightness (fades to 0 at the rim)"""
    N = 12; rs = [0, .42, .74, 1.0]; ks = [1, .9, .5, 0]; ts = [1, 1, 2, 4]
    Vv = [[0, y0, 0]]; K = [ks[0]]; T = [ts[0]]
    for i, r in enumerate(rs[1:], 1):
        a = 2 * np.pi * (np.arange(N) + .5 * (i % 2)) / N
        for aa in a: Vv.append([R * r * np.sin(aa), y0, R * r * np.cos(aa)]); K.append(ks[i]); T.append(ts[i])
    F = [(0, 1 + (k + 1) % N, 1 + k) for k in range(N)]
    for i in range(1, 3):
        a0, b0 = 1 + (i - 1) * N, 1 + i * N
        for k in range(N):
            a, a1 = a0 + k, a0 + (k + 1) % N
            if i % 2 == 1: b, b1 = b0 + k, b0 + (k + 1) % N; F += [(a, b, a1), (a1, b, b1)]
            else: b, bm = b0 + k, b0 + (k - 1) % N; F += [(a, b, a1), (a, bm, b)]
    Vv = np.array(Vv, F32); F = np.array(F, np.int64)
    n = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); F[n[:, 1] < 0] = F[n[:, 1] < 0][:, ::-1]
    return Vv, F, np.array(K, F32), np.array(T)
def main():
    t0 = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    pal = json.load(open(ME + 'out/palettes.json')); org = np.array(rig['shield']['origin'], F32)
    names = list(GROUP); atlas = xatlas.Atlas(); low = {}
    for n in names:
        v, f = L[n + '_v'], L[n + '_f'].astype(np.uint32); low[n] = (v, f); atlas.add_mesh(v * DENS.get(n, 1.), f)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po)
    while max(atlas.width, atlas.height) > RES or atlas.atlas_count > 1:
        po.texels_per_unit = float(atlas.texels_per_unit) * RES / max(atlas.width, atlas.height, RES * 1.01 if atlas.atlas_count > 1 else 0) * .97; po.resolution = 0; atlas.generate(co, po)
    AW, AH0 = atlas.width, atlas.height; SW = 6; AH = AH0 + SW
    print('atlas', AW, AH0, '+', SW, 'swatch rows; charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), 'texels/unit', round(float(atlas.texels_per_unit), 1), flush=True)
    img = np.zeros((AH, AW, 3), F32); glo = np.zeros((AH, AW), F32); filled = np.zeros((AH, AW), bool)
    groups = {}; per = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32) * np.array([1, AH0 / AH], F32)
        dv = D[n + '_v']; dn = D[n + '_n']; dc = D[n + '_col']; dg = D[n + '_glow']; tree = cKDTree(dv); fn = fnormals(Pp, F)
        px = UV * np.array([AW, AH], np.float32); pts = []; tix = []; tex = []
        for ti, (a, b, c) in enumerate(F):
            A, B, C = px[a], px[b], px[c]
            x0 = max(int(np.floor(min(A[0], B[0], C[0]) - 1)), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]) + 1)), AW - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]) - 1)), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]) + 1)), AH0 - 1)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            l0 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            e = -.6 / max(1., np.sqrt(abs(den))); m = (l0 >= e) & (l1 >= e) & (l2 >= e)
            if not m.any(): continue
            w = np.clip(np.stack([l0[m], l1[m], l2[m]], 1), 0, 1); w /= w.sum(1, keepdims=True)
            pts.append(w @ np.stack([Pp[a], Pp[b], Pp[c]])); tix.append(np.full(m.sum(), ti)); tex.append(np.stack([ys[m], xs[m]], 1).astype(int))
        pts = np.concatenate(pts).astype(np.float32); tix = np.concatenate(tix); tex = np.concatenate(tex)
        dist, ix = tree.query(pts, k=6)
        score = dist - .01 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        img[tex[:, 0], tex[:, 1]] = dc[best].astype(np.float32); glo[tex[:, 0], tex[:, 1]] = dg[best]; filled[tex[:, 0], tex[:, 1]] = True
        if n.startswith('s_'): Pp = Pp - org
        groups.setdefault(GROUP[n], []).append((Pp, UV, F)); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glo); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; ag += np.roll(np.roll(glo, dy, 0), dx, 1) * sm; cnt += sm
        new = ~filled & (cnt > 0); new[AH0:] = False; img[new] = acc[new] / cnt[new][:, None]; glo[new] = ag[new] / cnt[new]; filled |= new
    # swatch strip: the glow circle's colours, centre -> rim (glow 1)
    # the ring's light: the glow circle's colours with half the ground colour taken out (what the glow adds), at full brightness
    bgc = np.array(pal['ring_bg'], F32); ring = np.clip(np.array(pal['ring'], F32) - .5 * bgc, 0, 255); ring = ring / ring.max(1, keepdims=True) * 255; sw = []
    for i, c in enumerate(ring):
        x = i * SW; img[AH0:AH, x:x + SW] = c; glo[AH0:AH, x:x + SW] = 1; sw.append([(x + SW / 2) / AW, 1 - (AH0 + SW / 2) / AH])
    rR = pal['ring_size'][0]; yfeet = (V.L_V0 - 666) / V.LS
    rv, rf, rk, rt = ground_ring(rR, yfeet + .004); swuv = np.array(sw, F32); ruv = swuv[rt]; ruv = np.stack([ruv[:, 0], 1 - ruv[:, 1]], 1)
    groups['lring'] = [(rv, ruv.astype(F32), rf)]; per['l_ring'] = len(rf)
    img8 = np.clip(img, 0, 255).astype(np.uint8); a8 = np.clip(255 - 200 * glo, 0, 255).astype(np.uint8)
    rgba = np.dstack([cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), a8])
    cv2.imwrite(ME + 'out/relics_atlas.png', rgba)
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('RL_Q', 86))])
    # mesh blob: 'RLCS', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit), uv uint16, idx uint16 (+ for lring: brightness uint8 per vertex)
    blob = [b'RLCS', struct.pack('<I', len(groups))]; tris = {}
    for gname, lst in groups.items():
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in lst: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps); UV = np.concatenate(UVs); F = np.concatenate(Fs); uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
        if gname == 'lring': blob.append(np.round(rk * 255).astype(np.uint8).tobytes())
        tris[gname] = len(F)
    blob = b''.join(blob)
    rj = {'tris': tris, 'ringRGB': [[int(x) for x in c] for c in ring], 'ringR': round(rR, 4), 'feetY': round(yfeet, 4),
          'shieldOrigin': [round(float(x), 4) for x in org]}
    tj = {'relics_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'relics_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'relics_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'relics.tex.json', 'w'))
    json.dump({'tris': tris, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    lt = sum(v for k, v in tris.items() if k[0] == 'l' and k != 'lring'); st = tris['sbody']
    print('game triangles', tris, '| lantern', lt, '(+ ground ring', tris['lring'], ') shield', st, '| atlas', AW, 'x', AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024,
          '| tex.json KB', os.path.getsize(ME + 'relics.tex.json') // 1024, 'coverage', round(float(filled[:AH0].mean()), 3), round(time.time() - t0, 1))
if __name__ == '__main__': main()
