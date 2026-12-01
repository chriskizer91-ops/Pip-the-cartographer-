# Cut the painted Bramble sculpt down to the game model and bake its colour into ONE atlas (nearest filtering in the game).
# Organic pieces (head, torso, arms, legs, backpack + herbs) are decimated; the hard props use their exact faceted low meshes.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V
D = V.D; RES = int(os.environ.get('BR_RES', 1024))
TARGET = {'head': int(os.environ.get('BR_HEAD', 1200)), 'torso': 600, 'armL': 130, 'armR': 130, 'legL': 150, 'legR': 150, 'pack': int(os.environ.get('BR_PACK', 740))}
DENS = {'head': 1.55, 'specs': 1.3, 'torso': 1.1, 'pocketA': 1.2, 'pocketB': 1.2, 'pouch': 1.2, 'book': 1.3, 'pen': 1.3, 'lglass': 1.2, 'lantern': 1.1}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(D + 'out/dense_painted.npz'); L = np.load(D + 'out/low_exact.npz'); rig = json.load(open(D + 'out/rig.json'))
    names = list(rig['pieces']); low = {}; atlas = xatlas.Atlas(); dense_tot = 0
    for n in names:
        dense_tot += len(Dp[n + '_f'])
        if rig['pieces'][n]['kind'] == 'field':
            v = Dp[n + '_v']; f = Dp[n + '_f']
            vj = v + np.random.default_rng(5).normal(0, 1.5e-4, v.shape).astype(np.float32)
            v2, f2 = fast_simplification.simplify(vj, f, target_count=TARGET[n], agg=7)
            m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
            v2 = np.asarray(m.vertices, np.float32); f2 = np.asarray(m.faces, np.uint32)
        else:
            v2 = L[n + '_v'].astype(np.float32); f2 = L[n + '_f'].astype(np.uint32)
        low[n] = (v2, f2); atlas.add_mesh(v2 * DENS.get(n, 1.0), f2)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); print('atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool)
    groups = {}; total = 0; per = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = Dp[n + '_v']; dn = Dp[n + '_n']; dc = Dp[n + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        dist, ix = tree.query(pts, k=8)
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n.startswith('bkl') or n.startswith('btn') or n in ('bpk', 'peg', 'jstrap'):
            # tiny gold / leather solids: each facet one flat tone (the median painted onto it) with a little of the grain
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        g = rig['pieces'][n]['group']; groups.setdefault(g, []).append((Pp, UV, F)); total += len(F); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(D + 'out/bramble_atlas.png', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR))
    ok, webp = cv2.imencode('.webp', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('BR_Q', 88))])
    # mesh blob: 'BRMB', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit, relative to the group's pivot), uv uint16, idx uint16
    piv = rig['pivots']; order = ['body', 'head', 'armL', 'armR', 'legL', 'legR', 'pack', 'lantern', 'lglass']
    blob = [b'BRMB', struct.pack('<I', len(order))]
    for gname in order:
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in groups[gname]: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps) - np.array(piv[gname], np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs)
        assert len(Pp) < 65536
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    gt = {g: int(sum(len(F) for _, _, F in groups[g])) for g in order}
    rj = {'pivots': {k: [round(float(x), 4) for x in piv[k]] for k in order}, 'parent': rig['parent'], 'tris': total, 'groupTris': gt}
    tj = {'bramble_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'bramble_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(),
          'bramble_rig': json.dumps(rj)}
    json.dump(tj, open(D + 'bramble.tex.json', 'w'))
    sz = os.path.getsize(D + 'bramble.tex.json')
    json.dump({'game_tris': total, 'dense_tris': dense_tot, 'groups': gt, 'per_piece': per, 'atlas': [AW, AH], 'webp_kb': len(webp) / 1024, 'mesh_kb': len(blob) / 1024, 'texjson_kb': sz / 1024},
              open(D + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, '| tex.json KB', sz // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
