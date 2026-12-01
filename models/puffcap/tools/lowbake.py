# Cut the painted puffcap sculpt down to the game model and bake its colour into one atlas (nearest filtering in game).
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import pv as V
RES = int(os.environ.get('PUFF_RES', 1024))
TARGET = {'cap': 640, 'body': 400, 'armL': 64, 'armR': 64, 'footL': 56, 'footR': 56}
DENS = {'body': 1.25, 'cap': .95}   # texel density (the face is on the body)
# joint pivots: body at the hips, cap where it sits on the head, arms at the shoulders, feet at the ankles
PIV = {'body': (0, .2, 0), 'cap': (0, .86, -.04), 'armL': (.31, .58, -.05), 'armR': (-.31, .58, -.05), 'footL': (.15, .2, 0), 'footR': (-.15, .2, 0)}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); D = np.load(V.D + 'out/dense_painted.npz')
    low = {}; atlas = xatlas.Atlas(); dense_tot = 0
    for n in TARGET:
        v = D[n + '_v']; f = D[n + '_f']; dense_tot += len(f)
        vj = v + np.random.default_rng(5).normal(0, 1.5e-4, v.shape).astype(np.float32)
        v2, f2 = fast_simplification.simplify(vj, f, target_count=TARGET[n], agg=7)
        m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
        v2 = np.asarray(m.vertices, np.float32); f2 = np.asarray(m.faces, np.uint32)
        low[n] = (v2, f2); atlas.add_mesh(v2 * DENS.get(n, 1.0), f2)
        print(n, 'dense', len(f), '-> game', len(f2), flush=True)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 3; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); print('atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool)
    parts = []; total = 0
    for i, n in enumerate(TARGET):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; P = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = D[n + '_v']; dn = D[n + '_n']; dc = D[n + '_col']; tree = cKDTree(dv); fn = fnormals(P, F)
        px = UV * np.array([AW, AH], np.float32)
        pts = []; tix = []; tex = []
        for ti, (a, b, c) in enumerate(F):
            A, Bp, C = px[a], px[b], px[c]
            x0 = max(int(np.floor(min(A[0], Bp[0], C[0]) - 1)), 0); x1 = min(int(np.ceil(max(A[0], Bp[0], C[0]) + 1)), AW - 1)
            y0 = max(int(np.floor(min(A[1], Bp[1], C[1]) - 1)), 0); y1 = min(int(np.ceil(max(A[1], Bp[1], C[1]) + 1)), AH - 1)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (Bp[1] - C[1]) * (A[0] - C[0]) + (C[0] - Bp[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            l0 = ((Bp[1] - C[1]) * (xs - C[0]) + (C[0] - Bp[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            e = -.6 / max(1., np.sqrt(abs(den)))
            m = (l0 >= e) & (l1 >= e) & (l2 >= e)
            if not m.any(): continue
            w = np.clip(np.stack([l0[m], l1[m], l2[m]], 1), 0, 1); w /= w.sum(1, keepdims=True)
            pts.append(w @ np.stack([P[a], P[b], P[c]])); tix.append(np.full(m.sum(), ti)); tex.append(np.stack([ys[m], xs[m]], 1).astype(int))
        pts = np.concatenate(pts).astype(np.float32); tix = np.concatenate(tix); tex = np.concatenate(tex)
        # the game surface sits a little inside or outside the sculpt: look along the face normal for the nearest sculpt surface facing the same way
        dist, ix = tree.query(pts, k=8)
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix])
        best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        img[tex[:, 0], tex[:, 1]] = dc[best]; filled[tex[:, 0], tex[:, 1]] = True
        piv = np.array(PIV[n], np.float32); parts.append((n, P - piv, UV, F)); total += len(F)
    for _ in range(6):
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(V.D + 'out/puffcap_atlas.png', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR))
    ok, webp = cv2.imencode('.webp', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 88])
    # mesh blob: 'PUFB', nparts, then per part: name[8], nv, nt, pos int16 (1/8192 unit, relative to the pivot), uv uint16, idx uint16
    blob = [b'PUFB', struct.pack('<I', len(parts))]
    for n, P, UV, F in parts:
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [n.encode().ljust(8, b'\0'), struct.pack('<II', len(P), len(F)), np.round(P * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    rig = {'pivots': {k: [round(float(x), 4) for x in v] for k, v in PIV.items()}, 'tris': total}
    tj = {'puffcapatlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'puffcapmesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(),
          'puffcaprig': json.dumps(rig)}
    json.dump(tj, open(V.D + 'puffcap.tex.json', 'w'))
    sz = os.path.getsize(V.D + 'puffcap.tex.json')
    json.dump({'game_tris': total, 'dense_tris': dense_tot, 'atlas': [AW, AH], 'webp_kb': len(webp) / 1024, 'mesh_kb': len(blob) / 1024, 'texjson_kb': sz / 1024}, open(V.D + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, 'atlas', AW, AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, 'tex.json KB', sz // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
