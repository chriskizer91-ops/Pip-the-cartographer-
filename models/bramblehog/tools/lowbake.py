# Cut the painted bramblehog sculpt down to the game model and bake its colour into ONE atlas (nearest filtering in the game).
# The two organic hulls (standing coat, ball) are decimated; thorns, leaves, snout, fists and feet use their exact faceted low meshes.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('BH_RES', 1024))
TARGET = {'coat': int(os.environ.get('BH_COAT', 560)), 'ball': int(os.environ.get('BH_BALL', 340))}
DENS = {'snout': 1.3, 'fistL': 1.1, 'fistR': 1.1}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    names = list(rig['parts']); low = {}; atlas = xatlas.Atlas(); order = []
    for n in names:
        if n in TARGET:
            v = D[n + '_v']; f = np.load(ME + 'out/dense.npz')[n + '_f']
            vj = v + np.random.default_rng(5).normal(0, 1.5e-4, v.shape).astype(np.float32)
            v2, f2 = fast_simplification.simplify(vj, f, target_count=TARGET[n], agg=7)
            m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
            v2 = np.asarray(m.vertices, np.float32); f2 = np.asarray(m.faces, np.uint32)
        else:
            v2 = L[n + '_v'].astype(np.float32); f2 = L[n + '_f'].astype(np.uint32)
        if n == 'coat':   # the flat underside is only ever seen edge-on: few texels; the face gets more
            fnn = fnormals(v2, f2); cen = v2[f2].mean(1); down = fnn[:, 1] < -.8
            face = ~down & (fnn[:, 2] > .35) & (cen[:, 1] > .25) & (cen[:, 1] < 1.05)
            for nm2, sel, dn in (('coat', ~down & ~face, 1.0), ('coatface', face, 1.45), ('coatbot', down, .15)):
                ff = f2[sel]; used = np.unique(ff); rm = -np.ones(len(v2), np.int64); rm[used] = np.arange(len(used))
                low[nm2] = (v2[used], rm[ff].astype(np.uint32)); atlas.add_mesh(v2[used] * dn, low[nm2][1]); order.append(nm2)
            continue
        low[n] = (v2, f2); atlas.add_mesh(v2 * DENS.get(n, 1.0), f2); order.append(n)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); print('atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool)
    groups = {}; total = 0; per = {}
    for i, n0 in enumerate(order):
        n = 'coat' if n0 in ('coatbot', 'coatface') else n0; v2, f2 = low[n0]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = D[n + '_v']; dn = D[n + '_n']; dc = D[n + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
        px = UV * np.array([AW, AH], np.float32); pts = []; tix = []; tex = []
        for ti, (a, b, c) in enumerate(F):
            A, B, C = px[a], px[b], px[c]
            x0 = max(int(np.floor(min(A[0], B[0], C[0]) - 1)), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]) + 1)), AW - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]) - 1)), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]) + 1)), AH - 1)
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
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n[:2] in ('th', 'lf') or n[:4] in ('fist', 'foot'):
            # thorns, leaves and the brown blocks: the drawing shows each facet as one flat tone with a little grain; our solids never sit
            # exactly where the drawn ones do, so each facet takes the median of the colours painted onto it, keeping 40% of the grain
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .4 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        g = rig['parts'][n]; groups.setdefault(g, []).append((Pp, UV, F)); total += len(F); per[n0] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(ME + 'out/bramblehog_atlas.png', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR))
    ok, webp = cv2.imencode('.webp', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('BH_Q', 88))])
    # mesh blob: 'BHOG', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit, relative to the group's pivot), uv uint16, idx uint16
    piv = dict(rig['pivots']); blob = [b'BHOG', struct.pack('<I', len(groups))]; order = ['body', 'ball'] + sorted(g for g in groups if g not in ('body', 'ball'))
    for gname in order:
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in groups[gname]: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps) - np.array(piv[gname], np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs)
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    gt = {g: int(sum(len(F) for _, _, F in groups[g])) for g in groups}
    rj = {'pivots': {k: [round(float(x), 4) for x in v] for k, v in piv.items()}, 'parent': rig['parent'], 'tris': total, 'groupTris': gt,
          'ballC': [round(float(x), 4) for x in rig['pivots']['ball']], 'ballR': round(float(json.load(open(ME + 'out/fits.json'))['ball_r']), 4)}
    tj = {'bramblehog_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'bramblehog_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(),
          'bramblehog_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'bramblehog.tex.json', 'w'))
    json.dump({'tris': total, 'groups': gt, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', total, '| atlas webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, '| tex.json KB', os.path.getsize(ME + 'bramblehog.tex.json') // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
