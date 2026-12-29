"""A whole level of the game as a film set. Used through Stage.level(name)."""
import bpy, json, os, glob, numpy as np
from filmkit import *
from load_dump import Scene
_BK = None
def bakes():
    """which finished picture (paint, glow) belongs to which of the game's materials"""
    global _BK
    if _BK is None:
        _BK = {}
        for f in sorted(glob.glob(MODELS + '*/model.json')):
            for k, v in json.load(open(f))['bakes'].items(): _BK.setdefault(k.split('.')[-1], (os.path.dirname(f) + '/' + v['albedo'], os.path.dirname(f) + '/' + v['emit'] if v.get('emit') else None, v.get('emitMax', 1)))
    return _BK
LEAFY = ('flora', 'palm', 'tree', 'plant', 'fern', 'willow', 'leaf')
def water_mat(S, cave=0., speed=1., rough=.03, tint=(1, 1, 1), calm=1.):
    """the game's water rules (depth colours, foam at the shore, falling water), as real glossy water"""
    def b(N):
        ti = N.xyz(N.attr('tinfo')); P = N('ShaderNodeNewGeometry').outputs['Position']; clock = N('ShaderNodeValue'); clock.name = 'clock'; clock = clock.outputs[0]; T = lambda k: N.math('MULTIPLY', clock, k * speed)
        n = N.noise(P, .22, 2.); deep, mid, shal = ((.004, .03, .09), (.01, .14, .26), (.05, .3, .42)) if cave else ((.003, .11, .17), (.010, .27, .31), (.13, .55, .49)); sh = ti[0]
        c = N.mix(N.step(.1, 1.6, N.math('ADD', sh, N.math('MULTIPLY', n, .5))), shal, mid); c = N.mix(N.step(1.4, 4.2, N.math('ADD', sh, n)), c, deep); c = N.mix(1., c, tint, 'MULTIPLY')
        edge = N.math('SUBTRACT', sh, N.math('MULTIPLY', N.noise(P, 1.3, 3., .5, w=T(.35)), .5)); foam = N.math('MULTIPLY', N.step(.16, .02, edge), .9)
        v = N.vmath('MULTIPLY', P, (1, 1, .09)); fallv = N('ShaderNodeCombineXYZ', 0, i0=N.math('ADD', N.xyz(P)[0], N.xyz(P)[1]), i1=0., i2=N.math('ADD', N.math('MULTIPLY', N.xyz(P)[2], .16), T(.95)))
        st = N.noise(fallv, 2.1, 5., .62); f2 = N.math('GREATER_THAN', ti[1], .5); fallc = N.mix(N.step(.36, .64, st), (.16, .50, .56) if not cave else (.05, .20, .34), (.92, .97, 1.))
        # small waves: two sheets of noise sliding over one another
        h = N.math('ADD', N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(.35), T(.2), 0.)), .9, 3., .55, w=T(.25)), .6), N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(-.3), T(.4), 0.)), 3.2, 2., .5, w=T(.6)), .22))
        nb = N('ShaderNodeBump', 0, Strength=.16 * calm, Distance=.35, Height=h); w = N('ShaderNodeBsdfPrincipled', 0, Base_Color=N.mix(foam, c, (.93, .97, .95)), Roughness=N.math('ADD', rough, N.math('MULTIPLY', foam, .6)), Specular_IOR_Level=.6, IOR=1.33, Normal=nb)
        fb = N('ShaderNodeBump', 0, Strength=.7, Distance=.25, Height=st); fall = N('ShaderNodeBsdfPrincipled', 0, Base_Color=fallc, Roughness=.35, Normal=fb, Emission_Color=fallc, Emission_Strength=.10 if not cave else .25); fall = N('ShaderNodeMixShader', 0, i0=.35, i1=fall, i2=N('ShaderNodeBsdfTranslucent', 0, Color=fallc))
        return N('ShaderNodeMixShader', 0, i0=f2, i1=w, i2=fall)
    m = S.mat(('water', cave, speed, rough, str(tint), calm), b); return m
class Level:
    def __init__(s, S, name, keep, drop, forest, grass, water):
        s.S = S; s.name = name; D = s.D = Scene(DUMP + name); s.j = D.j; s.objs = {}; s.ground = []; cave = D.cave; BK = bakes(); s.things = s.j['things']; seen = {}; s.watermat = None
        for i, m in enumerate(D.meshes()):
            who = m['who'] or ''; mt = m['material']; k = m['kind']
            if any(who.startswith(d) for d in drop) or (keep and not keep(m)): continue
            if k == 'shader' or mt['additive'] or (mt['transparent'] and k != 'water') or m['tris'] == 0: continue
            if k == 'water' and not water: continue
            A, T = m['attrs'], m['T']; I = D.instances(m); uv = A.get('uv'); col = A.get('color'); at = {}
            if k == 'unlit' and mt.get('map') is None and 'color' not in A: mat = S.plain(mt['color'] or [1, 1, 1], emit=.8)
            elif m.get('bake'):
                bk = m['bake']; uv = D.arr(bk['uv']).reshape(-1, 3, 2); d = D.dir + '/textures/'; mat = S.paint(d + bk['albedo'], rough=.92, spec=.12, emit=d + bk['emit'] if bk.get('emit') else None, emitk=2.2 if cave else 1., bump=.5, sat=1.05)
            elif k == 'water': mat = s.watermat = water_mat(S, cave); at['tinfo'] = np.asarray(A['tinfo'])
            elif k == 'baked':
                key = mt['key']; leafy = any(q in key.lower() for q in LEAFY)
                if key in BK: mat = S.paint(BK[key][0], emit=BK[key][1], emitk=2.5, leaf=.25 if leafy else 0.)
                else: t = s.j['textures'][mt['map']]; mat = S.paint(D.texfile(mt['map']), flip=not t['flipY'], leaf=.25 if leafy else 0.)
            elif mt.get('map') is not None and uv is not None: t = s.j['textures'][mt['map']]; mat = S.paint(D.texfile(mt['map']), flip=not t['flipY'])
            elif col is not None: mat = S.vcol(rough=.88)
            else: mat = S.plain(mt['color'] or [.8, .8, .8], emit=.6 if sum(mt.get('emissive') or [0]) > .05 else 0.)
            c = np.asarray(col, 'f4')[:, :3] if col is not None and not m.get('bake') else None
            if c is not None and mt['color']: c = c * np.array(mt['color'])
            n = f"{i:03d} {m['name'] or m['path'].split('/')[-1]} {who}"; o = S.mesh(n, m['P'], T, [mat], uv=uv, col=c, attrs=at, link=I is None); o['who'] = who; s.objs[n] = o
            if I is not None: S.scatter(n, [o], None, M=I)
            elif k in ('ground', 'piece', 'lambert') and m['name'] != 'hills': s.ground.append((m['P'], T, m))
        if forest and s.j['forest']: s.forest(forest)
        if grass and s.j['grass']: s.grass(grass)
        s._bvh = None
        if s.watermat: S.each(s.watermat.node_tree.nodes['clock'].outputs[0], lambda t: t + 3)
    def forest(s, k):
        """the woods on the hills: the real trees the game's flat cards were photographs of"""
        f = s.j['forest']; D = s.D; a, b = D.arr(f['iA']), D.arr(f['iB']); L = []; BK = bakes()
        for q in f['trees']:
            P, T, U, n = [], [], [], 0
            for g in q: A, t = D.geo(g['geo']); M = np.array(g['matrix']).reshape(4, 4).T; P.append(A['position'] @ M[:3, :3].T + M[:3, 3]); T.append(t + n); U.append(A['uv']); n += len(P[-1]); mt = D.mats[g['mat']]
            mat = s.S.paint(BK[mt['key']][0], leaf=.2, tint='inst') if mt['key'] in BK else s.S.paint(D.texfile(mt['map']), flip=not s.j['textures'][mt['map']]['flipY'], leaf=.2, tint='inst'); L.append(s.S.mesh('tree', np.concatenate(P), np.concatenate(T), [mat], uv=np.concatenate(U), link=False))
        r = np.random.default_rng(3); q = r.random(len(a)) < k; a, b = a[q], b[q]; tint = np.array(f['tint'])[None] * (.80 + .42 * b[:, 2:3]) * (1 + (r.random((len(a), 3)) - .5) * .16); s.S.plant('forest ' + s.name, L, a[:, :3], b[:, 0], a[:, 3], np.round(b[:, 1]), tint); s.trees = a
    def grass(s, k):
        g = s.j['grass']; D = s.D; a = D.arr(g['tufts']); P = D.arr(g['tuftPosition']); part = D.arr(g['tuftK'])[:, 1]; P = P[np.repeat(part.reshape(-1, 3).max(1) < 2, 3)]; r = np.random.default_rng(4); a = a[r.random(len(a)) < k]
        T = np.arange(len(P)).reshape(-1, 3); h = P[:, 1] / max(P[:, 1].max(), 1e-6); mat = s.S.vcol('shade', rough=.7, leaf=.45, inst=True, spec=.15); o = s.S.mesh('tuft', P, T, [mat], col=np.repeat((.55 + .6 * h)[:, None], 3, 1), colname='shade', link=False); s.S.plant('grass ' + s.name, [o], a[:, :3], a[:, 3], a[:, 4], None, a[:, 6:9])
    # ---- the ground under a point
    def bvh(s):
        from mathutils.bvhtree import BVHTree
        if s._bvh is None:
            P, T, n = [], [], 0
            for p, t, m in s.ground: P.append(p); T.append(t + n); n += len(p)
            s._P, s._T = np.concatenate(P), np.concatenate(T); s._bvh = BVHTree.FromPolygons(s._P.tolist(), s._T.tolist(), all_triangles=True)
        return s._bvh
    def y(s, x, z, top=400.):
        """height of the ground at x, z (looking down from `top`)"""
        l = s.bvh().ray_cast(Vector((x, top, z)), Vector((0, -1, 0)), 1000)[0]; return None if l is None else l[1]
    def lawn(s, center, r, n=60000, h=.34, seed=1, only_green=True, col=None, top=400.):
        """thick, fine grass round a point, for shots close to the ground"""
        R = np.random.default_rng(seed); q = np.sqrt(R.random(n)) * r; a = R.random(n) * 2 * np.pi; x = center[0] + q * np.cos(a); z = center[2] + q * np.sin(a); up = Vector((0, -1, 0)); B_ = s.bvh(); K = []; cols = []; tex = {}
        for i in range(n):
            l, nn, f, _ = B_.ray_cast(Vector((x[i], top, z[i])), up, 1000)
            if l is None or abs(nn[1]) < .75: continue
            K.append((l[0], l[1], l[2], f))
        K = np.array(K); gA, gB = s.D.gA, s.D.gB; ok = np.ones(len(K), bool); c = np.zeros((len(K), 3))
        if only_green: c = s.albedo_at(K); ok = (c[:, 1] > c[:, 0] * 1.12) & (c[:, 1] > c[:, 2] * 1.5)
        K, c = K[ok], c[ok]; m = len(K); sc = R.uniform(.55, 1.25, m); L = []
        for v in range(4):   # four clumps of five curved blades
            P, T, H = [], [], []; rr = np.random.default_rng(50 + v)
            for b in range(5):
                an = rr.random() * 6.28; lean = rr.uniform(.12, .5); w = rr.uniform(.012, .022); ht = h * rr.uniform(.6, 1.15); d = np.array([np.cos(an), 0, np.sin(an)]); sd = np.array([-d[2], 0, d[0]]); o = np.array([rr.normal() * .05, 0, rr.normal() * .05]); i0 = len(P)
                for j, u in enumerate((0, .4, .75)): e = o + d * lean * ht * u * u + np.array([0, ht * u, 0]); ww = w * (1 - .55 * u); P += [e - sd * ww, e + sd * ww]; H += [u, u]
                P.append(o + d * lean * ht + np.array([0, ht * .97, 0])); H.append(1.); T += [[i0, i0 + 1, i0 + 3], [i0, i0 + 3, i0 + 2], [i0 + 2, i0 + 3, i0 + 5], [i0 + 2, i0 + 5, i0 + 4], [i0 + 4, i0 + 5, i0 + 6]]
            L.append(s.S.mesh('blades', np.array(P), np.array(T), [s.S.vcol('shade', rough=.6, leaf=.5, inst=True, spec=.2)], col=np.repeat((.5 + .85 * np.array(H))[:, None], 3, 1), colname='shade', link=False))
        base = c if only_green else np.tile(col if col is not None else gA, (m, 1)); tint = base * 1.15 * (.8 + .5 * R.random((m, 1))) * (1 + (R.random((m, 3)) - .5) * [.3, .12, .2]); return s.S.plant('lawn %d' % seed, L, K[:, :3] - [0, .01, 0], R.random(m) * 6.28, sc, R.integers(0, 4, m), tint)
    def albedo_at(s, K):
        """paint colour of the ground at hits (x, y, z, face)"""
        from PIL import Image; f = K[:, 3].astype(int); out = np.zeros((len(K), 3)); n = 0
        for p, t, m in s.ground:
            q = np.where((f >= n) & (f < n + len(t)))[0]
            if len(q) and m.get('bake'):
                im = np.asarray(Image.open(s.D.dir + '/textures/' + m['bake']['albedo']).convert('RGB').resize((2048, 2048))); uv = s.D.arr(m['bake']['uv']).reshape(-1, 3, 2)[f[q] - n].mean(1); out[q] = lin(im[np.clip(((1 - uv[:, 1]) * 2048).astype(int), 0, 2047), np.clip((uv[:, 0] * 2048).astype(int), 0, 2047)] / 255.)
            n += len(t)
        return out
