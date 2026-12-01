# Bake the painted dense gear sculpts onto the game meshes with ONE shared atlas for the whole group (nearest filtering in the game).
# Sword: blade, grip, pommel ring and gem use their exact faceted meshes; the guard is its sculpt cut down. Compass: exact case, lid, needle.
# Atlas alpha = glow mask (255 = none, 55 = full): the blade's green edge and the compass needle.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
D = V.D; RES = int(os.environ.get('GEAR_RES', 1024))
PIECES = [('blade', 'sword'), ('guard', 'sword'), ('grip', 'sword'), ('ring', 'sword'), ('gem', 'sword'), ('case', 'case'), ('lid', 'lid'), ('needle', 'needle')]
DENS = {'blade': 1.15, 'guard': 1.25, 'grip': 1.1, 'ring': 1.3, 'gem': 1.4, 'case': 1.0, 'lid': 1.0, 'needle': 1.3}
GROUPS = ['sword', 'case', 'lid', 'needle']
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time()
    Bs = np.load(D + 'out/blade.npz'); Bp = np.load(D + 'out/blade_painted.npz'); Cs = np.load(D + 'out/compass.npz'); Cp = np.load(D + 'out/compass_painted.npz')
    cinfo = json.load(open(D + 'out/compass.json')); hinge = cinfo['hinge']
    low = {}; dense = {}; atlas = xatlas.Atlas(); dense_tot = {'sword': 0, 'compass': 0}
    for n, g in PIECES:
        if g == 'sword':
            v2 = Bs[n + '_lv'].astype(np.float32); f2 = Bs[n + '_lf'].astype(np.uint32)
            glow = (Bs['blade_glow'] > 0).astype(np.float32) if n == 'blade' else np.zeros(len(Bp[n + '_v']), np.float32)
            dense[n] = (Bp[n + '_v'], Bp[n + '_n'], Bp[n + '_col'], glow); dense_tot['sword'] += len(Bs[n + '_f'])
        else:
            v2 = Cs[n + '_lv'].astype(np.float32); f2 = Cs[n + '_lf'].astype(np.uint32)
            pid = np.array(cinfo['pids'])[Cs[n + '_pid']]; glow = np.isin(pid, ['needle', 'ngem']).astype(np.float32)
            glow[pid == 'ngem'] = .8
            dense[n] = (Cp[n + '_v'], Cp[n + '_n'], Cp[n + '_col'], glow); dense_tot['compass'] += len(Cs[n + '_f'])
        low[n] = (v2, f2); atlas.add_mesh(v2 * DENS[n], f2)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); AW, AH = atlas.width, atlas.height
    print('atlas', AW, AH, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    img = np.zeros((AH, AW, 3), np.float32); glw = np.zeros((AH, AW), np.float32); filled = np.zeros((AH, AW), bool)
    groups = {}; per = {}
    for i, (n, g) in enumerate(PIECES):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv, dn, dc, dg = dense[n]; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        score = dist - .004 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        if n == 'guard':
            # the cut-down guard is a relief of the sculpt: on its front and back faces take the colour of the sculpt surface straight
            # in front of / behind the texel (the outermost dense point along z), so the drawn detail lands where the drawing put it
            for sgn in (1, -1):
                sel = fn[tix][:, 2] * sgn > .45
                if not sel.any(): continue
                ds = np.nonzero(dn[:, 2] * sgn > .15)[0]; t2 = cKDTree(dv[ds, :2]); _, j2 = t2.query(pts[sel, :2], k=6)
                zz = dv[ds][j2][..., 2] * sgn; pick = ds[j2[np.arange(len(j2)), np.argmax(zz, 1)]]; best[sel] = pick
        img[tex[:, 0], tex[:, 1]] = dc[best].astype(np.float32); glw[tex[:, 0], tex[:, 1]] = dg[best]; filled[tex[:, 0], tex[:, 1]] = True
        groups.setdefault(g, []).append((Pp, UV, F)); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glw); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sg = np.roll(np.roll(glw, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1)
            acc += s * sm[..., None]; ag += sg * sm; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; glw[new] = ag[new] / cnt[new]; filled |= new
    rgba = np.dstack([np.clip(img, 0, 255), 255 - 200 * np.clip(glw, 0, 1)]).astype(np.uint8)
    bgra = cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA)
    cv2.imwrite(D + 'out/gear_atlas.png', bgra)
    ok, webp = cv2.imencode('.webp', bgra, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('GEAR_Q', 90))])
    # mesh blob: 'GRMB', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit, relative to the group's pivot), uv uint16, idx uint16
    piv = {'sword': [0., 0., 0.], 'case': [0., 0., 0.], 'lid': [0., float(hinge[1]), float(hinge[2])], 'needle': [float(x) for x in cinfo['needle']]}
    blob = [b'GRMB', struct.pack('<I', len(GROUPS))]
    for gname in GROUPS:
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in groups[gname]: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps) - np.array(piv[gname], np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs); assert len(Pp) < 65536
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
    blob = b''.join(blob)
    gt = {g: int(sum(len(F) for _, _, F in groups[g])) for g in GROUPS}
    rj = {'pivots': piv, 'groupTris': gt, 'sword': gt['sword'], 'compass': gt['case'] + gt['lid'] + gt['needle']}
    tj = {'gear_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'gear_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'gear_rig': json.dumps(rj)}
    json.dump(tj, open(D + 'gear.tex.json', 'w'))
    sz = os.path.getsize(D + 'gear.tex.json')
    json.dump({'game_tris': rj, 'dense_tris': dense_tot, 'per_piece': per, 'atlas': [AW, AH], 'webp_kb': len(webp) / 1024, 'mesh_kb': len(blob) / 1024, 'texjson_kb': sz / 1024},
              open(D + 'out/bake.json', 'w'), indent=1)
    print('game triangles', gt, '| atlas', AW, AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, '| tex.json KB', sz // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
