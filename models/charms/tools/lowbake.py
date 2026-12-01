# Bake the painted dense charms onto their game shapes with ONE shared atlas (nearest filtering in the game).
# The game shapes are the exact faceted solids the dense sculpt was subdivided from. Atlas alpha = glow mask (255 - 200*glow).
# A swatch strip under the atlas holds colours read from the art for the parts that are not projected:
#   flame trail (throw drawing's fire trail, hottest -> coolest), wind ribbons and shards (the feather drawing's ribbons, edge -> core).
# Ribbons (3 bands) and shards (6 diamonds) are built here around the feather and stored in the mesh blob too.
import numpy as np, cv2, sys, os, time, json, base64, struct
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = int(os.environ.get('CH_RES', 1024)); F32 = np.float32
DENS = {'acShell': 1.25, 'acCap': 1.25, 'acStem': 1.25, 'fVane': 1.2, 'fQuill': 1.2}     # texel density per part (the acorn is drawn at 1064 px/unit, the feather at 643)
GROUP = {'acShell': 'acorn', 'acCap': 'acorn', 'acStem': 'acorn', 'fVane': 'feather', 'fQuill': 'feather'}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def art_swatches():
    """colours read from the drawings"""
    ra = V.acorn(); rgb = ra[0]; fg = ra[1]
    reg = np.zeros_like(fg); reg[270:460, 1240:1500] = True; Hh, Ss, Vv = V.hsv(rgb)
    tr = fg & reg & (Ss > .72) & (Vv > .8)          # the opaque flame colours of the trail (its soft edges are blended with the background)
    f = rgb[tr].astype(F32); L = f @ np.array([.299, .587, .114], F32); o = np.argsort(-L)
    trail = [np.median(f[o[int(len(o) * a):int(len(o) * b)]], 0) for a, b in ((0, .06), (.08, .2), (.25, .4), (.45, .6), (.65, .8), (.85, 1.))]
    rf = V.feather(); rgb2 = rf[0]; M = rf[2]; C = rf[3]
    away = ~ndi.binary_dilation(M['front'], iterations=6); reg2 = np.zeros_like(away); reg2[100:640, 100:640] = True
    rp = (C['rib'] | C['white']) & away & reg2 & rf[1] & (rgb2[..., 2].astype(int) >= rgb2[..., 1].astype(int) - 6)
    g = rgb2[rp].astype(F32); wh = g.min(1) - (g[:, 1] - g[:, 0]); o = np.argsort(wh)
    ribbon = [np.median(g[o[int(len(o) * a):int(len(o) * b)]], 0) for a, b in ((0, .1), (.15, .3), (.35, .5), (.55, .7), (.75, .88), (.9, 1.))]
    return np.clip(np.array(trail), 0, 255), np.clip(np.array(ribbon), 0, 255)
def ribbons():
    """3 wind bands + 6 shards around the feather (model units, feather origin). returns dict name -> (v, f, t) with t = 0..1 across the band (edge..core..edge -> swatch)"""
    R = np.random.default_rng(3); out = {}
    specs = [  # centre, radius x, radius z, start angle, arc, y0, y1, width, curl (radius shrink at the end)
        ((-.13, .26, .02), .17, .13, 40, 300, .30, .22, .05, .55, .35, .25),
        ((-.04, -.05, .0), .44, .28, 120, 230, -.20, .10, .065, .2, -.3, .3),
        ((.06, -.33, .0), .34, .21, 200, 210, -.36, -.27, .05, .15, .25, -.2)]
    for k, (c, rx, rz, a0, arc, y0, y1, w, curl, tz, tx) in enumerate(specs):
        n = 18; s = np.linspace(0, 1, n + 1); a = np.radians(a0 + arc * s); shrink = 1 - curl * s ** 2
        cx = c[0] + rx * shrink * np.cos(a); cz = c[2] + rz * shrink * np.sin(a); cy = c[1] + y0 + (y1 - y0) * s - c[1] * 0
        cy = y0 + (y1 - y0) * s
        ww = .75 * w * np.sin(np.pi * np.clip(s * 1.05, 0, 1)) ** .6 + .004
        tilt = .35 * np.cos(a)            # the band leans with the swirl
        up = np.stack([np.sin(tilt) * np.cos(a) * .3, np.cos(tilt), np.sin(tilt) * np.sin(a) * .3], 1); up /= np.linalg.norm(up, axis=1, keepdims=True)
        P = np.stack([cx, cy, cz], 1)
        # tip each band's ring so it reads as a loop from the front and from the side (as drawn), about its own centre height
        cz_, sz_ = np.cos(tz), np.sin(tz); cx_, sx_ = np.cos(tx), np.sin(tx)
        Rt = np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]])
        ym = np.array([0, (y0 + y1) / 2, 0]); P = (P - ym) @ Rt.T + ym; up = up @ Rt.T
        v = np.concatenate([P - up * ww[:, None] / 2, P + up * ww[:, None] / 2]).astype(F32)
        t = np.concatenate([np.zeros(n + 1), np.ones(n + 1)])
        f = []
        for i in range(n): f += [(i, i + 1, n + 1 + i + 1), (i, n + 1 + i + 1, n + 1 + i)]
        out['rib%d' % k] = (v, np.array(f, np.int64), t, s)
    # shards: small faceted diamonds placed where the drawing has them (front view positions, depth spread around the feather)
    pos_px = [(135, 330), (285, 205), (170, 368), (445, 470), (520, 460), (380, 590)]
    Vs, Fs, Ts = [], [], []
    for i, (u, v) in enumerate(pos_px):
        p = np.array([(u - V.F_CX) / V.FS, (V.F_V0 - v) / V.FS, R.uniform(-.15, .15)]); sz = R.uniform(.018, .03)
        ax = R.normal(size=(3, 3)); ax, _ = np.linalg.qr(ax); d = np.array([1.6, .7, .5]) * sz
        b = len(Vs); Vs += [p + ax[0] * d[0], p - ax[0] * d[0], p + ax[1] * d[1], p - ax[1] * d[1], p + ax[2] * d[2], p - ax[2] * d[2]]
        Ts += [1, 1, .5, .5, 0, 0]
        for a_ in (0, 1):
            for b_ in (2, 3):
                for c_ in (4, 5):
                    tri = [b + a_, b + b_, b + c_]; q = np.array(Vs)[tri]
                    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), q.mean(0) - p) < 0: tri = tri[::-1]
                    Fs.append(tri)
    out['shards'] = (np.array(Vs, F32), np.array(Fs, np.int64), np.array(Ts), None)
    return out
def main():
    t0 = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = ['acShell', 'acCap', 'acStem', 'fVane', 'fQuill']; atlas = xatlas.Atlas(); low = {}
    for n in names:
        v, f = L[n + '_v'], L[n + '_f'].astype(np.uint32); low[n] = (v, f); atlas.add_mesh(v * DENS[n], f)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po)
    while max(atlas.width, atlas.height) > RES:      # keep the atlas inside RES x RES
        po.texels_per_unit = float(atlas.texels_per_unit) * RES / max(atlas.width, atlas.height) * .97; po.resolution = 0; atlas.generate(co, po)
    AW, AH0 = atlas.width, atlas.height; SW = 6; AH = AH0 + SW
    print('atlas', AW, AH0, 'count', atlas.atlas_count, '+', SW, 'swatch rows; charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), flush=True)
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
        groups.setdefault(GROUP[n], []).append((Pp, UV, F)); per[n] = len(F)
    for _ in range(4):   # gutter fill
        acc = np.zeros_like(img); ag = np.zeros_like(glo); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * sm[..., None]; ag += np.roll(np.roll(glo, dy, 0), dx, 1) * sm; cnt += sm
        new = ~filled & (cnt > 0); new[AH0:] = False; img[new] = acc[new] / cnt[new][:, None]; glo[new] = ag[new] / cnt[new]; filled |= new
    # swatch strip: 6x6-texel blocks; trail colours (glow 1) then ribbon colours (glow .7)
    trail, rib = art_swatches(); sw = {}
    for k, (cols, gl) in enumerate(((trail, 1.), (rib, .5))):
        for i, c in enumerate(cols):
            x = (k * 8 + i) * SW; img[AH0:AH, x:x + SW] = c; glo[AH0:AH, x:x + SW] = gl
            sw.setdefault(('trail', 'ribbon')[k], []).append([(x + SW / 2) / AW, 1 - (AH0 + SW / 2) / AH])     # uv (three.js: v up)
    # ribbons + shards: uv into the ribbon swatches (edge -> core -> edge across each band)
    RB = ribbons(); rib_uv = np.array(sw['ribbon'], F32)
    for n, (v, f, t, s) in RB.items():
        if n == 'shards': k = np.round(2 + t * 3).astype(int)
        else: k = np.where(t > .5, 5, 0)          # one edge cyan, the other the white core: nearest sampling steps through the swatches between
        uv = rib_uv[k]; uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1)     # stored like xatlas uvs (v down) and flipped below
        groups[n] = [(v, uv.astype(F32), f)]; per[n] = len(f)
    img8 = np.clip(img, 0, 255).astype(np.uint8); a8 = np.clip(255 - 200 * glo, 0, 255).astype(np.uint8)
    rgba = np.dstack([cv2.cvtColor(img8, cv2.COLOR_RGB2BGR), a8])
    cv2.imwrite(ME + 'out/charms_atlas.png', rgba)
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, int(os.environ.get('CH_Q', 86))])
    # mesh blob: 'CHRM', ngroups, then per group: name[8], nv, nt, pos int16 (1/8192 unit), uv uint16, idx uint16
    blob = [b'CHRM', struct.pack('<I', len(groups))]; tris = {}
    for gname, lst in groups.items():
        Ps, UVs, Fs = [], [], []; base = 0
        for Pp, UV, F in lst: Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps); UV = np.concatenate(UVs); F = np.concatenate(Fs); uvq = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
        blob += [gname.encode().ljust(8, b'\0'), struct.pack('<II', len(Pp), len(F)), np.round(Pp * 8192).astype('<i2').tobytes(), np.round(np.clip(uvq, 0, 1) * 65535).astype('<u2').tobytes(), F.astype('<u2').tobytes()]
        tris[gname] = len(F)
    blob = b''.join(blob)
    TP = json.load(open(ME + 'out/throw_pose.json'))
    rj = {'tris': tris, 'trailUV': [[round(float(a), 5) for a in p] for p in sw['trail']], 'ribbonUV': [[round(float(a), 5) for a in p] for p in sw['ribbon']],
          'trailRGB': [[int(x) for x in c] for c in trail], 'throwPose': [round(TP['rx'], 4), round(TP['ry'], 4), round(TP['rz'], 4)]}
    tj = {'charms_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
          'charms_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode(), 'charms_rig': json.dumps(rj)}
    json.dump(tj, open(ME + 'charms.tex.json', 'w'))
    json.dump({'tris': tris, 'per_part': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', tris, '| atlas', AW, 'x', AH, 'webp KB', len(webp) // 1024, 'mesh KB', len(blob) // 1024, '| tex.json KB', os.path.getsize(ME + 'charms.tex.json') // 1024,
          'coverage', round(float(filled[:AH0].mean()), 3), round(time.time() - t0, 1))
    print('trail colours', np.round(trail).astype(int).tolist()); print('ribbon colours', np.round(rib).astype(int).tolist())
if __name__ == '__main__': main()
