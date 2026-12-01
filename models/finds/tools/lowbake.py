# Bake the painted dense finds onto their game shapes with ONE shared atlas (nearest filtering in the game) and build the additive
# effect meshes (light burst, sparkle ring and stars, the pedestal's light, the boulder's hidden light) whose colours come from swatches
# read off the drawings (a strip under the atlas). Atlas alpha = glow mask (255 - 200 * glow).
# Mesh groups: chest -> cbody (box, caps, plate), clid (lid, straps, lid caps; in the hinge's frame), cburst (rays + mouth light),
#              cspark (sparkle bits); pedestal -> pstone; ring -> rring, rstar (one 4-point star, the scene copies it), rsq;
#              boulder -> b0..b4 (each chunk around its own centre), bglow, bstar.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('FD_RES', 1300)); F32 = np.float32
GROUP = {'c_body': 'cbody', 'c_plate': 'cbody', 'c_caps': 'cbody', 'c_lid': 'clid', 'c_straps': 'clid', 'c_lidcaps': 'clid',
         **{'p_' + n: 'pstone' for n in ('stone', 'cap', 'disc', 'frames', 'drips', 'moss')}, **{'b_c%d' % i: 'b%d' % i for i in range(5)}}
DENS = {'c_caps': .8, 'c_lidcaps': .8, 'p_drips': .7, 'p_moss': .8}
FX = ('cburst', 'cspark', 'rring', 'rstar', 'rsq', 'bglow', 'bstar')
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def up_faces(V_, F, d):
    n = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); bad = n @ np.asarray(d, F32) < 0; F = F.copy(); F[bad] = F[bad][:, ::-1]; return F
# ---------------- effect geometry: (positions, faces, brightness 0..1, swatch index per vertex)
def ring_mesh(sw):
    """flat faceted glow ring, 16 sides: a faint warm centre, the bright band (centre line r 0.467, outer edge 0.5) and its halo"""
    N = 16; rs = [0, .34, .435, .468, .5, .545]; ks = [.08, .03, .7, 1., .5, 0.]; ts = [sw['r0'], sw['r1'], sw['r3'], sw['r4'], sw['r5'], sw['r6']]
    Vv = [[0, 0, 0]]; K = [ks[0]]; T = [ts[0]]
    for i, r in enumerate(rs[1:], 1):
        a = 2 * np.pi * (np.arange(N) + .5 * (i % 2)) / N
        for aa in a: Vv.append([r * np.sin(aa), 0, r * np.cos(aa)]); K.append(ks[i]); T.append(ts[i])
    F = [(0, 1 + (k + 1) % N, 1 + k) for k in range(N)]
    for i in range(1, len(rs) - 1):
        a0, b0 = 1 + (i - 1) * N, 1 + i * N
        for k in range(N):
            a, a1 = a0 + k, a0 + (k + 1) % N
            if i % 2 == 1: b, b1 = b0 + k, b0 + (k + 1) % N; F += [(a, b, a1), (a1, b, b1)]
            else: b, bm = b0 + k, b0 + (k - 1) % N; F += [(a, b, a1), (a, bm, b)]
    Vv = np.array(Vv, F32); F = up_faces(Vv, np.array(F, np.int64), (0, 1, 0)); return Vv, F, np.array(K, F32), np.array(T)
def star_mesh(sw, inner=.17):
    """flat 4-point star in its own x-y plane (faces +z), tips at +-0.5: 8 triangles"""
    Vv = [[0, 0, 0]]; K = [1.]; T = [sw['core']]
    for k in range(4):
        a = np.pi / 2 * k; Vv.append([.5 * np.sin(a), .5 * np.cos(a), 0]); K.append(.35); T.append(sw['tip'])
        b = a + np.pi / 4; Vv.append([inner * np.sin(b), inner * np.cos(b), 0]); K.append(.85); T.append(sw['core'])
    F = []
    for k in range(4): t, i_, t2 = 1 + 2 * k, 2 + 2 * k, 1 + (2 * k + 2) % 8; F += [(0, t, i_), (0, i_, t2)]
    Vv = np.array(Vv, F32); F = up_faces(Vv, np.array(F, np.int64), (0, 0, 1)); return Vv, F, np.array(K, F32), np.array(T)
def square_mesh(sw):
    Vv = np.array([[-.5, -.5, 0], [.5, -.5, 0], [.5, .5, 0], [-.5, .5, 0]], F32); F = up_faces(Vv, np.array([(0, 1, 2), (0, 2, 3)]), (0, 0, 1))
    return Vv, F, np.ones(4, F32), np.full(4, sw['spark'])
def octa_mesh(c, r, k_mid, sw, n=8):
    """small faceted sparkle / glow blob"""
    c = np.asarray(c, F32); P = [c + np.array(p, F32) * r for p in ((1, 0, 0), (-1, 0, 0), (0, 1.25, 0), (0, -1.25, 0), (0, 0, 1), (0, 0, -1))]
    F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    Vv = np.array(P, F32); F = np.array(F, np.int64); nn = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); bad = (nn * (Vv[F].mean(1) - c)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return Vv, F, np.full(6, k_mid, F32), np.full(6, sw)
def merge_fx(lst):
    V_, F_, K_, T_, o = [], [], [], [], 0
    for v, f, k, t in lst: V_.append(v); F_.append(f + o); K_.append(k); T_.append(t); o += len(v)
    return np.concatenate(V_).astype(F32), np.concatenate(F_), np.concatenate(K_).astype(F32), np.concatenate(T_)
def burst_mesh(P, sw):
    """light rays fanning up out of the open chest (crossed tapered quads), a light sheet in the box's mouth"""
    W2, D2, Hb, wl = P['W'] / 2, P['D'] / 2, P['Hb'], P['wall']; src = np.array([0, Hb - .06, .04], F32); out = []
    RAYS = [(-64, .95, .17), (-40, .72, .12), (-20, .78, .1), (0, .8, .13), (18, .74, .1), (37, .7, .12), (58, .6, .1)]   # angle from straight up (deg; - = left), length, far width
    for ang, L, wfar in RAYS:
        a = np.radians(ang); d = np.array([np.sin(a), np.cos(a), -.22], F32); d /= np.linalg.norm(d)
        s1 = np.cross(d, [0, 0, 1.]).astype(F32); s1 /= np.linalg.norm(s1); s2 = np.cross(d, s1).astype(F32); s2 /= np.linalg.norm(s2)
        for s in (s1, s2):
            q = np.array([src - s * .025, src + s * .025, src + d * L + s * wfar / 2, src + d * L - s * wfar / 2], F32)
            out.append((q, np.array([(0, 1, 2), (0, 2, 3)]), np.array([1, 1, .06, .06], F32), np.array([sw['b0'], sw['b0'], sw['b3'], sw['b3']])))
    # mouth light: a 3x3 grid just under the rim, brightest in the middle
    xs = np.linspace(-W2 + wl, W2 - wl, 3); zs = np.linspace(-D2 + wl, D2 - wl, 3); g = []; K = []; T = []
    for z in zs:
        for x in xs: g.append([x, Hb - .03, z]); mid = abs(x) < 1e-6 and abs(z) < 1e-6; K.append(1. if mid else .45); T.append(sw['b0'] if mid else sw['b1'])
    F = []
    for i in range(2):
        for j in range(2): a = i * 3 + j; F += [(a, a + 3, a + 1), (a + 1, a + 3, a + 4)]
    gv = np.array(g, F32); out.append((gv, up_faces(gv, np.array(F), (0, 1, 0)), np.array(K, F32), np.array(T)))
    return merge_fx(out)
SPARKS = [(-.52, .95, .1), (-.4, .78, .2), (-.12, .86, .05), (.3, .62, -.1), (.55, .58, .15), (.48, .42, .25), (-.6, .66, .25), (-.42, .5, .3)]
def main():
    t0 = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    pal = json.load(open(ME + 'out/palettes.json')); P = rig['chest']['P']; hinge = np.array(rig['chest']['hinge'], F32)
    cen = {k: np.array(v, F32) for k, v in rig['boulder']['centres'].items()}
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
        if GROUP[n] == 'clid': Pp = Pp - hinge
        if n.startswith('b_'): Pp = Pp - cen[n[2:]]
        groups.setdefault(GROUP[n], []).append((Pp, UV, F, None)); per[n] = len(F)
        del tree, dist, ix
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glo); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; ag += np.roll(np.roll(glo, dy, 0), dx, 1) * sm; cnt += sm
        new = ~filled & (cnt > 0); new[AH0:] = False; img[new] = acc[new] / cnt[new][:, None]; glo[new] = ag[new] / cnt[new]; filled |= new
    # ---------------- swatches: the light each glow adds over the ground (its drawn colour minus half the background), full brightness
    bgc = np.array(pal['ground'], F32)
    def addc(c, k=.5): c = np.clip(np.array(c, F32) - k * bgc, 0, 255); return c / max(c.max(), 1) * 255
    rp = pal['ringProfile']
    SWS = [('r0', addc(rp[0], .7)), ('r1', addc(rp[1], .6)), ('r3', addc(rp[3])), ('r4', addc(rp[4])), ('r5', addc(rp[5])), ('r6', addc(rp[6], .55)),
           ('core', addc(pal['starCore'], .3)), ('tip', addc(pal['starTip'], .5)), ('b0', addc(pal['burst'][0], .3)), ('b1', addc(pal['burst'][1], .4)),
           ('b3', addc(pal['burst'][3], .5)), ('spark', addc(pal['spark'], .4)), ('win', addc(pal['winGlow'], .3)), ('bstar', addc(pal['star'], .3))]
    sw = {}; swuv = []
    for i, (k, c) in enumerate(SWS):
        x = i * SW; img[AH0:AH, x:x + SW] = c; glo[AH0:AH, x:x + SW] = 1; sw[k] = i; swuv.append([(x + SW / 2) / AW, 1 - (AH0 + SW / 2) / AH])
    swuv = np.array(swuv, F32)
    def fx(name, mesh):
        v, f, k, t = mesh; uv = swuv[np.asarray(t)]; uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype(F32); groups[name] = [(np.asarray(v, F32), uv, np.asarray(f, np.int64), k)]; per[name] = len(f)
    fx('cburst', burst_mesh(P, sw))
    fx('cspark', merge_fx([octa_mesh(c, .022, 1., sw['spark']) for c in SPARKS]))
    rp_ = rig['ped']
    fx('rring', ring_mesh(sw)); fx('rstar', star_mesh(sw)); fx('rsq', square_mesh(sw))
    core = np.array(rig['boulder']['core'], F32)
    fx('bglow', octa_mesh((0, 0, 0), .075, 1., sw['win'])); fx('bstar', star_mesh({'core': sw['bstar'], 'tip': sw['win']}))
    img8 = np.clip(img, 0, 255).astype(np.uint8); a8 = np.clip(255 - 200 * glo, 0, 255).astype(np.uint8)
    rgba = np.dstack([cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), a8])
    cv2.imwrite(ME + 'out/finds_atlas.png', rgba)
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('FD_Q', 84))])
    # mesh blob: 'FNDS', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit), uv uint16, idx uint16 (+ for effect groups: brightness uint8 per vertex)
    blob = [b'FNDS', struct.pack('<I', len(groups))]; tris = {}
    for gname, lst in groups.items():
        Ps, UVs, Fs, Ks = [], [], [], []; base = 0
        for Pp, UV, F, K in lst: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); Ks.append(K); base += len(Pp)
        Pp = np.concatenate(Ps); UV = np.concatenate(UVs); F = np.concatenate(Fs)
        uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1) if gname not in FX else np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
        if gname in FX: blob.append(np.round(np.concatenate(Ks) * 255).astype(np.uint8).tobytes())
        tris[gname] = len(F)
    blob = b''.join(blob)
    rj = {'tris': tris, 'hinge': [round(float(x), 4) for x in hinge], 'openAng': round(float(rig['chest']['angOpen']), 4), 'midAng': round(float(rig['chest']['angMid']), 4),
          'chunks': {k[1:]: [round(float(x), 4) for x in cen['c' + k[1:]]] for k in ('b0', 'b1', 'b2', 'b3', 'b4')}, 'core': [round(float(x), 4) for x in core], 'starPos': star_pos(rig),
          'pedTop': round(rp_['top'], 4), 'anchorY': round(rp_['anchorY'], 4), 'sparks': SPARKS,
          'stars': stars_layout(pal), 'squares': squares_layout(pal), 'burstSrc': [0, round(P['Hb'] - .06, 4), .04]}
    tj = {'finds_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'finds_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'finds_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'finds.tex.json', 'w'))
    json.dump({'tris': tris, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    obj = {'chest': tris['cbody'] + tris['clid'], 'chest burst': tris['cburst'] + tris['cspark'], 'pedestal': tris['pstone'],
           'ring (4 stars, 3 squares)': tris['rring'] + 4 * tris['rstar'] + 3 * tris['rsq'], 'boulder': sum(tris['b%d' % i] for i in range(5)) + tris['bglow'] + tris['bstar']}
    print('game triangles', obj, '| atlas', AW, 'x', AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024,
          '| tex.json KB', os.path.getsize(ME + 'finds.tex.json') // 1024, 'coverage', round(float(filled[:AH0].mean()), 3), round(time.time() - t0, 1))
def star_pos(rig):
    """the drawn star sits in the crack's window, just inside the surface (the hidden light's glow is deeper, at the core)"""
    w = rig['boulder']['win']; c = (np.array(w['T']) + np.array(w['B'])) / 2 * .5 + (np.array(w['L']) + np.array(w['R'])) / 2 * .5
    q = np.array(rig['boulder']['Q']); core = np.array(rig['boulder']['core']); p = c + (q - c) * .22
    return [round(float(x), 4) for x in p - core]
def stars_layout(pal):
    """the drawn stars in the ring's own frame: x across, y height above the ground, size (w, h); depth spread round the ring"""
    R = pal['ring']; s = R['outer'] / .5; cph = np.cos(np.radians(pal['ringPitch'])); out = []; zs = [0, .18, -.2, -.1]
    for i, ((u, v), h, w) in enumerate(pal['stars']):
        out.append([round((u - R['cx']) / s, 3), round((R['cy'] - v) / s / cph, 3), zs[i % 4], round(w / s, 3), round(h / s, 3)])
    return out
def squares_layout(pal):
    R = pal['ring']; s = R['outer'] / .5; cph = np.cos(np.radians(pal['ringPitch'])); zs = [.12, -.15, .05]
    return [[round((u - R['cx']) / s, 3), round((R['cy'] - v) / s / cph, 3), zs[i % 3]] for i, (u, v) in enumerate(pal['squares'])]
if __name__ == '__main__': main()
