# Bake the painted dense flora onto the game shapes with ONE shared atlas (nearest filtering in the game).
# Every texel of every game triangle takes the colour of the nearest dense vertex (normals agreeing) of the same part.
# One mesh per object (trunk and canopy together); a sway weight per vertex (0 = fixed trunk / rock, up to 1 at the canopy top)
# drives the gentle canopy sway in the vertex shader, so each object stays one mesh and one draw call.
# Texel density follows the drawing's own resolution (px per unit) so the pixel grain matches the art, scaled to fit the atlas.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('FL_RES', 1152)); Q = int(os.environ.get('FL_Q', 82)); F32 = np.float32
OBJS = {'oak': ['o_trunk', 'o_canopy'], 'birch': ['b_trunk', 'b_canopy'], 'pine': ['p_trunk', 'p_tiers'], 'boulder': ['m_rock', 'm_small'],
        'rock': ['r_main', 'r_pebble'], 'bush': ['u_body', 'u_pink', 'u_white', 'u_centre']}
SWAY = {'o_canopy', 'b_canopy', 'p_tiers', 'u_body', 'u_pink', 'u_white', 'u_centre'}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t0 = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    names = [n for o in OBJS.values() for n in o]; atlas = xatlas.Atlas(); low = {}
    obj_of = {n: o for o, ns in OBJS.items() for n in ns}
    for n in names:
        v, f = L[n + '_v'], L[n + '_f'].astype(np.uint32); low[n] = (v, f)
        dens = np.sqrt(V.GEO[obj_of[n]][2] / 73.3)          # texel density ~ sqrt of the drawing's px per unit (oak = 1)
        if n in ('u_pink', 'u_white', 'u_centre'): dens *= .55      # flowers are palette coloured: few texels needed
        atlas.add_mesh(v * dens, f)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po)
    while max(atlas.width, atlas.height) > RES or atlas.atlas_count > 1:
        po.texels_per_unit = float(atlas.texels_per_unit) * RES / max(atlas.width, atlas.height, RES * 1.01 if atlas.atlas_count > 1 else 0) * .97; po.resolution = 0; atlas.generate(co, po)
    AW, AH = atlas.width, atlas.height
    print('atlas', AW, AH, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), 'texels/unit (oak)', round(float(atlas.texels_per_unit), 1), flush=True)
    img = np.zeros((AH, AW, 3), F32); filled = np.zeros((AH, AW), bool); groups = {}; per = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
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
        dist, ix = tree.query(pts, k=8)
        score = dist - .02 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        img[tex[:, 0], tex[:, 1]] = dc[best].astype(np.float32); filled[tex[:, 0], tex[:, 1]] = True
        groups.setdefault(obj_of[n], []).append((n, Pp, UV, F)); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8); cv2.imwrite(ME + 'out/flora_atlas.png', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR))
    ok, webp = cv2.imencode('.webp', cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, Q])
    # mesh blob: 'FLRA', ngroups, then per object: name[8], nv, nt, pos int16 (1/4096 unit), uv uint16, idx uint16, sway uint8 per vertex
    blob = [b'FLRA', struct.pack('<I', len(groups))]; tris = {}; info = {}
    for gname, lst in groups.items():
        Ps, UVs, Fs, Ws = [], [], [], []; base = 0
        allP = np.concatenate([p for _, p, _, _ in lst]); H = float(allP[:, 1].max())
        sw = [p for n, p, _, _ in lst if n in SWAY]; y0 = float(min(p[:, 1].min() for p in sw)) if sw else 0.
        if gname == 'bush': y0 = 0.
        for n, Pp, UV, F in lst:
            Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
            Ws.append(np.clip((Pp[:, 1] - y0) / max(H - y0, 1e-3), 0, 1) ** 1.5 if n in SWAY else np.zeros(len(Pp)))
        Pp = np.concatenate(Ps); UV = np.concatenate(UVs); F = np.concatenate(Fs); Wt = np.concatenate(Ws); uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        assert np.abs(Pp).max() < 7.9 and len(Pp) < 65536
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 4096).astype('<i2').tobytes(),
                 np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes(), np.round(Wt * 255).astype(np.uint8).tobytes()]
        tris[gname] = int(len(F)); info[gname] = dict(height=round(H, 3), swayY0=round(y0, 3))
    blob = b''.join(blob)
    # game facts the scene code needs: canopy centre height + radius (camera fade), trunk radius at the ground (collision), footprint
    def canopy_of(obj, part):
        v = L[part + '_v']; r = float(np.percentile(np.hypot(v[:, 0], v[:, 2]), 98)); return dict(y=round(float((v[:, 1].min() + v[:, 1].max()) / 2), 3), r=round(r, 3))
    def trunkR(part):
        v = L[part + '_v']; b = v[v[:, 1] < .02]; return round(float(np.hypot(b[:, 0], b[:, 2]).max()), 3)
    def foot(obj):
        v = np.concatenate([L[n + '_v'] for n in OBJS[obj]]); b = v[v[:, 1] < .15]
        return dict(x=round(float((b[:, 0].min() + b[:, 0].max()) / 2), 3), z=round(float((b[:, 2].min() + b[:, 2].max()) / 2), 3),
                    r=round(float(max(b[:, 0].max() - b[:, 0].min(), b[:, 2].max() - b[:, 2].min()) / 2), 3))
    o_tr = L['o_trunk_v']; ot = o_tr[(o_tr[:, 1] < .02)]
    facts = {'oak': dict(canopy=canopy_of('oak', 'o_canopy'), trunkR=.66), 'birch': dict(canopy=canopy_of('birch', 'b_canopy'), trunkR=trunkR('b_trunk')),
             'pine': dict(canopy=canopy_of('pine', 'p_tiers'), trunkR=trunkR('p_trunk')), 'boulder': dict(foot=foot('boulder')), 'rock': dict(foot=foot('rock')),
             'bush': dict(canopy=canopy_of('bush', 'u_body'), foot=foot('bush'))}
    for k in facts: facts[k].update(info[k]); facts[k]['tris'] = tris[k]
    rj = {'tris': tris, 'objs': facts}
    tj = {'flora_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'flora_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'flora_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'flora.tex.json', 'w'))
    json.dump({'tris': tris, 'per_part': per, 'facts': facts}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', tris, '| atlas', AW, 'x', AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024,
          '| tex.json KB', os.path.getsize(ME + 'flora.tex.json') // 1024, 'coverage', round(float(filled.mean()), 3), round(time.time() - t0, 1), 's')
    print('facts', json.dumps(facts))
if __name__ == '__main__': main()
