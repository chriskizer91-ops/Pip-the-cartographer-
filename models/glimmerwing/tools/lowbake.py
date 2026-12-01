# Cut the painted glimmerwing sculpt down to the game model and bake its colour into ONE atlas (nearest filtering in the game).
# The fur body is decimated; shards, feet, antennae and wings use their exact faceted low meshes.
# Atlas alpha carries the eye-spot glow mask for the "flash" move: alpha = 255 - 200 * glow (so no texel is fully transparent).
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('GW_RES', 1024))
TARGET = {'body': 520}
DENS = {'body': 1.25, 'lfL': 1.3, 'lfR': 1.3}       # extra texel density for the face and the leaflets
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def compact(v, f):
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); return v[used].astype(np.float32), rm[f].astype(np.uint32)
LOWNAME = {'shards': 'shards', 'feet': 'feet'}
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
            v2, f2 = compact(L[n + '_v'], L[n + '_f'])
        low[n] = (v2, f2); atlas.add_mesh(v2 * DENS.get(n, 1.0), f2); order.append(n)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); print('atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); glo = np.zeros((AH, AW), np.float32); filled = np.zeros((AH, AW), bool)
    groups = {}; total = 0; per = {}
    for i, n in enumerate(order):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = D[n + '_v']; dn = D[n + '_n']; dc = D[n + '_col']; dg = D[n + '_glow']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        img[tex[:, 0], tex[:, 1]] = dc[best].astype(np.float32); glo[tex[:, 0], tex[:, 1]] = dg[best]; filled[tex[:, 0], tex[:, 1]] = True
        g = rig['parts'][n]; groups.setdefault(g, []).append((Pp, UV, F)); total += len(F); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glo); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; ag += np.roll(np.roll(glo, dy, 0), dx, 1) * sm; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; glo[new] = ag[new] / cnt[new]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8); a8 = np.clip(255 - 200 * glo, 0, 255).astype(np.uint8)
    rgba = np.dstack([cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), a8])
    cv2.imwrite(ME + 'out/glimmerwing_atlas.png', rgba)
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('GW_Q', 88))])
    # mesh blob: 'GLMW', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit, relative to the group's pivot), uv uint16, idx uint16
    piv = dict(rig['pivots']); blob = [b'GLMW', struct.pack('<I', len(groups))]; gorder = ['body'] + sorted(g for g in groups if g != 'body')
    for gname in gorder:
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in groups[gname]: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps) - np.array(piv[gname], np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs)
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    WF = json.load(open(ME + 'out/wings.json'))
    fold = {k: {'q': [round(float(x), 5) for x in w['q']], 'p': [round(float(x), 4) for x in w['p']], 's': round(float(w['s']), 4)} for k, w in WF.items()}
    rj = {'pivots': {k: [round(float(x), 4) for x in v] for k, v in piv.items()}, 'parent': rig['groups'], 'fold': fold, 'tris': total}
    tj = {'glimmerwing_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'glimmerwing_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(),
          'glimmerwing_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'glimmerwing.tex.json', 'w'))
    json.dump({'tris': total, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', total, per, '| atlas webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, '| tex.json KB', os.path.getsize(ME + 'glimmerwing.tex.json') // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
