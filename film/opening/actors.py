"""The cast. Every character is the game's own model moved by the game's own animation; each rigid part is one object,
so nothing has to be rebuilt between pictures and motion blur is exact.

  A = Actor(S, 'pip', timeline, path, props...)       timeline: [(film second, clip, clip second, speed)], blended over .16 s
  path(t) -> game matrix (TRS)                        A.part('body/head') -> object;  A.M('body/head', t) -> its game matrix
"""
import bpy, os, json, subprocess, numpy as np
from filmkit import *
from pipload import Model
CL = W0 + '/film/clips/'            # every clip of every model at 30 pictures a second (made by dump_all below)
LOOP = {'idle', 'walk', 'run', 'glide', 'sit', 'block', 'hover', 'roll', 'trot', 'crawl', 'swim', 'idle_look', 'cast', 'lean', 'still'}
def folder(id):
    if id == 'pip': return PIPD
    return CL + id if os.path.exists(CL + id + '/model.json') else MODELS + id
def decomp(M): U = np.linalg.norm(M[:3, :3], axis=0); return M[:3, 3], M[:3, :3] / np.maximum(U, 1e-9), U
def blend(A, Bm, k):
    if k <= 0: return A
    if k >= 1: return Bm
    pa, Ra, sa = decomp(A); pb, Rb, sb = decomp(Bm); qa, qb = Matrix(Ra.tolist()).to_quaternion(), Matrix(Rb.tolist()).to_quaternion(); R = np.array(qa.slerp(qb, float(k)).to_matrix()); M = np.eye(4); M[:3, :3] = R * mix(sa, sb, k); M[:3, 3] = mix(pa, pb, k); return M
class Actor:
    def __init__(s, S, id, timeline=None, path=None, name=None, faces=None, hide=(), blendt=.16, emitk=1.5, deform=None, dense=False, soft=True, sss=.0, tint=None, bump=.35, gain=1.12, loop=(), extra=None, rough=.78, prop=None):
        """timeline: list of (t, clip, clip_t0, speed) or one clip name. faces: [(t, face)] for Pip. hide: part names to leave out. extra(name, t) -> matrix put on top of a part (in its own space)"""
        s.S, s.id = S, id; s.d = folder(id); s.m = Model(s.d); s.path = path or (lambda t: np.eye(4)); clips = list(s.m.M['clips']); timeline = timeline or clips[0]; s.tl = [(-9., timeline, 0., 1.)] if isinstance(timeline, str) else sorted(timeline); s.bt = blendt; s.extra = extra; s.loop = LOOP | set(loop); s.obj = {}; s.faces = faces
        name = name or id; first = s.tl[0][1]; J0 = s.m.clip(first)[0]; names = []
        for _, c, _, _ in s.tl:
            for q in s.m.clip(c)[0]['meshes']:
                if q['name'] not in names: names.append(q['name'])
        s.names = [n for n in names if not any(h in n for h in hide)]; s.idx = {}; N = S.sc.frame_end
        for c in {q[1] for q in s.tl}:
            seen = {}
            for i, q in enumerate(s.m.clip(c)[0]['meshes']): seen.setdefault(q['name'], i)
            s.idx[c] = seen
        s.dupe = {}
        for c in {q[1] for q in s.tl}:                      # several meshes may share one name (hands, props): number them
            cnt = {}
            for i, q in enumerate(s.m.clip(c)[0]['meshes']): k = cnt.get(q['name'], 0); cnt[q['name']] = k + 1; s.idx[c][(q['name'], k)] = i; s.dupe[q['name']] = max(s.dupe.get(q['name'], 0), k + 1)
        den = None
        if dense: Z = np.load(DENSE); rig = json.JSONDecoder().raw_decode(open(W0 + '/readers/models/bench/tex.js').read().split('"piprig": ', 1)[1])[0]; den = (Z, json.loads(rig)['pivots'])
        for n in s.names:
            for k in range(s.dupe[n]):
                c0 = next((c for _, c, _, _ in s.tl if (n, k) in s.idx[c]), None); i = s.idx[c0][(n, k)]; J, buf = s.m.clip(c0); me = J['meshes'][i]
                if me['type'] in ('Sprite', 'Points', 'Line'): continue
                mt = J['mats'][me['mat'][0]]; short = n.split('/')[-1]; T, A = s.m.geo(me['geo']); P = A['position']; defo = any(i < len(J['frames'][min(f, len(J['frames']) - 1)]['meshes']) and 'pos' in J['frames'][min(f, len(J['frames']) - 1)]['meshes'][i] for f in (0, len(J['frames']) // 2)) and soft
                if mt['blending'] == 'Additive': continue
                if den and short + '_v' in den[0] and short not in ('head',): q = short; V = den[0][q + '_v'] - np.array(den[1][q], 'f4'); mat = S.vcol(rough=rough, sss=sss, gain=gain * .95, sat=1.05); o = S.mesh(f'{name} {n}', V, den[0][q + '_f'], [mat], col=lin(den[0][q + '_col'] / 255.)); defo = False
                else:
                    bk = s.m.M['bakes'].get(mt.get('bake') or '', {}); alb = bk.get('albedo'); emit = s.d + '/' + bk['emit'] if bk.get('emit') else None
                    if 'faces' in bk: s.facemat = mat = s._face(bk, rough, gain, sss)
                    elif alb: mat = S.paint(s.d + '/' + alb, rough=rough, emit=emit, emitk=emitk, sss=sss, bump=bump, gain=gain, tint=tint)
                    elif mt.get('map') and mt['map'] in s.m.M['textures']: mat = S.paint(s.d + '/' + s.m.M['textures'][mt['map']]['file'], rough=rough, bump=bump, gain=gain)
                    elif 'color' in A: mat = S.vcol(rough=rough)
                    else: mat = S.plain(mt['color'], rough=rough, emit=1. if mt['type'] == 'MeshBasicMaterial' else 0.)
                    uv = A['uv'].copy() if 'uv' in A else None
                    if uv is not None and not mt['flipY']: uv[:, 1] = 1 - uv[:, 1]
                    o = S.mesh(f'{name} {n}{k or ""}', P, T, [mat], uv=uv, col=A.get('color') if 'color' in A else None)
                s.obj[(n, k)] = o; o['mode'] = 'pos' if defo else 'rigid'
                if defo: s._cache(o, n, k, N)
                else: s._keys(o, n, k, N)
    # which clip, when
    def at(s, t):
        i = max([j for j, q in enumerate(s.tl) if q[0] <= t + 1e-6] or [0]); a = s.tl[i]; prev = s.tl[i - 1] if i and t < a[0] + s.bt else None; return a, prev, (ss(0, s.bt, t - a[0]) if prev else 1.)
    def fr(s, q, t):
        J = s.m.clip(q[1])[0]; n = len(J['frames']); c = q[2] + max(t - q[0], -9 if q[0] < -5 else -1.) * q[3]; D = J['dur'] or 1.
        if q[1] in s.loop: x = (c % D) / J['dt'] if J['dt'] else 0; return J, int(x) % n, (int(x) + 1) % n, x - int(x)
        x = min(max(c, 0) / J['dt'] if J['dt'] else 0, n - 1); return J, int(x), min(int(x) + 1, n - 1), x - int(x)
    def raw(s, q, n, k, t):
        i = s.idx[q[1]].get((n, k))
        if i is None: return None
        J, a, b, u = s.fr(q, t); A, C = J['frames'][a]['meshes'], J['frames'][b]['meshes']
        if i >= len(A) or not A[i]['vis']: return None
        Ma = np.array(A[i]['m'], 'f8').reshape(4, 4).T; return Ma if i >= len(C) or not C[i]['vis'] else blend(Ma, np.array(C[i]['m'], 'f8').reshape(4, 4).T, u)
    def local(s, n, t, k=0):
        q, p, u = s.at(t); Mb = s.raw(q, n, k, t)
        if p is not None and u < 1: Ma = s.raw(p, n, k, t); Mb = Mb if Ma is None else Ma if Mb is None else blend(Ma, Mb, u)
        if Mb is not None and s.extra: x = s.extra(n, t); Mb = Mb if x is None else Mb @ x
        return Mb
    def M(s, n, t, k=0): L = s.local(n, t, k); return None if L is None else s.path(t) @ L
    def _keys(s, o, n, k, N):
        last = [None]
        def f(t):
            m = s.M(n, t, k)
            if m is None: return (last[0] if last[0] is not None else s.path(t)) @ np.diag([1e-4, 1e-4, 1e-4, 1.])
            last[0] = m; return m
        s.S.move(o, f)
    def _cache(s, o, n, k, N):
        """parts that bend (ears, leaves, cloth): their points for every half picture, in a file Blender streams"""
        d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); f = f'{d}/{s.S.name}_{os.getpid()}_{len(os.listdir(d))}.pc2'; V = []
        def pts(q, t):
            i = s.idx[q[1]].get((n, k))
            if i is None: return None
            J, a, b, u = s.fr(q, t); buf = s.m.clip(q[1])[1]; A = J['frames'][a]['meshes'][i]; C = J['frames'][b]['meshes'][i]
            if 'pos' not in A: Mx = np.array(A['m'], 'f8').reshape(4, 4).T; return s.m.geo(J['meshes'][i]['geo'])[1]['position'] @ Mx[:3, :3].T + Mx[:3, 3]
            p = s.m.arr(buf, A['pos']).reshape(-1, 3); return p if 'pos' not in C else p * (1 - u) + s.m.arr(buf, C['pos']).reshape(-1, 3) * u
        for h in range(-2, 2 * N + 4):
            t = h / 2 / FPS; q, p, u = s.at(t); v = pts(q, t)
            if p is not None and u < 1: w = pts(p, t); v = w if v is None else v if w is None else w * (1 - u) + v * u
            v = np.zeros((len(o.data.vertices), 3)) if v is None else v
            if s.extra:
                x = s.extra(n, t)
                if x is not None: Lm = s.raw(q, n, k, t); X = Lm @ x @ np.linalg.inv(Lm); v = v @ X[:3, :3].T + X[:3, 3]
            m = s.path(t); V.append(bv(v @ m[:3, :3].T + m[:3, 3]).astype('<f4'))
        with open(f, 'wb') as g: g.write(b'POINTCACHE2\0' + np.array([1, len(V[0])], '<i4').tobytes() + np.array([-1., .5], '<f4').tobytes() + np.array([len(V)], '<i4').tobytes()); [g.write(v.tobytes()) for v in V]
        md = o.modifiers.new('cache', 'MESH_CACHE'); md.cache_format = 'PC2'; md.filepath = f; md.frame_start = -2.; md.frame_scale = 2.; md.interpolation = 'LINEAR'; md.forward_axis = 'POS_Y'; md.up_axis = 'POS_Z'; md.deform_mode = 'OVERWRITE'; s.S.temp = getattr(s.S, 'temp', []) + [f]
    def _face(s, bk, rough, gain, sss):
        """Pip's eight faces on one head: a number (which face) picks the picture"""
        F = s.faces or [(-9, 'neutral')]; used = list(dict.fromkeys(f for _, f in F)); S = s.S
        def b(N):
            uv = N('ShaderNodeUVMap', 0); w = N('ShaderNodeValue'); w.name = 'which'; c = None
            for i, f in enumerate(used): t = N('ShaderNodeTexImage', _image=S.img(s.d + '/' + bk['faces'][f]), _interpolation='Cubic', Vector=uv).outputs[0]; c = t if c is None else N.mix(N.math('GREATER_THAN', w.outputs[0], i - .5), c, t)
            c = N('ShaderNodeHueSaturation', 0, Color=c, Saturation=1.06, Value=gain); nb = N('ShaderNodeBump', 0, Strength=.3, Distance=.02, Height=N('ShaderNodeRGBToBW', 0, Color=c)); k = dict(Base_Color=c, Roughness=rough, Specular_IOR_Level=.28, Normal=nb)
            if sss: k.update(Subsurface_Weight=sss, Subsurface_Radius=(.1, .045, .025), Subsurface_Scale=.35)
            return N('ShaderNodeBsdfPrincipled', 0, **k)
        m = S.mat(('face', s.id, id(s)), b); g = lambda t: used.index([f for q, f in F if q <= t + 1e-6][-1] if any(q <= t + 1e-6 for q, _ in F) else F[0][1])
        sock = m.node_tree.nodes['which'].outputs[0]; S.each(sock, g)
        for fc in fcurves(m.node_tree.animation_data): [setattr(kp, 'interpolation', 'CONSTANT') for kp in fc.keyframe_points]
        return m
def blinks(T, seed=1, base='neutral', every=2.6):
    """a face list with natural blinks"""
    r = np.random.default_rng(seed); F = [(-9, base)]; t = r.uniform(.6, 1.6)
    while t < T: F += [(t, 'blink'), (t + .11, base)]; t += r.uniform(.6, 1.4) * every
    return F
