"""The film kit: the game's own places and people, in Blender's film light (Cycles).

Everything here is in the GAME's coordinates: metres, x east, y up, z south, models face +z.
The kit turns them to Blender's (x, -z, y) in one place (`B`).

  S = Stage('s04', seconds=3.38)                 one shot
  L = S.level('windmill-rise', sky='dawn')       a whole level: ground, trees, grass, water, buildings
  P = S.pip([(0,'run',0.)], path)                the two-million-triangle Pip
  S.cam(lambda t: dict(eye=, at=, fov=, focus=, fstop=))
  S.go()                                         reads the command line: --still 1.2 --w 960 --spp 24, or --frames
"""
import bpy, sys, os, json, math, time, numpy as np
sys.dont_write_bytecode = True
from mathutils import Matrix, Vector, Euler, Quaternion
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad')
DUMP = W0 + '/readers/levels/dump/'; MODELS = W0 + '/readers/models/out/all/'; PIPD = W0 + '/readers/models/out/pip_all'; DENSE = W0 + '/readers/models/work/out2/dense_painted.npz'; ART = '/home/user/Pip-the-cartographer-/art/reference/'
sys.path[:0] = [W0 + '/readers/models', W0 + '/readers/levels']
FPS = 24; FW, FH = 1920, 804
B = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); Bi = B.T
def bv(p): p = np.asarray(p, 'f8'); return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
def ss(a, b, x): x = np.clip((np.asarray(x, 'f8') - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def mix(a, b, t): return np.asarray(a) * (1 - t) + np.asarray(b) * t
def lin(c): c = np.asarray(c, 'f8'); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def hexc(h): h = h.lstrip('#'); return lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def curve(keys, t):
    """smooth path through (time, value) keys; value may be a number or a vector. Starts and ends at rest."""
    T = np.array([k[0] for k in keys], 'f8'); V = np.array([np.atleast_1d(k[1]) for k in keys], 'f8'); one = np.ndim(keys[0][1]) == 0
    t = float(np.clip(t, T[0], T[-1])); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; u = (t - T[i]) / h
    m = np.zeros_like(V)
    for k in range(1, len(T) - 1): m[k] = (V[k + 1] - V[k - 1]) / (T[k + 1] - T[k - 1])
    v = (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]
    return float(v[0]) if one else v
def glide(a, b, t, T): """one steady move from a to b over T seconds, no stop at either end (for a camera cut in and out of the move)"""; return mix(a, b, np.clip(t / T, -.1, 1.1))
def wob(t, amp=1., seed=0.):
    """a hand on the camera: slow summed waves, metres-ish, 3 numbers"""
    return amp * np.array([.5 * math.sin(1.13 * t + 1.7 * k + seed) + .3 * math.sin(2.31 * t + 2.9 * k + seed * 1.3) + .13 * math.sin(4.7 * t + 4.1 * k + seed * .7) for k in range(3)])
def yaw_of(d): return math.atan2(d[0], d[2])

class Nodes:
    """short hand for shader nodes"""
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def __call__(s, kind, _out=None, **k):
        n = s.n.new(kind)
        for a, v in list(k.items()):
            if a.startswith('_'): setattr(n, a[1:], v); del k[a]
        for a, v in k.items():
            key = int(a[1:]) if a[0] == 'i' and a[1:].isdigit() else a.replace('_', ' '); sk = n.inputs[key]
            if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.l.new(v, sk)
            else:
                if hasattr(sk, 'default_value'):
                    d = sk.default_value
                    if hasattr(d, '__len__'):
                        v = np.atleast_1d(v)
                        if len(v) == 1: v = np.repeat(v, 3)
                        v = [float(x) for x in v] + ([1.] if len(d) == 4 and len(v) == 3 else [])
                    sk.default_value = v
        return n if _out is None else n.outputs[_out]
    def math(s, op, a, b=0., c=0., clamp=False): return s('ShaderNodeMath', 0, _operation=op, _use_clamp=clamp, i0=a, i1=b, i2=c)
    def vmath(s, op, a, b=(0, 0, 0), out=0, **k): return s('ShaderNodeVectorMath', out, _operation=op, i0=a, i1=b, **k)
    def mix(s, f, a, b, blend='MIX', clamp=True):
        n = s.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend; n.clamp_factor = clamp
        for sk, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket): s.l.new(v, sk)
            elif hasattr(sk.default_value, '__len__'): v = np.atleast_1d(v); v = np.repeat(v, 3) if len(v) == 1 else v; sk.default_value = (*[float(x) for x in v[:3]], 1.)
            else: sk.default_value = float(v)
        return n.outputs[2]
    def step(s, a, b, x): n = s('ShaderNodeMapRange', 0, _interpolation_type='SMOOTHSTEP', Value=x); n = s.n[-1]; n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; return n.outputs[0]
    def attr(s, name, out='Vector', kind='GEOMETRY'): n = s.n.new('ShaderNodeAttribute'); n.attribute_name = name; n.attribute_type = kind; return n.outputs[out]
    def noise(s, vec, scale, detail=2., rough=.5, w=None, out='Fac'):
        n = s.n.new('ShaderNodeTexNoise'); n.noise_dimensions = '3D' if w is None else '4D'; s.l.new(vec, n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        if w is not None: (s.l.new(w, n.inputs['W']) if isinstance(w, bpy.types.NodeSocket) else setattr(n.inputs['W'], 'default_value', w))
        return n.outputs[0 if out == 'Fac' else 1]
    def xyz(s, v): n = s('ShaderNodeSeparateXYZ', i0=v); return n.outputs
    def vec(s, x, y, z): return s('ShaderNodeCombineXYZ', 0, i0=x, i1=y, i2=z)

SKIES = {   # sun: direction (game axes), colour, strength (sun lamp), size; sky: zenith, middle, horizon; haze: colour away from / toward the sun, metres to 63 %, start, height
    'dawn':   dict(sun=(-.82, .27, .50), sunc=(1., .56, .24), suni=8.5, size=1.0, top=(.045, .15, .46), mid=(.22, .38, .62), hor=(.95, .55, .30), glow=(1., .52, .20), glowk=1.6, haze=(.27, .36, .54), hazes=(1.15, .60, .28), hazed=560, haze0=45, hazeh=70, sky=.80),
    'day':    dict(sun=(-.52, .62, .58), sunc=(1., .84, .62), suni=5.2, size=.8, top=(.045, .20, .62), mid=(.18, .44, .82), hor=(.62, .78, .90), glow=(1., .85, .6), glowk=.7, haze=(.48, .66, .86), hazes=(.95, .86, .72), hazed=520, haze0=50, hazeh=90, sky=1.),
    'cove':   dict(sun=(-.62, .46, .40), sunc=(1., .76, .47), suni=5.6, size=.9, top=(.03, .20, .60), mid=(.16, .50, .82), hor=(.75, .82, .80), glow=(1., .78, .45), glowk=1.0, haze=(.45, .68, .82), hazes=(1.1, .86, .58), hazed=430, haze0=40, hazeh=80, sky=1.),
    'mist':   dict(sun=(.62, .26, -.60), sunc=(1., .74, .52), suni=3.6, size=2.2, top=(.20, .33, .52), mid=(.50, .60, .68), hor=(.95, .80, .68), glow=(1., .74, .5), glowk=1.0, haze=(.60, .68, .74), hazes=(1.1, .86, .68), hazed=130, haze0=14, hazeh=34, sky=.9),
    'amber':  dict(sun=(-.70, .30, -.42), sunc=(1., .54, .22), suni=6.2, size=1.2, top=(.22, .24, .42), mid=(.78, .46, .34), hor=(1.3, .66, .26), glow=(1., .5, .16), glowk=1.7, haze=(.80, .46, .26), hazes=(1.5, .74, .28), hazed=240, haze0=18, hazeh=70, sky=.9),
    'cave':   dict(sun=(.1, .98, .1), sunc=(.45, .65, 1.), suni=.10, size=6., top=(.004, .008, .022), mid=(.006, .014, .034), hor=(.010, .030, .060), glow=(0, 0, 0), glowk=0., haze=(.010, .034, .066), hazes=(.010, .034, .066), hazed=130, haze0=10, hazeh=50, sky=1.),
    'night':  dict(sun=(.50, .55, -.55), sunc=(.50, .66, 1.), suni=.9, size=1., top=(.004, .010, .034), mid=(.012, .030, .075), hor=(.045, .085, .15), glow=(.3, .45, .8), glowk=.15, haze=(.030, .055, .105), hazes=(.05, .09, .16), hazed=420, haze0=30, hazeh=90, sky=1.),
}

def seat():
    """only two pictures are drawn at once on this computer (memory, four processors): waits for a free seat"""
    import fcntl
    os.makedirs(W0 + '/film', exist_ok=True); n = int(os.environ.get('SEATS', 2)); t = time.time(); F = [open(f'{W0}/film/seat{i}.lock', 'w') for i in range(n)]
    while True:
        for f in F:
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); print(f'seat after {time.time() - t:.0f} s', flush=True); return f
            except OSError: pass
        time.sleep(.5)
class Stage:
    def __init__(s, name, seconds=None, sky='day', w=FW, h=FH, **skyk):
        s.seat = None if os.environ.get('NOSEAT') else seat(); import cutlist; seconds = seconds or cutlist.seconds(name); s.start = cutlist.start(name) if any(q[0] == name for q in cutlist.SHOTS) else 0.
        s.name, s.T = name, seconds; s.t0 = time.time(); s.hooks = []; s.mats = {}; s.imgs = {}; s.levels = {}; s.actors = []
        bpy.ops.wm.read_factory_settings(use_empty=True); c = s.sc = bpy.context.scene; c.render.engine = 'CYCLES'; c.render.fps = FPS; c.frame_start = 0; c.frame_end = max(1, round(seconds * FPS))
        s.w, s.h = w, h; y = c.cycles; y.device = 'CPU'; y.use_denoising = True; y.denoiser = 'OPENIMAGEDENOISE'; y.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; y.denoising_prefilter = 'FAST'; y.denoising_quality = 'HIGH'
        y.use_adaptive_sampling = True; y.adaptive_threshold = .03; y.adaptive_min_samples = 8; y.samples = 24; y.max_bounces = 4; y.diffuse_bounces = 2; y.glossy_bounces = 2; y.transmission_bounces = 3; y.transparent_max_bounces = 12; y.volume_bounces = 0
        y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect = 4; y.sample_clamp_direct = 0; y.seed = 7; y.use_light_tree = True; y.blur_glossy = 1.
        c.render.use_persistent_data = True; c.render.use_motion_blur = True; c.render.motion_blur_shutter = .5; c.render.film_transparent = False; c.view_settings.view_transform = 'Raw'; c.sequencer_colorspace_settings.name = 'Linear Rec.709'
        s.root = c.collection; s.lib = bpy.data.collections.new('library'); s.fogg = s._fog(); s.sky(sky, **skyk)
    # ---------------------------------------------------------------- air and light
    def _fog(s):
        g = bpy.data.node_groups.new('air', 'ShaderNodeTree'); g.interface.new_socket('S', in_out='INPUT', socket_type='NodeSocketShader'); th = g.interface.new_socket('Thin', in_out='INPUT', socket_type='NodeSocketFloat'); th.default_value = 1.; g.interface.new_socket('S', in_out='OUTPUT', socket_type='NodeSocketShader'); N = Nodes(g); I, O = N('NodeGroupInput'), N('NodeGroupOutput')
        s.f = {}
        def val(k, v=0.): n = N('ShaderNodeValue'); n.outputs[0].default_value = v; s.f[k] = n.outputs[0]; return n.outputs[0]
        def col(k): n = N('ShaderNodeCombineXYZ'); s.f[k] = n; return n.outputs[0]
        geo = N('ShaderNodeNewGeometry'); d = N('ShaderNodeCameraData').outputs['View Distance']; lp = N('ShaderNodeLightPath'); z = N.xyz(geo.outputs['Position'])[2]
        f = N.math('SUBTRACT', 1, N.math('EXPONENT', N.math('MULTIPLY', N.math('MULTIPLY', N.math('DIVIDE', N.math('MAXIMUM', N.math('SUBTRACT', d, val('near')), 0), val('dist')), I.outputs[1]), -1)))
        low = N.math('EXPONENT', N.math('MULTIPLY', N.math('MAXIMUM', N.math('DIVIDE', N.math('SUBTRACT', z, val('z0')), val('h')), 0), -1)); f = N.math('MULTIPLY', f, N.math('ADD', N.math('MULTIPLY', low, .72), .28)); f = N.math('MULTIPLY', f, val('max', 1.))
        k = N.math('POWER', N.math('MAXIMUM', N.math('MULTIPLY', N.vmath('DOT_PRODUCT', geo.outputs['Incoming'], col('sun'), 1), -1), 0), 6.); c = N.mix(k, col('a'), col('b')); vis = N.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']); f = N.math('MULTIPLY', f, vis)
        m = N('ShaderNodeMixShader', i0=f); g.links.new(I.outputs[0], m.inputs[1]); g.links.new(N('ShaderNodeEmission', 0, Color=c), m.inputs[2]); g.links.new(m.outputs[0], O.inputs[0]); return g
    def sky(s, name='day', **over):
        """sets sun, sky and air. over: any entry of SKIES[name], e.g. sun=(x,y,z), hazed=200, suni=3"""
        k = s.k = {**SKIES[name], **over}; f = s.f; d = np.array(k['sun'], 'f8'); d /= np.linalg.norm(d); s.sundir = d; b = bv(d)
        for q, v in (('near', k['haze0']), ('dist', k['hazed']), ('z0', k.get('hazez', 0)), ('h', k['hazeh']), ('max', k.get('hazemax', .96))): f[q].default_value = v
        for q, v in (('sun', b), ('a', k['haze']), ('b', k['hazes'])):
            for i in range(3): f[q].inputs[i].default_value = float(v[i])
        if not hasattr(s, 'sun'): L = bpy.data.lights.new('sun', 'SUN'); s.sun = bpy.data.objects.new('sun', L); s.root.objects.link(s.sun)
        L = s.sun.data; L.color = k['sunc']; L.energy = k['suni']; L.angle = math.radians(k['size']); s.sun.rotation_mode = 'QUATERNION'; s.sun.rotation_quaternion = Vector(b).to_track_quat('Z', 'Y')
        w = bpy.data.worlds.new('sky'); s.sc.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); N = Nodes(w.node_tree); s.wn = N; v = N('ShaderNodeNewGeometry').outputs['Incoming']; v = N.vmath('SCALE', v, Scale=-1.); z = N.xyz(v)[2]
        c = N.mix(N.step(0, .30, z), k['hor'], k['mid']); c = N.mix(N.step(.10, .85, z), c, k['top']); sd = N.math('MAXIMUM', N.vmath('DOT_PRODUCT', v, b, 1), 0)
        hz = N.mix(N.math('POWER', sd, 6.), k['haze'], k['hazes']); c = N.mix(N.math('MULTIPLY', N.step(.16, -.01, z), .85), c, hz)
        g = N.math('ADD', N.math('MULTIPLY', N.math('POWER', sd, 9.), .22 * k['glowk']), N.math('MULTIPLY', N.math('POWER', sd, 160.), 1.1 * k['glowk'])); g = N.math('ADD', g, N.math('MULTIPLY', N.step(.99985, .99995, sd), k.get('disc', 0.)))
        s.skycol = c = N.mix(1., c, N.vmath('SCALE', N.vec(*k['glow']), Scale=g), 'ADD'); bg = N('ShaderNodeBackground', 0, Color=c, Strength=k['sky']); s.bg = bg.node; N('ShaderNodeOutputWorld', i0=bg)
    def stars(s, strength=1., seed=0):
        """stars on the upper sky (night, cave ceilings of light)"""
        N = s.wn; v = N.vmath('SCALE', N('ShaderNodeNewGeometry').outputs['Incoming'], Scale=-1.); q = N('ShaderNodeTexVoronoi', _feature='F1', Vector=N.vmath('ADD', N.vmath('SCALE', v, Scale=140.), (seed, 0, 0)), Scale=1.); r = N.xyz(q.outputs['Color'])
        a = N.math('MULTIPLY', N.step(.11, .0, q.outputs['Distance']), N.math('POWER', r[0], 9.)); band = N.step(.42, .72, N.noise(v, 2.2, 5., .6)); a = N.math('MULTIPLY', a, strength * 9); up = N.step(.02, .3, N.xyz(v)[2]); a = N.math('MULTIPLY', a, up)
        milk = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', band, up), .5 * strength), (0, 0, 0), (.030, .045, .11)); star = N.vmath('SCALE', N.mix(r[1], (.6, .75, 1.), (1., .85, .7)), Scale=a); c = N.mix(1., N.mix(1., s.skycol, star, 'ADD'), milk, 'ADD'); N.l.new(c, s.bg.inputs['Color']); s.skycol = c
    # ---------------------------------------------------------------- materials
    def img(s, path, cs='sRGB'):
        if path not in s.imgs: im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = cs; s.imgs[path] = im
        return s.imgs[path]
    def mat(s, key, build, thin=1.):
        """build(N) returns a shader socket; the air is put over it"""
        if key in s.mats: return s.mats[key]
        m = bpy.data.materials.new(str(key)[:50]); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); r = build(N); disp = None
        if isinstance(r, tuple): r, disp = r
        g = N('ShaderNodeGroup'); g.node_tree = s.fogg; g.inputs[1].default_value = thin; N.l.new(r, g.inputs[0]); o = N('ShaderNodeOutputMaterial'); N.l.new(g.outputs[0], o.inputs[0]); s.mats[key] = m; m['fog'] = 1; m.cycles.emission_sampling = 'NONE'; return m
    def paint(s, path, flip=False, rough=.82, spec=.25, emit=None, emitk=1., tint=None, bump=.25, sss=0., leaf=0., alpha=False, metal=0., pixel=False, sat=1.06, gain=1.):
        """a baked picture on a faceted model; emit = its glow picture; leaf = light through thin things"""
        def b(N):
            uv = N('ShaderNodeUVMap', 0)
            if flip: uv = N('ShaderNodeMapping', 0, Vector=uv, Scale=(1, -1, 1), Location=(0, 1, 0))
            t = N('ShaderNodeTexImage', _image=s.img(path), _interpolation='Closest' if pixel else 'Linear', Vector=uv); c = t.outputs[0]
            if tint == 'inst': c = N.mix(1., c, N.attr('tint', 'Color'), 'MULTIPLY')
            elif tint is not None: c = N.mix(1., c, tint, 'MULTIPLY')
            c = N('ShaderNodeHueSaturation', 0, Color=c, Saturation=sat, Value=gain); k = dict(Base_Color=c, Roughness=rough, Specular_IOR_Level=spec, Metallic=metal)
            if bump: k['Normal'] = N('ShaderNodeBump', 0, Strength=bump, Distance=.02, Height=N('ShaderNodeRGBToBW', 0, Color=c))
            if sss: k.update(Subsurface_Weight=sss, Subsurface_Radius=(.12, .05, .03), Subsurface_Scale=.5)
            if emit: e = N('ShaderNodeTexImage', _image=s.img(emit), Vector=uv); k.update(Emission_Color=e.outputs[0], Emission_Strength=emitk)
            sh = N('ShaderNodeBsdfPrincipled', 0, **k)
            if leaf: sh = N('ShaderNodeMixShader', 0, i0=leaf, i1=sh, i2=N('ShaderNodeBsdfTranslucent', 0, Color=N('ShaderNodeHueSaturation', 0, Color=c, Saturation=1.15, Value=1.35)))
            if alpha: sh = N('ShaderNodeMixShader', 0, i0=t.outputs[1], i1=N('ShaderNodeBsdfTransparent', 0), i2=sh)
            return sh
        return s.mat((path, flip, rough, spec, emit, emitk, str(tint), bump, sss, leaf, alpha, metal, pixel, sat, gain), b)
    def plain(s, col, rough=.8, emit=0., spec=.3, metal=0., leaf=0., ecol=None):
        def b(N):
            sh = N('ShaderNodeBsdfPrincipled', 0, Base_Color=col, Roughness=rough, Specular_IOR_Level=spec, Metallic=metal, Emission_Color=ecol if ecol is not None else col, Emission_Strength=emit)
            return N('ShaderNodeMixShader', 0, i0=leaf, i1=sh, i2=N('ShaderNodeBsdfTranslucent', 0, Color=col)) if leaf else sh
        return s.mat(('plain', tuple(np.round(np.atleast_1d(col).astype(float), 4)), rough, emit, spec, metal, leaf, str(ecol)), b)
    def vcol(s, name='color', rough=.85, spec=.25, sss=0., gain=1., srgb=False, leaf=0., inst=False, sat=1.05, bump=0.):
        """the colour is written on the model's own corners (the dense sculpts)"""
        def b(N):
            c = N.attr(name, 'Color')
            if inst: c = N.mix(1., c, N.attr('tint', 'Color'), 'MULTIPLY')
            c = N('ShaderNodeHueSaturation', 0, Color=c, Saturation=sat, Value=gain); k = dict(Base_Color=c, Roughness=rough, Specular_IOR_Level=spec)
            if sss: k.update(Subsurface_Weight=sss, Subsurface_Radius=(.10, .045, .025), Subsurface_Scale=.35)
            if bump: k['Normal'] = N('ShaderNodeBump', 0, Strength=bump, Distance=.01, Height=N.noise(N('ShaderNodeTexCoord').outputs['Object'], 60., 3.))
            sh = N('ShaderNodeBsdfPrincipled', 0, **k); return N('ShaderNodeMixShader', 0, i0=leaf, i1=sh, i2=N('ShaderNodeBsdfTranslucent', 0, Color=c)) if leaf else sh
        return s.mat(('vcol', name, rough, spec, sss, gain, leaf, inst, sat, bump), b)
    def light_mat(s, col, k=1., soft=False, fog=False):
        """pure light, seen through: beams, sparks, halos. soft: fades at the edges of a UV 0..1 card"""
        key = ('light', tuple(np.round(col, 3)), k, soft)
        if key in s.mats: return s.mats[key]
        m = bpy.data.materials.new('light'); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); a = k
        if soft:
            u = N.xyz(N('ShaderNodeUVMap', 0))
            if soft == 'beam': e = N.math('MULTIPLY', N.step(0, .5, N.math('SUBTRACT', .5, N.math('ABSOLUTE', N.math('SUBTRACT', u[0], .5)))), N.math('MULTIPLY', N.step(0, .25, u[1]), N.step(1, .3, u[1])))
            else: r = N.vmath('LENGTH', N.vmath('SUBTRACT', N('ShaderNodeUVMap', 0), (.5, .5, 0)), out=1); e = N.math('POWER', N.step(.5, 0., r), 2.)
            a = N.math('MULTIPLY', e, k)
        o = N('ShaderNodeAddShader', i0=N('ShaderNodeBsdfTransparent', 0), i1=N('ShaderNodeEmission', 0, Color=col, Strength=a)); N('ShaderNodeOutputMaterial', i0=o.outputs[0]); m.cycles.emission_sampling = 'NONE'; s.mats[key] = m; return m
    # ---------------------------------------------------------------- meshes
    def mesh(s, name, P, T, mats=(), uv=None, col=None, attrs=None, smooth=False, mi=None, blender=False, link=True, colname='color'):
        """P (n,3) game coordinates, T (k,3); uv per corner (k,3,2) or per point; col per point linear"""
        P = np.asarray(P, 'f4') if blender else bv(P).astype('f4'); T = np.asarray(T, 'i4'); m = bpy.data.meshes.new(name); m.vertices.add(len(P)); m.vertices.foreach_set('co', P.ravel()); m.loops.add(T.size); m.loops.foreach_set('vertex_index', T.ravel()); m.polygons.add(len(T)); m.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype='i4'))
        if uv is not None: uv = np.asarray(uv, 'f4'); uv = uv[T] if uv.ndim == 2 else uv; l = m.uv_layers.new(name='uv'); l.data.foreach_set('uv', uv.reshape(-1))
        if col is not None: c = np.ones((len(P), 4), 'f4'); c[:, :3] = np.asarray(col)[:, :3]; a = m.attributes.new(colname, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel())
        for k, v in (attrs or {}).items():
            v = np.asarray(v, 'f4')
            if v.ndim == 1: a = m.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', v)
            else: a = m.attributes.new(k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v[:, :3].ravel())
        for q in mats: m.materials.append(q)
        if mi is not None: m.polygons.foreach_set('material_index', np.asarray(mi, 'i4'))
        m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.full(len(T), bool(smooth))); o = bpy.data.objects.new(name, m)
        if link: s.root.objects.link(o)
        return o
    def scatter(s, name, objs, pos, yaw=None, scale=1., idx=None, tint=None, M=None, euler=None):
        """many copies of one or several library models. pos (n,3) game. tint (n,3) linear. M (n,4,4): full game matrices instead"""
        if M is not None:
            Mb = B @ M @ Bi; L, Q, Sx = [], [], []
            for q in Mb: l, r, c = Matrix(q.tolist()).decompose(); L.append(l); Q.append(r.to_euler()); Sx.append(c)
            loc, rot, scl = np.array(L), np.array(Q), np.array(Sx); n = len(loc)
        else:
            loc = bv(pos); n = len(loc); rot = np.zeros((n, 3)); scl = np.ones((n, 3)) * np.reshape(scale, (-1, 1) if np.ndim(scale) == 1 else (-1, np.shape(scale)[-1]) if np.ndim(scale) == 2 else 1)
            if euler is not None: rot = np.asarray(euler)
            elif yaw is not None: rot[:, 2] = yaw
        col = bpy.data.collections.new('lib ' + name); s.lib.children.link(col)
        for i, o in enumerate(objs):
            o.name = f'{i:03d} {name}'
            for c in list(o.users_collection): c.objects.unlink(o)
            col.objects.link(o)
        m = bpy.data.meshes.new(name); m.vertices.add(n); m.vertices.foreach_set('co', loc.astype('f4').ravel())
        for k, v in (('rot', rot), ('scl', scl), ('tint', tint if tint is not None else np.ones((n, 3)))): a = m.attributes.new(k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(v, 'f4').ravel())
        a = m.attributes.new('idx', 'INT', 'POINT'); a.data.foreach_set('value', np.asarray(idx if idx is not None else np.zeros(n), 'i4')); o = bpy.data.objects.new(name, m); s.root.objects.link(o)
        g = bpy.data.node_groups.new('scatter ' + name, 'GeometryNodeTree'); g.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry'); I, O = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        ci = g.nodes.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip = g.nodes.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True
        def at(nm, ty): q = g.nodes.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs['Name'].default_value = nm; return q.outputs['Attribute']
        e = g.nodes.new('FunctionNodeEulerToRotation'); g.links.new(at('rot', 'FLOAT_VECTOR'), e.inputs[0]); L = g.links.new; L(I.outputs[0], ip.inputs['Points']); L(ci.outputs[0], ip.inputs['Instance']); L(at('idx', 'INT'), ip.inputs['Instance Index']); L(e.outputs[0], ip.inputs['Rotation']); L(at('scl', 'FLOAT_VECTOR'), ip.inputs['Scale']); L(ip.outputs[0], O.inputs[0])
        md = o.modifiers.new('scatter', 'NODES'); md.node_group = g; return o
    def plant(s, name, objs, pos, yaw, scale, idx=None, tint=None, chunk=None):
        """like scatter, but written out as one big mesh: much faster to draw when the copies overlap (grass, woods).
        The library models must share the kind of colour they use; each keeps its material. Per copy colour = `tint` attribute"""
        idx = np.zeros(len(pos), int) if idx is None else np.asarray(idx).astype(int); tint = np.ones((len(pos), 3)) if tint is None else tint; P, T, U, C, K, MI, mats, n = [], [], [], [], [], [], [], 0; loc = bv(pos); c, q = np.cos(yaw), np.sin(yaw); scale = np.broadcast_to(scale, (len(pos),))
        for k, o in enumerate(objs):
            j = np.where(idx == k)[0]; m = o.data
            if not len(j): continue
            v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', t); t = t.reshape(-1, 3); mi = np.empty(len(t), 'i4'); m.polygons.foreach_get('material_index', mi)
            V = np.empty((len(j), len(v), 3), 'f4'); V[..., 0] = (c[j, None] * v[None, :, 0] - q[j, None] * v[None, :, 1]) * scale[j, None] + loc[j, None, 0]; V[..., 1] = (q[j, None] * v[None, :, 0] + c[j, None] * v[None, :, 1]) * scale[j, None] + loc[j, None, 1]; V[..., 2] = v[None, :, 2] * scale[j, None] + loc[j, None, 2]
            P.append(V.reshape(-1, 3)); T.append((t[None] + (np.arange(len(j)) * len(v))[:, None, None] + n).reshape(-1, 3)); n += len(j) * len(v); K.append(np.repeat(tint[j], len(v), 0)); MI.append(np.tile(mi + len(mats), len(j))); mats += list(m.materials)
            if m.uv_layers: u = np.empty(len(m.loops) * 2, 'f4'); m.uv_layers[0].data.foreach_get('uv', u); U.append(np.tile(u.reshape(-1, 3, 2), (len(j), 1, 1)))
            for a in m.color_attributes: w = np.empty(len(v) * 4, 'f4'); a.data.foreach_get('color', w); C.append((a.name, np.tile(w.reshape(-1, 4)[:, :3], (len(j), 1))))
        return s.mesh(name, np.concatenate(P), np.concatenate(T), mats, uv=np.concatenate(U) if U else None, col=np.concatenate([x[1] for x in C]) if C else None, colname=C[0][0] if C else 'color', attrs={'tint': np.concatenate(K)}, mi=np.concatenate(MI), blender=True)
    # ---------------------------------------------------------------- levels
    def level(s, name, keep=None, drop=('pip',), forest=1., grass=1., offset=(0, 0, 0), water=True):
        import level as LV; L = LV.Level(s, name, keep, drop, forest, grass, water); s.levels[name] = L; return L
    # ---------------------------------------------------------------- camera
    def cam(s, f, clip=(.05, 9000)):
        """f(t) -> dict(eye, at, fov (across the wide side, degrees), focus (metres or a point), fstop, roll (degrees))"""
        ca = bpy.data.cameras.new('cam'); o = s.camo = bpy.data.objects.new('cam', ca); s.root.objects.link(o); s.sc.camera = o; ca.clip_start, ca.clip_end = clip; ca.sensor_width = 36; o.rotation_mode = 'QUATERNION'; s.camf = f; ca.dof.use_dof = True; pq = None
        for fr in range(-1, s.sc.frame_end + 2):
            c = f(fr / FPS); e, a = bv(c['eye']), bv(c['at']); q = Vector(a - e).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(c.get('roll', 0.)))
            if pq is not None and pq.dot(q) < 0: q.negate()
            pq = q.copy(); o.location = e; o.rotation_quaternion = q; ca.lens = 18 / math.tan(math.radians(c['fov']) / 2); fo = c.get('focus', None); fo = np.linalg.norm(a - e) if fo is None else (np.linalg.norm(bv(fo) - e) if np.ndim(fo) else fo); ca.dof.focus_distance = float(fo); ca.dof.aperture_fstop = c.get('fstop', 8.)
            o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr); ca.keyframe_insert('lens', frame=fr); ca.dof.keyframe_insert('focus_distance', frame=fr); ca.dof.keyframe_insert('aperture_fstop', frame=fr)
        for idb in (o, ca): linear(idb)
        return o
    def lamp(s, pos, col=(1, .7, .4), power=100., r=.15, f=None):
        """a small round light. pos may be a function of t; f(t) = its strength"""
        L = bpy.data.lights.new('lamp', 'POINT'); L.color = col; L.energy = power; L.shadow_soft_size = r; o = bpy.data.objects.new('lamp', L); s.root.objects.link(o); pf = pos if callable(pos) else (lambda t: pos)
        if callable(pos) or f:
            for fr in range(-1, s.sc.frame_end + 2):
                o.location = bv(pf(fr / FPS)); o.keyframe_insert('location', frame=fr)
                if f: L.energy = power * float(f(fr / FPS)); L.keyframe_insert('energy', frame=fr)
            linear(o); linear(L)
        else: o.location = bv(pos)
        return o
    def area(s, pos, at, size=2., col=(1, 1, 1), power=100.):
        L = bpy.data.lights.new('area', 'AREA'); L.color = col; L.energy = power; L.size = size; o = bpy.data.objects.new('area', L); s.root.objects.link(o); o.location = bv(pos); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(bv(np.array(at) - np.array(pos))).to_track_quat('-Z', 'Y'); o.visible_camera = False; return o
    # ---------------------------------------------------------------- moving things
    def move(s, o, f, scale=True):
        """f(t) -> 4x4 GAME matrix; every picture gets its own key (straight between them, so motion blur is right)"""
        o.rotation_mode = 'QUATERNION'; pq = None
        for fr in range(-1, s.sc.frame_end + 2):
            l, q, c = Matrix((B @ f(fr / FPS) @ Bi).tolist()).decompose()
            if pq is not None and pq.dot(q) < 0: q.negate()
            pq = q.copy(); o.location, o.rotation_quaternion, o.scale = l, q, c; o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr)
            if scale: o.keyframe_insert('scale', frame=fr)
        linear(o); return o
    def each(s, sock, f):
        """a number inside a material (sock.default_value) that changes with time"""
        for fr in range(-1, s.sc.frame_end + 2): sock.default_value = float(f(fr / FPS)); sock.keyframe_insert('default_value', frame=fr)
        linear(sock.id_data)
    # ---------------------------------------------------------------- drawing
    def setup(s, w=None, spp=24, thr=.03):
        c = s.sc; w = w or s.w; c.render.resolution_x = w; c.render.resolution_y = int(round(w * s.h / s.w / 2)) * 2; c.render.resolution_percentage = 100; c.cycles.samples = spp; c.cycles.adaptive_threshold = thr
        im = c.render.image_settings; im.file_format = 'OPEN_EXR'; im.color_mode = 'RGB'; im.color_depth = '16'; im.exr_codec = 'DWAA'
    def draw(s, t, out): f = t * FPS; s.sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f)); s.sc.render.filepath = out; a = time.time(); bpy.ops.render.render(write_still=True); return time.time() - a
    def go(s, argv=None):
        """--still 0.5,1.7 [--w 960 --spp 16]        stills to $OUT/stills/<shot>_<t>.jpg
           --frames [--from a --to b --every n]     the film's pictures to $OUT/frames/<shot>/NNNN.exr, resumable"""
        import argparse; p = argparse.ArgumentParser(); p.add_argument('--still'); p.add_argument('--frames', action='store_true'); p.add_argument('--w', type=int); p.add_argument('--spp', type=int, default=0); p.add_argument('--thr', type=float, default=.03); p.add_argument('--from', type=int, default=0, dest='a'); p.add_argument('--to', type=int, default=10 ** 6, dest='b'); p.add_argument('--every', type=int, default=1); p.add_argument('--out', default=W0 + '/film'); p.add_argument('--threads', type=int, default=0); p.add_argument('--tag', default=''); p.add_argument('--keep', action='store_true')
        a = p.parse_args(argv); [h() for h in s.hooks]; sys.stdout.flush(); print(f'{s.name}: built in {time.time() - s.t0:.1f} s', flush=True); import post
        a.threads = a.threads or (2 if a.still and not os.environ.get('NOSEAT') else 0)
        if a.threads: s.sc.render.threads_mode = 'FIXED'; s.sc.render.threads = a.threads
        if a.still:
            os.makedirs(a.out + '/stills', exist_ok=True); s.setup(a.w or 960, a.spp or 16, a.thr)
            for t in a.still.split(','): f = f'{a.out}/stills/{s.name}{a.tag}_{float(t):05.2f}'; d = s.draw(float(t), f + '.exr'); post.still(f + '.exr', f + '.jpg', s.name, float(t)); a.keep or os.remove(f + '.exr'); print(f'{f}.jpg  {d:.1f} s', flush=True)
        if a.frames:
            d = f'{a.out}/frames/{s.name}{a.tag}'; os.makedirs(d, exist_ok=True); s.setup(a.w or s.w, a.spp or 24, a.thr); n = round(s.T * FPS)
            for i in range(a.a, min(n, a.b), a.every):
                f = f'{d}/{i:04d}.exr'
                if os.path.exists(f): continue
                try: os.close(os.open(f + '.lock', os.O_CREAT | os.O_EXCL))
                except FileExistsError: continue
                try: q = s.draw(i / FPS, f'{d}/part_{i:04d}.exr'); os.replace(f'{d}/part_{i:04d}.exr', f); print(f'{s.name} {i}/{n} {q:.1f} s', flush=True)
                finally: os.remove(f + '.lock')
        for f in getattr(s, 'temp', []): os.path.exists(f) and os.remove(f)
def linear(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return
    for fc in fcurves(ad):
        n = len(fc.keyframe_points); fc.keyframe_points.foreach_set('interpolation', np.full(n, 1, 'i4')); fc.update()
def fcurves(ad):
    act = ad.action
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    return [fc for la in act.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]
def TRS(p=(0, 0, 0), yaw=0., pitch=0., roll=0., s=1.):
    """a game matrix: turn (yaw about up, 0 = facing +z), tilt, size, place"""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); X = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Z = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Y @ X @ Z * np.reshape(s, (1, -1)); M[:3, 3] = p; return M
def run(shots):
    """python file.py <shot> [--still .. | --frames ..]      shots: name -> (function, sky)"""
    n = sys.argv.pop(1); f, sky = shots[n]; S = Stage(n, sky=sky); f(S); S.go()
