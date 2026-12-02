# Bake the painted dense builds onto their game shapes with ONE shared atlas (nearest filtering in the game), and build the torch's
# additive flame mesh whose colours come from swatches read off the drawn flames (a strip under the atlas). Atlas alpha = glow mask
# (255 - 200 * glow). Texel density per object follows the drawing's own resolution (px per unit), so nothing is blurrier than its art.
# Mesh groups: fence -> fpostL, fpostR (each post with its studs, around its own centre), frails (rails, stretched to the game span);
#              sign -> sign; mushroom -> mstem, mcap (cap + spots, around the bounce pivot at the stem top);
#              torch -> torch (+ fire bed, glows), tflame (additive tongues); windmill -> mill (tower, roof, door, windows ...), msail
#              (hub + four sails, around the hub axis)
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; RES = int(os.environ.get('BD_RES', 1280)); F32 = np.float32; POSQ = 4096
FENCE_SPAN = 1.6            # game fence section: post centres 1.6 apart (about 2.0 wide over the caps); sections end on post centres
FX = ('tflame',)
XK = float(os.environ.get('BD_XK', .7))   # atlas density of the upgrade's parts (not in the drawing, painted from mapped timber) vs the drawn parts
EXTRA = ('w_board', 'w_deck', 'w_rail', 'w_joists', 'w_axle')
MS = float(os.environ.get('BD_MS', 4))      # the windmill's game size vs its fitted size (5.5 -> 22 m to the finial), baked into its mesh
WK = float(os.environ.get('BD_WK', 2))      # the windmill's atlas density vs before the 4x (per drawn pixel), so 4x larger is only 2x coarser
MILLG = lambda g: g in ('mill', 'mhub') or g.startswith('msail') or g.startswith('mboard')
POSQ_M = 1024                               # windmill pieces: position steps of 1 mm (up to +-32 m)
def group_of(n):
    if n.startswith('f_'): return {'f_postL': 'fpostL', 'f_postR': 'fpostR', 'f_rails': 'frails'}.get(n, 'fstuds')
    if n.startswith('s_'): return 'sign'
    if n.startswith('m_'): return 'mstem' if n == 'm_stem' else 'mcap'
    if n.startswith('t_'): return 'torch'
    if n.startswith('w_sail'): return 'msail' + n[-1]                                 # each sail: its own piece
    if n.startswith('w_board'): return 'mboard' + n[-1]                               # each level board: its own piece
    if n.startswith('w_'): return 'mhub' if n in ('w_hub', 'w_axle') else 'mill'
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def flame_mesh(rig, cam, sw):
    """faceted flame tongues standing in the brazier: each a 4-sided base ring, a 4-sided waist leaning toward the tip, and the tip.
    The three front tongues' tips are where the drawing's tips are; two shorter ones behind give depth; a short bright core in front."""
    th, ph, s = cam['th'], cam['ph'], cam['s']; R = np.array([np.cos(th), 0, -np.sin(th)]); Dh = np.array([np.sin(th), 0, np.cos(th)])
    yb = rig['torch']['fireY'] + .02
    tip_y = lambda v: (cam['v0'] - v) / (s * np.cos(ph))
    T = [(-(540 - 497) / s, tip_y(765), .0, .15, 'f'), ((532 - 540) / s, tip_y(735), .02, .18, 'f'), ((585 - 540) / s, tip_y(790), .0, .14, 'f'),
         (-.1, tip_y(805), -.12, .1, 'b'), (.12, tip_y(815), -.13, .1, 'b'), (0, tip_y(845), .1, .09, 'c')]
    Vv, F, K, Tt, meta = [], [], [], [], []
    for i, (x, ty, d, r, kind) in enumerate(T):
        base = R * x * .75 + Dh * d + np.array([0, yb, 0]); tip = R * x + Dh * d * .8 + np.array([0, ty, 0]); o = len(Vv)
        a0 = .4 + i * 1.1
        for k in range(4): a = a0 + k * np.pi / 2; Vv.append(base + r * np.array([np.cos(a), 0, np.sin(a)]))
        mid = base + (tip - base) * .45
        for k in range(4): a = a0 + np.pi / 4 + k * np.pi / 2; Vv.append(mid + r * .8 * np.array([np.cos(a), 0, np.sin(a)]))
        Vv.append(tip)
        for k in range(4):
            j = (k + 1) % 4; F += [(o + k, o + j, o + 4 + k), (o + j, o + 4 + j, o + 4 + k), (o + 4 + k, o + 4 + j, o + 8)]
        if kind == 'c': K += [.7] * 4 + [.55] * 4 + [.4]; Tt += [sw['f3']] * 8 + [sw['f2']]
        elif kind == 'b': K += [.45] * 4 + [.4] * 4 + [.3]; Tt += [sw['f1']] * 4 + [sw['f0']] * 4 + [sw['f0']]
        else: K += [.6] * 4 + [.5] * 4 + [.4]; Tt += [sw['f2']] * 4 + [sw['f1']] * 4 + [sw['f0']]
        meta.append(dict(o=o, base=base.round(4).tolist(), tip=tip.round(4).tolist(), kind=kind))
    Vv = np.array(Vv, F32); F = np.array(F, np.int64)
    # outward from each tongue's own axis
    c = Vv[F].mean(1); out = []
    for t in F: tg = t[0] // 9; b = np.array(meta[tg]['base']); tp = np.array(meta[tg]['tip']); ax = tp - b; q = Vv[t].mean(0) - b; out.append(q - ax * (q @ ax) / (ax @ ax))
    nf = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); bad = (nf * np.array(out)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return Vv, F, np.array(K, F32), np.array(Tt), meta
def main():
    t0 = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    cams = json.load(open(ME + 'out/cams.json')); pal = json.load(open(ME + 'out/palettes.json'))
    names = [k[:-2] for k in L.files if k.endswith('_v')]; atlas = xatlas.Atlas(); low = {}
    sobj = {'f': cams['fence']['s'], 's': cams['sign']['s'], 'm': cams['mush']['s'], 't': cams['torch']['s'], 'w': cams['mill']['s']}
    for n in names:
        v, f = L[n + '_v'], L[n + '_f'].astype(np.uint32); low[n] = (v, f); atlas.add_mesh(v * sobj[n[0]] / 150. * (XK if n.startswith(EXTRA) else 1.) * (WK if n[0] == 'w' else 1.), f)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    TPU = float(os.environ.get('BD_TPU', 0))   # fixed texel density (keeps the drawn parts as sharp as before the upgrade); 0 = fit to RES
    if TPU: po.texels_per_unit = TPU; po.resolution = 0
    atlas.generate(co, po)
    while not TPU and max(atlas.width, atlas.height) > RES or atlas.atlas_count > 1:
        po.texels_per_unit = float(atlas.texels_per_unit) * RES / max(atlas.width, atlas.height, RES * 1.01 if atlas.atlas_count > 1 else 0) * .97; po.resolution = 0; atlas.generate(co, po)
    AW, AH0 = atlas.width, atlas.height; SW = 6; AH = AH0 + SW
    print('atlas', AW, AH0, '+', SW, 'swatch rows; charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), 'texels/unit (x drawing px/150)', round(float(atlas.texels_per_unit), 1), flush=True)
    img = np.zeros((AH, AW, 3), F32); glo = np.zeros((AH, AW), F32); filled = np.zeros((AH, AW), bool)
    groups = {}; per = {}
    span = rig['fence']['span']; hub = np.array(rig['mill']['hub'], F32); capY = rig['mush']['capY']
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm].copy(); F = ind.astype(np.int64); UV = uv.astype(np.float32) * np.array([1, AH0 / AH], F32)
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
        # game frames: posts around their own centres (the fence's span is set in the game), cap around the bounce pivot, sails around the hub
        gname = group_of(n)
        if n == 'f_studs':      # each stud goes with its post
            cen = Pp[F].mean(1)[:, 0]
            for side, sel in (('fpostL', cen < 0), ('fpostR', cen >= 0)):
                Fs = F[sel]; used = np.unique(Fs); rm = -np.ones(len(Pp), int); rm[used] = np.arange(len(used))
                Q = Pp[used].copy(); Q[:, 0] -= (-1 if side == 'fpostL' else 1) * span / 2; groups.setdefault(side, []).append((Q, UV[used], rm[Fs], None))
            per[n] = len(F); continue
        if gname in ('fpostL', 'fpostR'): Pp[:, 0] -= (-1 if gname == 'fpostL' else 1) * span / 2
        if gname == 'frails': Pp[:, 0] *= 1.0      # stretched in the game (scale.x) so the drawn rail texels stay put here
        if gname == 'mcap': Pp[:, 1] -= capY
        if gname == 'mhub': Pp = Pp - hub
        if gname.startswith('msail'): Pp = ((Pp - hub) @ S.rot_z(rig['mill']['gameAng'][int(gname[-1])]).T).astype(F32)   # the sail's own frame
        if gname.startswith('mboard'): Pp = (Pp - np.array(rig['mill']['pins'][int(gname[-1])], F32)).astype(F32)            # the board's own level frame (origin = its pin)
        if MILLG(gname): Pp = (Pp * MS).astype(F32)
        groups.setdefault(gname, []).append((Pp, UV, F, None)); per[n] = len(F)
        del tree, dist, ix
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glo); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; ag += np.roll(np.roll(glo, dy, 0), dx, 1) * sm; cnt += sm
        new = ~filled & (cnt > 0); new[AH0:] = False; img[new] = acc[new] / cnt[new][:, None]; glo[new] = ag[new] / cnt[new]; filled |= new
    # swatches: the light a flame adds over the ground (its drawn colour minus part of the background), full brightness
    bgc = np.array(pal['ground'], F32)
    def addc(c, k=.5): c = np.clip(np.array(c, F32) - k * bgc, 0, 255); return c / max(c.max(), 1) * 255
    SWS = [('f0', addc(pal['flame0'], .25)), ('f1', addc(pal['flame1'], .3)), ('f2', addc(pal['flame2'], .35)), ('f3', addc(pal['flame3'], .4))]
    sw = {}; swuv = []
    for i, (k, c) in enumerate(SWS):
        x = i * SW; img[AH0:AH, x:x + SW] = c; glo[AH0:AH, x:x + SW] = 1; sw[k] = i; swuv.append([(x + SW / 2) / AW, 1 - (AH0 + SW / 2) / AH])
    swuv = np.array(swuv, F32)
    fv, ff, fk, ft, fmeta = flame_mesh(rig, cams['torch'], sw); uv = swuv[ft]; uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype(F32)
    groups['tflame'] = [(fv, uv, ff, fk)]; per['tflame'] = len(ff)
    img8 = np.clip(img, 0, 255).astype(np.uint8); a8 = np.clip(255 - 200 * glo, 0, 255).astype(np.uint8)
    rgba = np.dstack([cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), a8])
    cv2.imwrite(ME + 'out/builds_atlas.png', rgba)
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('BD_Q', 84))])
    # mesh blob: 'BLDS', ngroups, then per group: name[8], nv, nt, pos int16 (1/4096 unit), uv uint16, idx uint16 (+ flames: brightness uint8 per vertex)
    blob = [b'BLDS', struct.pack('<I', len(groups))]; tris = {}
    for gname, lst in groups.items():
        Ps, UVs, Fs, Ks = [], [], [], []; base = 0
        for Pp, UV, F, K in lst: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); Ks.append(K); base += len(Pp)
        Pp = np.concatenate(Ps); UV = np.concatenate(UVs); F = np.concatenate(Fs); uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        q = POSQ_M if MILLG(gname) else POSQ; assert np.abs(Pp).max() * q < 32767, gname
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * q).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
        if gname in FX: blob.append(np.round(np.concatenate(Ks) * 255).astype(np.uint8).tobytes())
        tris[gname] = len(F)
    blob = b''.join(blob)
    M = rig['mill']; bd = M['board']; X = lambda v: round(float(v) * MS, 4)
    rj = {'tris': tris, 'posq': POSQ, 'posqG': {g: POSQ_M for g in tris if MILLG(g)},
          'fence': {'drawnSpan': round(span, 4), 'span': FENCE_SPAN, 'H': round(rig['fence']['H'], 4)}, 'capY': round(capY, 4),
          'hub': [X(x) for x in hub], 'flames': fmeta, 'torchTop': round(rig['torch']['top'], 4), 'millTop': X(M['top']),
          'mill': {'scale': MS, 'gameAng': [round(a, 6) for a in M['gameAng']],
                   'pin': [X(0), X(bd['rp']), X(bd['zpin'])],                                     # board pivot in its sail's frame
                   'board': {'y': X(bd['y']), 'w': X(bd['w']), 'd': X(bd['d']), 'x': 0, 'z': X(bd['z']), 'railH': X(bd['rail_h'])},
                   'floor': {'y': X(M['balcony']['y1']), 'r': X((M['balcony']['rr'] - M['balc']['rail_w'] / 2) * np.cos(np.pi / 16)), 'rIn': X(M['balcony']['rIn'])},
                   'railTop': X(M['balcony']['top'])}}
    tj = {'builds_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'builds_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'builds_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'builds.tex.json', 'w'))
    json.dump({'tris': tris, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    obj = {'fence': tris['fpostL'] + tris['fpostR'] + tris['frails'], 'sign': tris['sign'], 'mushroom': tris['mstem'] + tris['mcap'],
           'torch': tris['torch'] + tris['tflame'], 'windmill': tris['mill'] + tris['mhub'] + sum(tris['msail%d' % k] + tris['mboard%d' % k] for k in range(4))}
    print('game triangles', obj, '| atlas', AW, 'x', AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024,
          '| tex.json KB', os.path.getsize(ME + 'builds.tex.json') // 1024, 'coverage', round(float(filled[:AH0].mean()), 3), round(time.time() - t0, 1))
if __name__ == '__main__': main()
