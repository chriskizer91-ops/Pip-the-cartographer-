# Cut the painted sculpt down to the game model and bake its colour into one atlas.
import numpy as np, cv2, sys, os, time, json, base64, struct, io
from scipy.spatial import cKDTree
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R, body_parts as BP
W = V.W; RES = 1024
TARGET = {'head': 2150, 'body': 950, 'tail': 260, 'armL': 64, 'armR': 64, 'elbowL': 150, 'elbowR': 150, 'legL': 48, 'legR': 48, 'kneeL': 250, 'kneeR': 250}
DENS = {'head': 1.3}   # extra texel density
PIV = dict(BP.PIV)
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); D = np.load(W + 'out2/dense_painted.npz'); names = sorted({k.rsplit('_', 1)[0] for k in D.files})
    low = {}; atlas = xatlas.Atlas()
    for n in TARGET:
        v = D[n + '_v']; f = D[n + '_f']
        # a hair of jitter: exactly flat, axis-aligned sculpt regions stall the edge-collapse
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
            e = -.6 / max(1., np.sqrt(abs(den)))   # a little overscan so the gutter between charts is painted too
            m = (l0 >= e) & (l1 >= e) & (l2 >= e)
            if not m.any(): continue
            w = np.clip(np.stack([l0[m], l1[m], l2[m]], 1), 0, 1); w /= w.sum(1, keepdims=True)
            pts.append(w @ np.stack([P[a], P[b], P[c]])); tix.append(np.full(m.sum(), ti)); tex.append(np.stack([ys[m], xs[m]], 1).astype(int))
        pts = np.concatenate(pts).astype(np.float32); tix = np.concatenate(tix); tex = np.concatenate(tex)
        dist, ix = tree.query(pts, k=6)
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix])     # prefer sculpt surface facing the same way (thin ears)
        best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        img[tex[:, 0], tex[:, 1]] = dc[best]; filled[tex[:, 0], tex[:, 1]] = True
        piv = np.array(PIV[n], np.float32); parts.append((n, P - piv, UV, F)); total += len(F)
    # gutter fill
    for _ in range(6):
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(W + 'out2/pip_atlas.png', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR))
    ok, webp = cv2.imencode('.webp', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 90])
    # mesh blob: 'PIPB', nparts, then per part: name[8], nv, nt, pos int16 (1/8192 unit), uv uint16, idx uint16
    blob = [b'PIPB', struct.pack('<I', len(parts))]
    for n, P, UV, F in parts:
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)     # three.js flips images vertically
        blob += [n.encode().ljust(8, b'\0'), struct.pack('<II', len(P), len(F)), np.round(P * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    tj = json.load(open(W + 'tex.json'))
    tj['pipatlas'] = 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode()
    tj['pipmesh'] = 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode()
    import faces as FC
    X, Y, Z = V.HEAD_OFF; RC = FC.RECT
    rig = {'pivots': {k: [round(float(x), 4) for x in v] for k, v in PIV.items()},
           'face': [round((RC[0] - V.H_FRONT_CX) / V.SH + X, 4), round((V.H_V0 - RC[3]) / V.SH, 4), round((RC[2] - RC[0]) / V.SH, 4), round((RC[3] - RC[1]) / V.SH, 4)]}
    tj['piprig'] = json.dumps(rig)
    json.dump(tj, open(W + 'tex.json', 'w'))
    json.dump({'pivots': {k: [round(float(x), 4) for x in v] for k, v in PIV.items()}, 'head_off': list(V.HEAD_OFF), 'tris': total}, open(W + 'out2/pip_rig.json', 'w'))
    print('game triangles (without sword)', total, 'atlas webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
    print('pivots', {k: tuple(round(float(x), 3) for x in v) for k, v in PIV.items()})
if __name__ == '__main__': main()
