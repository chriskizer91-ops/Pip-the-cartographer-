"""The world of bare paper, and how land rises out of it.            from paperworld import *

    from filmkit import *; from sets import *; from paperworld import *

1  THE BLANK SHEET            S = Stage('g3', sky='blank')      (this file adds the mood 'blank': pearly cream, one low warm sun)
     W = blank(S, flat=[(0, 0), (60, -40)], width=16)           hills and dunes of folded cream paper; flat along the path you give
     W.y(x, z)                                                  height for feet (always use this; exact)
     W = blank(S, edge=((x, z), (nx, nz)))                      the world ends in a torn edge on the line through (x, z); (nx, nz) points out into nothing
     blank(..., hills=70, cards=160, near=[(x,z,r)])            how many folded mountains, how many cut-out trees; keep `near` free of them
     folded(S, [(x, y, z, r, h), ..], eye=(x, z))               single folded mountains wherever you want them
     paper_mat(S, ink=1., col=PAPER)                            the parchment itself, for any object: fibres, stains, creases, pen hatching on the shadow side
     cards(S, [(x, y, z, yaw, size)], kinds=['pine','round','grove','hump','peak','bush'])   ink drawings cut out of paper and stood up

2  A FRONT: when does the change pass a place?   when(x, z) -> second of film time inside the shot (arrays in, arrays out); inf = never
     F = Front(S, when, edge=.02, clock=None)                   edge = width of the golden line in seconds (metres / speed of the front)
     F = Front(S, circle((x, z), [(0, 0), (.4, 14), (2., 60)])) a ring: (time, radius) keys          line((x,z), (dx,dz), speed, t0) = a straight front
     clock(t) -> front time: bend time for slow motion.         F.flakes(n, center, r, y, skip=fn) = bits of gold and paper that fly up where the front passes

3  LAND THAT RISES            L = rising(S, 'windmill-rise', F, forest=.4, grass=.4, see=lambda x, z: ...)
     the level lies flat as its own inked map; where the front passes, hills fold up (little overshoot, settle), trees and houses swing
     up like a pop-up book as white paper, then colour runs up them. L.y(x, z) = the finished height; L.yt(x, z, t) = the height at time t.
     S.mapsat = .45 (set before rising) = how much colour the flat map still has: 0 ink on cream, 1 the full painted map
     see(x, z) -> bool: trees and grass outside are left away (speed!).   F.skin(mat, when=2.1) makes any other material change at one moment.
     F.sink(obj, piv)                                           the opposite: a paper thing goes down into the ground there
     F.rise(obj, piv, when=..)                                  lets any mesh you built pop up round piv (n,3 or one point, game metres)
     W = blank(S, front=F)                                      the blank ground itself turns to meadow where the front has passed

4  PLANTS                     meadow(S, F, W.y, center, r, n=6000, skip=fn)  grass, clover and flowers that spring up with the front
     wood(S, F, W.y, [(x, z, 'oak', size), ...])                game trees (oak birch pine bush fern willow boulder rock) that swing up with it

5  THE TRAIL                  trail(S, path, 0, 3.4, W.y)       path(t) -> TRS matrix or (x, z). At every footfall a round of green opens and grass, clover
                                                                and flowers bloom.  every=.30 s between steps, phase = time of the first, r = 1.5 m, dens
     footfalls: give falls=[(t, x, z), ...] when you know them better.

6  THE SHOCK                  ring(S, (x, z), R, y=W.y, k=lambda t: 6)      R(t) metres: a ring of light running over the ground

7  THE BRASS PIN              A = pin(S, lambda t: TRS((x, y, z)), stones=None)        pole, knob, red pennant, spike

8  LIGHT OF THE PAPER WORLD   sunk(S, lambda t: k) dims or lifts the sun.  skyfade(S, 'blank', lambda t: k)      call after S.sky(..): the sky and air of another mood where k = 1, of the set mood where k = 0

Speed: a rising level about 7-12 s a picture at 1280. Only one Front per rising level; several Fronts in one shot are fine.
"""
import bpy, os, json, numpy as np
from filmkit import *
from sets import fbm, ico, deform, drift
import filmkit
WORK = W0 + '/film/paper'
PAPER = (.78, .665, .475); WHITE = (.90, .84, .71); INK = (.060, .032, .018); GOLD = (1., .56, .13)
SKIES['blank'] = dict(sun=(-.80, .235, -.36), sunc=(1., .72, .43), suni=8.2, size=1.2, top=(.30, .36, .46), mid=(.60, .60, .58), hor=(1.0, .84, .62), glow=(1., .66, .34), glowk=1.0, haze=(.64, .61, .57), hazes=(1.35, .98, .62), hazed=330, haze0=22, hazeh=46, sky=.66)
# =============================================================================================== paper
def paper_nodes(N, base, ink=1., hatch=1., contour=0., grid=0., sun=(-.8, .4), near=1., sp=1.):
    """parchment over a colour (socket or rgb). returns (colour, height for a bump)"""
    P = N('ShaderNodeNewGeometry').outputs['Position']; Ng = N('ShaderNodeNewGeometry').outputs['True Normal']; M = lambda *a: N.math(*a); d = N('ShaderNodeCameraData').outputs['View Distance']
    f1 = N.noise(N.vmath('MULTIPLY', P, (2.2, 21., 21.)), 1., 4., .62); f2 = N.noise(N.vmath('MULTIPLY', P, (17., 1.9, 17.)), 1., 4., .62); fib = M('ADD', M('MULTIPLY', f1, .5), M('MULTIPLY', f2, .5)); mott = N.noise(P, .85, 5., .6)
    c = N.mix(1., base, N.mix(N.step(.30, .70, fib), (.86, .83, .78), (1.07, 1.07, 1.07)), 'MULTIPLY'); c = N.mix(1., c, N.mix(N.step(.32, .68, mott), (.91, .87, .80), (1.05, 1.04, 1.03)), 'MULTIPLY')
    st = N.noise(P, .052, 3., .5); band = M('MULTIPLY', N.step(.045, .0, M('ABSOLUTE', M('SUBTRACT', st, .60))), .16); c = N.mix(M('ADD', band, M('MULTIPLY', N.step(.58, .72, st), .20)), c, N.mix(1., c, (.70, .50, .28), 'MULTIPLY'))
    wp = N.vmath('ADD', P, N.vmath('SCALE', N.noise(P, .5, 2., out='Color'), Scale=.9)); v = N('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Vector=wp, Scale=.21).outputs[0]; cr = N.step(.022, .0, v); v2 = N('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Vector=wp, Scale=.93).outputs[0]; cr2 = M('MULTIPLY', N.step(.03, .0, v2), N.step(.5, .62, N.noise(P, .3, 2.)))
    c = N.mix(M('MULTIPLY', M('MAXIMUM', cr, M('MULTIPLY', cr2, .5)), .30), c, N.mix(1., c, (.52, .40, .28), 'MULTIPLY')); hgt = M('ADD', M('MULTIPLY', fib, .30), M('ADD', M('MULTIPLY', cr, -.7), M('MULTIPLY', cr2, -.35)))
    n = N.xyz(Ng); line = 0.
    if hatch and ink:       # old map-maker's hatching, straight down the slope of every facet that turns away from the light
        s = np.array(sun, 'f8') / np.linalg.norm(sun); away = M('ADD', M('MULTIPLY', n[0], -s[0]), M('MULTIPLY', n[1], s[1])); t = N.vmath('NORMALIZE', N.vec(M('MULTIPLY', n[1], -1), n[0], .0001)); u = N.vmath('DOT_PRODUCT', P, t, 1); wob_ = N.noise(P, .45, 2.); q = M('DIVIDE', u, .82 * sp); q = M('ADD', q, M('MULTIPLY', wob_, .5)); saw = M('ABSOLUTE', M('SUBTRACT', M('FRACT', q), .5)); steep = N.step(.10, .40, M('SUBTRACT', 1, n[2])); steep = M('MAXIMUM', steep, N.step(.35, .7, M('SUBTRACT', 1, M('ABSOLUTE', n[2]))))
        tone = M('MULTIPLY', N.step(.02, .55, away), steep); wid = M('MULTIPLY', M('ADD', .03, M('MULTIPLY', tone, .16)), M('ADD', .5, N.noise(N.vmath('MULTIPLY', P, (.6, .6, .35)), 1., 3., .6))); line = M('MULTIPLY', M('LESS_THAN', saw, wid), N.step(.03, .12, tone))
    if contour and ink:
        z = M('ADD', n[2], 0); zz = M('ADD', N.xyz(P)[2], M('MULTIPLY', N.noise(P, .25, 2.), .8)); w = M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', zz, contour)), .5)); sl = N('ShaderNodeMath', 0, _operation='SQRT', i0=M('MAXIMUM', M('SUBTRACT', 1, M('MULTIPLY', n[2], n[2])), .0001)); ln = M('LESS_THAN', w, M('MULTIPLY', sl, .055 / contour * 1.6)); line = M('MAXIMUM', line, M('MULTIPLY', ln, .75))
    if grid and ink:
        x = N.xyz(N.vmath('ADD', P, N.vmath('SCALE', N.noise(P, .10, 2., out='Color'), Scale=.8))); g = [M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', x[i], grid)), .5)), .035 / grid) for i in (0, 1)]; line = M('MAXIMUM', line, M('MULTIPLY', M('MAXIMUM', *g), .55))
    if ink and not isinstance(line, float): brk = N.step(.28, .42, N.noise(P, 1.7, 3., .6)); c = N.mix(M('MULTIPLY', M('MULTIPLY', line, brk), .80 * ink), c, INK)
    return c, hgt
def paper_bsdf(N, base, thin=.10, bump=.35, dist=.03, **k):
    c, h = paper_nodes(N, base, **k); nb = N('ShaderNodeBump', 0, Strength=bump, Distance=dist, Height=h); sh = N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.93, Specular_IOR_Level=.12, Normal=nb); return N('ShaderNodeMixShader', 0, i0=thin, i1=sh, i2=N('ShaderNodeBsdfTranslucent', 0, Color=N.mix(1., c, (1., .86, .62), 'MULTIPLY'))) if thin else sh
def paper_mat(S, col=PAPER, ink=1., hatch=1., contour=0., grid=0., thin=.10, front=None, green=False, sp=1., air=1.):
    """parchment for any mesh. front: turns to meadow (green=True) where that Front has passed (needs F.rise or a 'wc' attribute on the mesh)"""
    sun = (S.sundir[0], S.sundir[2])
    def b(N):
        a = paper_bsdf(N, col, thin=thin, ink=ink, hatch=hatch, contour=contour, grid=grid, sun=sun, sp=sp)
        if front is None: return a
        return front.blend(N, a, grass_bsdf(N))
    return S.mat(('paper', tuple(np.round(col, 3)), ink, hatch, contour, grid, thin, id(front) if front else 0, green, sp, tuple(np.round(sun, 3)), air), b, air)
def grass_bsdf(N, a=(.40, .485, .072), b=(.105, .235, .040)):
    P = N('ShaderNodeNewGeometry').outputs['Position']; n = N.noise(P, .11, 3.); n2 = N.noise(P, 1.9, 4., .6); c = N.mix(N.step(.32, .68, n), b, a); c = N.mix(1., c, N.mix(N.step(.3, .7, n2), (.74, .78, .7), (1.2, 1.15, 1.1)), 'MULTIPLY'); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.9, Specular_IOR_Level=.12, Normal=N('ShaderNodeBump', 0, Strength=.5, Distance=.08, Height=n2))
# =============================================================================================== the front
def circle(c, keys):
    """a ring round c: keys (time, radius), radius must grow. returns when(x, z)"""
    T, R = np.array([k[0] for k in keys], 'f8'), np.array([k[1] for k in keys], 'f8')
    if len(T) > 2:
        from scipy.interpolate import PchipInterpolator; tt = np.linspace(T[0], T[-1], 600); R = np.maximum.accumulate(PchipInterpolator(T, R)(tt)); T = tt; R = R + np.arange(len(R)) * 1e-9
    v = max((R[-1] - R[-20 if len(R) > 20 else 0]) / (T[-1] - T[-20 if len(T) > 20 else 0]), 1e-3)
    def f(x, z): r = np.hypot(np.asarray(x, 'f8') - c[0], np.asarray(z, 'f8') - c[1]); return np.where(r > R[-1], T[-1] + (r - R[-1]) / v, np.interp(r, R, T))
    return f
def line(p, d, speed, t0=0.):
    d = np.array(d, 'f8'); d /= np.linalg.norm(d); return lambda x, z: t0 + ((np.asarray(x, 'f8') - p[0]) * d[0] + (np.asarray(z, 'f8') - p[1]) * d[1]) / speed
def put(o, name, v):
    """write a per-point number or vector on an object's mesh"""
    m = o.data; v = np.asarray(v, 'f4'); v = np.broadcast_to(v, (len(m.vertices),) if v.ndim == 0 else (len(m.vertices), 3) if v.ndim == 1 and len(v) == 3 and len(m.vertices) != 3 else v.shape); a = m.attributes.get(name) or m.attributes.new(name, 'FLOAT' if v.ndim == 1 else 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('value' if v.ndim == 1 else 'vector', np.ascontiguousarray(v).ravel())
def points(o): v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def spring(a, w, z):
    """0 -> 1 from rest, overshoots a little, settles (numbers)"""
    a = np.maximum(a, 0); wd = w * math.sqrt(1 - z * z); return 1 - np.exp(-z * w * a) * (np.cos(wd * a) + z * w / wd * np.sin(wd * a))
FAR = 1e4
class Front:
    def __init__(s, S, when, edge=.02, clock=None, ground=(6.5, .62), pop=(9.5, .42), flat=.004, z0=0., gold=9., rough=.6, climb=.035, lag=.10):
        """ground, pop: (speed, damping) of the spring for land and for things on it. gold: brightness of the line. rough: how ragged the line is (in edges). climb: seconds colour needs to climb one metre. lag: seconds colour comes after the movement"""
        s.S, s.when, s.edge, s.clock, s.gs, s.ps, s.flat, s.z0, s.gold, s.rough, s.climb, s.lag = S, when, edge, clock or (lambda t: t), ground, pop, flat, z0, gold, rough, climb, lag; s.popgold = None; s.skins = {}; s.g = s._geo(); s.sg = None; s._shade()
    def w(s, x, z): return np.minimum(np.nan_to_num(np.asarray(s.when(x, z), 'f8'), nan=FAR, posinf=FAR), FAR)
    def _spr(s, N, a, w, z):
        M = N.math; a = M('MAXIMUM', a, 0.); wd = w * math.sqrt(1 - z * z); e = M('EXPONENT', M('MULTIPLY', a, -z * w)); q = M('MULTIPLY', a, wd); return M('SUBTRACT', 1., M('MULTIPLY', e, M('ADD', M('COSINE', q), M('MULTIPLY', M('SINE', q), z * w / wd))))
    def _geo(s):
        g = bpy.data.node_groups.new('rise', 'GeometryNodeTree'); g.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = Nodes(g); I, O = N('NodeGroupInput'), N('NodeGroupOutput'); M = N.math
        def at(k, ty='FLOAT'): q = g.nodes.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs['Name'].default_value = k; return q.outputs['Attribute']
        ck = N('ShaderNodeValue'); ck.name = 'clock'; s.S.each(ck.outputs[0], s.clock); P = N('GeometryNodeInputPosition', 0); x = N.xyz(P); age = M('SUBTRACT', ck.outputs[0], at('when')); gz = M('ADD', M('MULTIPLY', s._spr(N, age, *s.gs), 1 - s.flat), s.flat); H = lambda z: M('ADD', M('MULTIPLY', M('SUBTRACT', z, s.z0), gz), s.z0)
        gnd = N.vec(x[0], x[1], H(x[2])); pv = at('piv', 'FLOAT_VECTOR'); q = N.xyz(pv); a2 = M('SUBTRACT', age, at('late')); sp = s._spr(N, a2, *s.ps); hin = at('hinge'); wide = N.step(0., .22, a2)
        sq = M('MULTIPLY', wide, M('ADD', 1., M('MULTIPLY', M('SUBTRACT', 1., sp), .28))); hs = M('ADD', M('MULTIPLY', sp, M('SUBTRACT', 1., hin)), M('MULTIPLY', wide, hin)); ws = M('ADD', M('MULTIPLY', sq, M('SUBTRACT', 1., hin)), M('MULTIPLY', wide, hin)); d = N.xyz(N.vmath('SUBTRACT', P, pv)); v = N.vec(M('MULTIPLY', d[0], ws), M('MULTIPLY', d[1], ws), M('MULTIPLY', d[2], hs))
        r = N('ShaderNodeVectorRotate', 0, _rotation_type='AXIS_ANGLE', Vector=v, Axis=at('ax', 'FLOAT_VECTOR'), Angle=M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', 1., sp), 1.5), hin)); pop = N.vmath('ADD', r, N.vec(q[0], q[1], H(q[2])))
        k = at('pop'); out = N.vmath('ADD', N.vmath('SCALE', gnd, Scale=M('SUBTRACT', 1., k)), N.vmath('SCALE', pop, Scale=k)); sp_ = N('GeometryNodeSetPosition'); N.l.new(I.outputs[0], sp_.inputs['Geometry']); N.l.new(out, sp_.inputs['Position']); N.l.new(sp_.outputs[0], O.inputs[0]); return g
    def _shade(s):
        """shader group: attribute (or a number) -> how far the paint is (0 paper, 1 paint) and the golden line"""
        g = s.sg = bpy.data.node_groups.new('front', 'ShaderNodeTree'); g.interface.new_socket('When', in_out='INPUT', socket_type='NodeSocketFloat'); g.interface.new_socket('Paint', in_out='OUTPUT', socket_type='NodeSocketFloat'); g.interface.new_socket('Gold', in_out='OUTPUT', socket_type='NodeSocketFloat'); N = Nodes(g); I, O = N('NodeGroupInput'), N('NodeGroupOutput'); M = N.math
        ck = N('ShaderNodeValue'); ck.name = 'clock'; s.S.each(ck.outputs[0], s.clock); P = N('ShaderNodeNewGeometry').outputs['Position']; n = M('ADD', M('MULTIPLY', M('SUBTRACT', N.noise(P, .55, 4., .62), .5), 7. * s.rough), M('MULTIPLY', M('SUBTRACT', N.noise(P, 5., 3., .6), .5), 1.6 * s.rough)); a = M('ADD', M('DIVIDE', M('SUBTRACT', ck.outputs[0], I.outputs[0]), s.edge), n)
        N.l.new(N.step(0., .35, a), O.inputs[0]); hot = M('EXPONENT', M('MULTIPLY', M('POWER', M('ABSOLUTE', M('SUBTRACT', a, .4)), 1.6), -2.2)); tail = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('MAXIMUM', a, 0.), -.55)), M('MULTIPLY', N.step(-.2, .3, a), .16)); N.l.new(M('ADD', hot, tail), O.inputs[1])
    def blend(s, N, paper, paint, when=None, gold=None):
        g = N('ShaderNodeGroup'); g.node_tree = s.sg; w = N.attr('wc', 'Fac') if when is None else None
        if w is not None: N.l.new(w, g.inputs[0])
        else: g.inputs[0].default_value = float(when)
        return N('ShaderNodeAddShader', 0, i0=N('ShaderNodeMixShader', 0, i0=g.outputs[0], i1=paper, i2=paint), i1=N('ShaderNodeEmission', 0, Color=GOLD, Strength=N.math('MULTIPLY', g.outputs[1], s.gold if gold is None else gold)))
    def skin(s, m, pic=None, size=(1, 1), pop=False, when=None):
        """a copy of a material that is paper before the front and itself after it. pic: the map picture that lies on the ground, size = the level's size"""
        key = (m.name, pic, pop, when)
        if key in s.skins: return s.skins[key]
        q = m.copy(); q.name = m.name[:40] + ' risen'; N = Nodes(q.node_tree); f = next((n for n in q.node_tree.nodes if n.type == 'GROUP' and n.node_tree == s.S.fogg), None)
        if f is None: s.skins[key] = m; return m
        r = f.inputs[0].links[0].from_socket; sun = (s.S.sundir[0], s.S.sundir[2])
        if pop: a = pop_paper(N)
        elif pic:
            P = N.xyz(N('ShaderNodeNewGeometry').outputs['Position']); u, v = N.math('DIVIDE', P[0], size[0]), N.math('ADD', 1., N.math('DIVIDE', P[1], size[1])); t = N('ShaderNodeTexImage', _image=s.S.img(pic), _interpolation='Cubic', _extension='EXTEND', Vector=N.vec(u, v, 0.)); ins = lambda a: N.math('MULTIPLY', N.math('GREATER_THAN', a, .0), N.math('LESS_THAN', a, 1.)); mp = N('ShaderNodeHueSaturation', 0, Color=t.outputs[0], Saturation=s.S.mapsat if hasattr(s.S, 'mapsat') else .45, Value=1.32); a = paper_bsdf(N, N.mix(N.math('MULTIPLY', ins(u), ins(v)), PAPER, N.mix(1., mp, (1.08, .97, .82), 'MULTIPLY')), thin=.0, hatch=1., sun=sun)
        else: a = paper_bsdf(N, PAPER, thin=.05, sun=sun)
        N.l.new(s.blend(N, a, r, when, s.popgold if pop else None), f.inputs[0]); s.skins[key] = q; return q
    def rise(s, o, piv=None, when=None, late=0., hinge=0., ax=None, hgt=None, skin=True, pop=True, blender=False):
        """let a mesh (its points in world place) rise with the front. piv: the point(s) it grows from; none: it is land. when: numbers instead of when(piv). hinge 1 = swings up from lying down, 0 = grows"""
        P = points(o); n = len(P)
        if piv is None: w = s.w(P[:, 0], -P[:, 1]) if when is None else np.broadcast_to(when, n); put(o, 'when', w); put(o, 'wc', np.minimum(w + s.lag, FAR)); put(o, 'pop', 0.); [put(o, k, 0.) for k in ('late', 'hinge')]
        else:
            pb = np.broadcast_to(np.asarray(piv, 'f4') if blender else bv(np.asarray(piv, 'f8')), (n, 3)); w = s.w(pb[:, 0], -pb[:, 1]) if when is None else np.broadcast_to(when, n); late = np.broadcast_to(late, n); put(o, 'piv', pb); put(o, 'when', w); put(o, 'late', late); put(o, 'pop', 1.); put(o, 'hinge', np.broadcast_to(hinge, n))
            if ax is None: e = .5; gx = s.w(pb[:, 0] + e, -pb[:, 1]) - s.w(pb[:, 0] - e, -pb[:, 1]); gy = s.w(pb[:, 0], -pb[:, 1] - e) - s.w(pb[:, 0], -pb[:, 1] + e); L = np.maximum(np.hypot(gx, gy), 1e-9); ax = np.stack([-gy / L, gx / L, np.zeros(n)], 1)     # lies ahead of the front, pulled up as it comes
            put(o, 'ax', ax); put(o, 'wc', np.minimum(w + late + s.lag + .08 + np.maximum(P[:, 2] - pb[:, 2], 0) * s.climb, FAR))
        if skin:
            for i, m in enumerate(o.data.materials): o.data.materials[i] = s.skin(m, pop=piv is not None) if skin is True else skin
        md = o.modifiers.new('rise', 'NODES'); md.node_group = s.g; return o
    def sink(s, o, piv, blender=False, dur=.16):
        """the other way round: a thing of the paper world (a drawn tree) shrinks into the ground as the front passes"""
        if not hasattr(s, 'gs_'):
            g = s.gs_ = bpy.data.node_groups.new('sink', 'GeometryNodeTree'); g.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = Nodes(g); I, O = N('NodeGroupInput'), N('NodeGroupOutput')
            def at(k, ty='FLOAT'): q = g.nodes.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs['Name'].default_value = k; return q.outputs['Attribute']
            ck = N('ShaderNodeValue'); s.S.each(ck.outputs[0], s.clock); P = N('GeometryNodeInputPosition', 0); k = N.step(dur, 0., N.math('SUBTRACT', ck.outputs[0], at('when'))); sp_ = N('GeometryNodeSetPosition'); pv = at('piv', 'FLOAT_VECTOR'); N.l.new(I.outputs[0], sp_.inputs['Geometry']); N.l.new(N.vmath('ADD', pv, N.vmath('SCALE', N.vmath('SUBTRACT', P, pv), Scale=k)), sp_.inputs['Position']); N.l.new(sp_.outputs[0], O.inputs[0])
        n = len(o.data.vertices); pb = np.broadcast_to(np.asarray(piv, 'f4') if blender else bv(np.asarray(piv, 'f8')), (n, 3)); put(o, 'piv', pb); put(o, 'when', s.w(pb[:, 0], -pb[:, 1])); md = o.modifiers.new('sink', 'NODES'); md.node_group = s.gs_; return o
    def flakes(s, n, center, r, y=0., size=.16, up=7., life=1.6, seed=5, paper=.45, glow=7., inner=0., skip=None):
        """bits of gold leaf and paper that fly up where the front passes, inside a circle (inner..r) round center=(x, z)"""
        R = np.random.default_rng(seed); a = R.random(n) * 6.283; q = np.sqrt(inner ** 2 + (r * r - inner * inner) * R.random(n)); x, z = center[0] + q * np.cos(a), center[1] + q * np.sin(a); w = s.w(x, z); w = w if skip is None else np.where(skip(x, z), FAR, w); yy = np.array([(y(i, j) or 0.) for i, j in zip(x, z)]) if callable(y) else np.full(n, float(y)); e = .3; gx, gz = s.w(x + e, z) - s.w(x - e, z), s.w(x, z + e) - s.w(x, z - e); L = np.maximum(np.hypot(gx, gz), 1e-9); fw = np.stack([gx / L, gz / L], 1); v0 = up * R.uniform(.35, 1.25, n) ** 1.4; sd = R.normal(0, .8, (n, 2)); push = R.uniform(.5, 4., n); lf = life * R.uniform(.5, 1.3, n); k = 1.7; O = []
        for j, (m, shape, cols, gl) in enumerate(((int(n * paper), 'paper', ((.86, .78, .62), (.92, .86, .74), (.75, .64, .46)), 0.), (n - int(n * paper), 'mote', ((1., .62, .20), (1., .78, .38), (1., .5, .12)), glow))):
            i = np.arange(m) + (0 if j == 0 else int(n * paper))
            def f(t, p0, ph, i=i):
                g = s.clock(t) - w[i] - .02; b = np.clip(g, 0, 99); d = (1 - np.exp(-k * b)) / k; p = np.stack([x[i] + (fw[i, 0] * push[i] + sd[i, 0]) * d + .35 * np.sin(3 * b + ph[:, 0]), yy[i] + .05 + v0[i] * d - 1.1 * b * b * .5 + .2 * np.sin(4 * b + ph[:, 1]), z[i] + (fw[i, 1] * push[i] + sd[i, 1]) * d + .35 * np.cos(2.6 * b + ph[:, 2])], 1); return p, np.where(g <= 0, 0, np.clip(b / .06, 0, 1) * np.clip((lf[i] - b) / (.5 * lf[i]), 0, 1))
            if m: O.append(drift(s.S, f'flakes{seed}{shape}', m, ((-1, -1, -1), (1, 1, 1)), size=size * (1.35 if j == 0 else .75), cols=cols, shape=shape, glow=gl, burst=f, seed=seed + j, spin=5., leaf=.4))
        return O
def pop_paper(N):
    """white card with fold lines along the facets"""
    d = N('ShaderNodeCameraData').outputs['View Distance']; w = N('ShaderNodeWireframe', 0, _use_pixel_size=False, Size=.022); g = N.math('MULTIPLY', w, N.step(70., 12., d)); n = N.noise(N('ShaderNodeNewGeometry').outputs['Position'], 6., 4., .6); c = N.mix(N.math('MULTIPLY', g, .55), N.mix(n, (.80, .72, .56), (.93, .88, .76)), (.22, .13, .07)); return N('ShaderNodeMixShader', 0, i0=.32, i1=N('ShaderNodeBsdfDiffuse', 0, Color=c), i2=N('ShaderNodeBsdfTranslucent', 0, Color=N.mix(1., c, (1., .84, .58), 'MULTIPLY')))
def sunk(S, k):
    """the sun's strength follows k(t) (1 = as set)"""
    L = S.sun.data; e = L.energy
    for fr in range(-1, S.sc.frame_end + 2): L.energy = e * float(k(fr / FPS)); L.keyframe_insert('energy', frame=fr)
    linear(L); L.energy = e
def skyfade(S, other, k, **over):
    """mixes the sky dome and the air of another mood over the one that is set; k(t) 0..1 (1 = the other mood)"""
    a = {q: S.k[q] for q in S.k}; b = {**SKIES[other], **over}; N = S.wn; cur = S.skycol; w = S.sc.world; keep = (S.k, S.wn, S.skycol, S.bg, S.sundir)
    P = N('ShaderNodeNewGeometry').outputs['Incoming']; v = N.vmath('SCALE', P, Scale=-1.); z = N.xyz(v)[2]; d = bv(S.sundir); sd = N.math('MAXIMUM', N.vmath('DOT_PRODUCT', v, d, 1), 0); c = N.mix(N.step(0, .30, z), b['hor'], b['mid']); c = N.mix(N.step(.10, .85, z), c, b['top']); c = N.mix(N.math('MULTIPLY', N.step(.16, -.01, z), .85), c, N.mix(N.math('POWER', sd, 6.), b['haze'], b['hazes'])); g = N.math('ADD', N.math('MULTIPLY', N.math('POWER', sd, 9.), .22 * b['glowk']), N.math('MULTIPLY', N.math('POWER', sd, 160.), 1.1 * b['glowk'])); c = N.mix(1., c, N.vmath('SCALE', N.vec(*b['glow']), Scale=g), 'ADD'); c = N.vmath('SCALE', c, Scale=b['sky'] / a['sky'])
    kv = N('ShaderNodeValue'); S.each(kv.outputs[0], k); S.skycol = N.mix(kv.outputs[0], cur, c); N.l.new(S.skycol, S.bg.inputs['Color'])
    for q, u in (('near', 'haze0'), ('dist', 'hazed'), ('h', 'hazeh')): S.each(S.f[q], lambda t, u=u: mix(a[u], b[u], k(t)))
    for q, u in (('a', 'haze'), ('b', 'hazes')):
        for i in range(3): S.each(S.f[q].inputs[i], lambda t, u=u, i=i: mix(a[u][i], b[u][i], k(t)))
# =============================================================================================== a level that rises
def _islands(P, T, grow=.25, most=14.):
    """which points belong to one thing (a tree, a fence, a house). returns (label per point, pivots (k,3) blender: middle, lowest)"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(P, 2), axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; t = inv[T]; E = np.concatenate([t[:, :2], t[:, 1:]]); k, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False); lab = lab[inv]
    lo = np.full((k, 3), 1e9); hi = -lo; np.minimum.at(lo, lab, P); np.maximum.at(hi, lab, P)
    if k < 9000:
        A, Bq = [], []
        for i in range(0, k, 500): q = np.all((lo[i:i + 500, None, :2] - grow < hi[None, :, :2]) & (hi[i:i + 500, None, :2] + grow > lo[None, :, :2]), -1); a, b = np.nonzero(q); A.append(a + i); Bq.append(b)
        A, Bq = np.concatenate(A), np.concatenate(Bq); k2, l2 = connected_components(coo_matrix((np.ones(len(A)), (A, Bq)), (k, k)), False); lo2 = np.full((k2, 3), 1e9); hi2 = -lo2; np.minimum.at(lo2, l2, lo); np.maximum.at(hi2, l2, hi); big = (hi2 - lo2)[:, :2].max(1) > most; own = ~big[l2]; lo = np.where(own[:, None], lo2[l2], lo); hi = np.where(own[:, None], hi2[l2], hi)
    c = (lo + hi) / 2; c[:, 2] = lo[:, 2]; return lab, c, (hi - lo)
def map_picture(name):
    for f in (f'{W0}/maps/{name}_full.jpg', f'{W0}/sheets/{name}.png'):
        if os.path.exists(f): return f
def rising(S, name, F, forest=.4, grass=.4, see=None, keep=None, drop=('pip', 'npc', 'chest', 'foe'), hinge=1., pic=None, seed=1, water=True):
    """a level that lies flat as its map and stands up where the front passes (see the top of this file)"""
    R = np.random.default_rng(seed); reg = []; vis = (lambda p: np.array([bool(see(x, z)) for x, z in p[:, [0, 2]]])) if see else (lambda p: np.ones(len(p), bool))
    def plant(nm, objs, pos, yaw, scale, idx=None, tint=None, chunk=None):
        pos = np.asarray(pos); q = vis(pos); n = len(pos); pos, yaw = pos[q], np.asarray(yaw)[q]; scale = np.broadcast_to(scale, (n,))[q]; idx = (np.zeros(n, int) if idx is None else np.asarray(idx).astype(int))[q]; tint = (np.ones((n, 3)) if tint is None else np.asarray(tint))[q]
        if not len(pos): return None
        o = Stage.plant(S, nm, objs, pos, yaw, scale, idx, tint); o['reg'] = 1; ids = np.concatenate([np.repeat(np.where(idx == k)[0], len(ob.data.vertices)) for k, ob in enumerate(objs)]); reg.append((o, bv(pos)[ids], ids, 'grass' if nm.startswith('grass') else 'tree')); return o
    def scatter(nm, objs, pos, M=None, **k):
        o = objs[0]; v = points(o); Mb = B @ np.asarray(M) @ Bi; pv = Mb[:, :3, 3]; q = vis(np.stack([pv[:, 0], pv[:, 2], -pv[:, 1]], 1)); Mb, pv = Mb[q], pv[q]; o['drop'] = 1
        if not len(Mb): return None
        m = o.data; T = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', T); T = T.reshape(-1, 3); n, nv = len(Mb), len(v); P = (np.einsum('nij,vj->nvi', Mb[:, :3, :3], v) + pv[:, None]).reshape(-1, 3); U = None; C = None
        if m.uv_layers: u = np.empty(len(m.loops) * 2, 'f4'); m.uv_layers[0].data.foreach_get('uv', u); U = np.tile(u.reshape(-1, 3, 2), (n, 1, 1))
        for a in m.color_attributes: w = np.empty(nv * 4, 'f4'); a.data.foreach_get('color', w); C = np.tile(w.reshape(-1, 4)[:, :3], (n, 1))
        r = S.mesh(nm, P, (T[None] + (np.arange(n) * nv)[:, None, None]).reshape(-1, 3), list(m.materials), uv=U, col=C, blender=True); r['reg'] = 1; reg.append((r, np.repeat(pv, nv, 0), np.repeat(np.arange(n), nv), 'tree')); return r
    S.plant, S.scatter = plant, scatter
    try: L = S.level(name, keep=keep, drop=drop, forest=forest, grass=grass, water=water)
    finally: del S.plant, S.scatter
    pic = pic or map_picture(name); size = (L.D.W, L.D.D); L.front = F
    for o, pv, ids, kind in reg:
        r = R.random(ids.max() + 1)[ids]; F.rise(o, pv, blender=True, late=(.02 + .10 * r) if kind == 'grass' else (.05 + .22 * r), hinge=0. if kind == 'grass' else hinge)
    M = {i: (m['kind'], 'sway' in m['attrs'], m['name']) for i, m in enumerate(L.D.meshes())}
    for nm, o in list(L.objs.items()):
        if 'reg' in o or 'drop' in o or o.modifiers: continue
        kind, sway, mn = M[int(nm[:3])]; m = o.data; o['kind'] = kind
        if kind in ('ground', 'water', 'lambert') or (kind == 'piece' and not sway):
            F.rise(o, skin=False); m.materials[0] = F.skin(m.materials[0], pic=pic, size=size)
        else:
            P = points(o); T = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', T); lab, c, ext = _islands(P, T.reshape(-1, 3)); small = ext.max(1) < 14; r = R.random(len(c)); F.rise(o, c[lab], blender=True, late=(.05 + .20 * r)[lab], hinge=(hinge * small)[lab])
    if S.levels[name].watermat:          # the clock of the water must run in the copies too
        for q in F.skins.values():
            for n in q.node_tree.nodes:
                if n.name == 'clock' and n.type == 'VALUE' and not q.node_tree.animation_data: S.each(n.outputs[0], lambda t: t + 3)
    def yt(x, z, t): y = L.y(x, z); return None if y is None else F.z0 + (y - F.z0) * (F.flat + (1 - F.flat) * float(spring(F.clock(t) - F.w(x, z), *F.gs)))
    L.yt = yt; return L
# =============================================================================================== folded hills, cut-out drawings, the blank sheet
def origami(r, h, seed=0, n=None):
    """one mountain folded out of a sheet: ridges and valleys take turns. returns points, triangles, ridge lines"""
    R = np.random.default_rng(seed); n = n or R.integers(4, 7); m = 2 * n; a = (np.arange(m) + R.uniform(-.28, .28, m)) * 2 * np.pi / m; q = np.where(np.arange(m) % 2 == 0, R.uniform(1., 1.35, m), R.uniform(.62, .85, m)); top = np.array([R.normal() * .12 * r, h, R.normal() * .12 * r]); L = [top[None]]
    for f, y, j in ((.24, .70, .10), (.58, .33, .10), (1., 0., .0)): rr = r * f * q * (1 + R.normal(0, .10, m)); yy = h * (y + np.where(np.arange(m) % 2 == 0, .07, -.07) * (y > 0) + R.normal(0, .05, m) * (y > 0)); L.append(np.stack([top[0] * (1 - f) + np.cos(a) * rr, yy, top[2] * (1 - f) + np.sin(a) * rr], 1))
    L[-1][:, 1] = -.06 * h; P = np.concatenate(L); T = []; I = lambda k, i: 1 + (k - 1) * m + i % m
    for i in range(m):
        T.append([0, I(1, i + 1), I(1, i)])
        for k in (1, 2): a_, b_, c_, d_ = I(k, i), I(k, i + 1), I(k + 1, i), I(k + 1, i + 1); T += [[a_, b_, c_], [b_, d_, c_]] if i % 2 == 0 else [[a_, b_, d_], [a_, d_, c_]]
    return P, np.array(T), [[0, I(1, i), I(2, i), I(3, i)] for i in range(0, m, 2)]
def folded(S, places, eye=(0, 0), col=PAPER, seed=1, name='folded'):
    """mountains folded out of paper with pen lines on their ridges. places: (x, y, z, radius, height); eye = where the camera is about (far lines are drawn thicker). returns (mountains, lines)"""
    HP, HT, IP, IT, n1, n2 = [], [], [], [], 0, 0; R = np.random.default_rng(seed)
    for i, (x, y, z, r, h) in enumerate(places):
        p, t, rid = origami(r, h, seed * 1000 + i); p = p + [x, y - .05 * r, z]; HP.append(p); HT.append(t + n1); n1 += len(p); d = math.hypot(x - eye[0], z - eye[1])
        for q in rid: v, w = _ribbon(p[q] + [0, .002 * h, 0], .0030 * d + .05, R); IP.append(v); IT.append(w + n2); n2 += len(v)
    a = S.mesh(name, np.concatenate(HP), np.concatenate(HT), [paper_mat(S, tuple(np.array(col) * 1.06), sp=max(2.4, .011 * float(np.mean([math.hypot(p[0] - eye[0], p[2] - eye[1]) for p in places]))), thin=.12)]); b = S.mesh(name + ' ink', np.concatenate(IP), np.concatenate(IT), [ink_line(S)]); b.visible_shadow = False; return a, b
def _ribbon(p, w, R):
    """a pen line lying in space: flat strips a little above its points, thick and thin. two crossed strips so it shows from every side"""
    p = np.asarray(p, 'f8'); s_ = np.linspace(0, 1, 9); c = np.concatenate([p[i] + (p[i + 1] - p[i]) * s_[:-1, None] for i in range(len(p) - 1)] + [p[-1:]]); c = c + R.normal(0, w * .35, c.shape); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; ww = w * (.45 + .75 * R.random(len(c))) * np.interp(np.linspace(0, 1, len(c)), [0, .1, .8, 1], [.8, 1, .8, .1]); V, T = [], []
    for up in ((0, 1, 0), (1, 0, 0), (0, 0, 1)): e = np.cross(d, up); e /= np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]; j = sum(len(x) for x in V); V.append(np.concatenate([c - e * ww[:, None], c + e * ww[:, None]])); i = np.arange(len(c) - 1); k = len(c); T.append(np.concatenate([np.stack([i, i + 1, i + k], 1), np.stack([i + 1, i + k + 1, i + k], 1)]) + j)
    return np.concatenate(V), np.concatenate(T)
def _draw(kind, f):
    """a pen drawing (tree, grove, hump of a hill, peak) and the outline it is cut out along"""
    from PIL import Image, ImageDraw, ImageFilter; R = np.random.default_rng(sum(map(ord, kind)) * 7); n = 1400; im = Image.new('L', (n, n), 0); D = ImageDraw.Draw(im)
    def pen(p, w=9, a=255, wob_=2.):
        p = np.asarray(p, 'f8'); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); k = max(int(L[-1] / 7), 2); u = np.linspace(0, L[-1], k); q = np.stack([np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1])], 1); j = R.normal(0, 1, (k // 6 + 3, 2)); q += wob_ * np.stack([np.interp(np.arange(k) / 6, np.arange(len(j)), j[:, i]) for i in (0, 1)], 1); tw = w * (.75 + .45 * np.interp(np.arange(k) / 9, np.arange(k // 9 + 3), R.random(k // 9 + 3))) * np.clip(np.minimum(np.arange(k), np.arange(k)[::-1]) / 5 + .35, 0, 1)
        for (x, y), r in zip(q, tw): D.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=a)
    def hat(x0, y0, x1, y1, w=5): pen([(x0, y0), (x1, y1)], w, 235, 1.5)
    polys = []
    def pine(cx, by, h, w):
        k = 5; L_, R_ = [], []
        for i in range(k): y0 = by - h * (.14 + .86 * i / k); y1 = by - h * (.14 + .86 * (i + 1.25) / k); ww = w * (1 - i / k) * .5; L_ += [(cx - ww, y0 + 8), (cx - ww * .42, max(y1, by - h) + 20)]; R_ += [(cx + ww, y0 + 8), (cx + ww * .42, max(y1, by - h) + 20)]
        o = L_ + [(cx, by - h)] + R_[::-1]; pen(o + [L_[0]], 10); pen([(cx - 14, by - h * .13), (cx - 16, by)], 9); pen([(cx + 14, by - h * .13), (cx + 18, by)], 9)
        for i in range(k): y0 = by - h * (.14 + .86 * i / k); ww = w * (1 - i / k) * .5; [hat(cx + ww * u, y0 - 2 - h * .02, cx + ww * u * .62, y0 - h * (.05 + .10 * (1 - u)), 6) for u in np.arange(.12, .95, .11)]
        polys.append([(cx - w * .5 - 30, by - h * .08), (cx - w * .30, by - h * .50), (cx - 34, by - h - 26), (cx + 34, by - h - 26), (cx + w * .30, by - h * .50), (cx + w * .5 + 30, by - h * .08), (cx + 46, by - h * .06), (cx + 50, by), (cx - 50, by), (cx - 46, by - h * .06)])
    def ball(cx, by, h, w):
        cy = by - h * .66; a = np.linspace(0, 2 * np.pi, 90); r = 1 + .055 * abs(np.sin(a * 4.5 + R.random() * 3)); X, Y = cx + np.cos(a) * r * w / 2, cy + np.sin(a) * r * h * .34; pen(np.stack([X, Y], 1), 10); pen([(cx - 18, cy + h * .33), (cx - 13, by - h * .15), (cx - 28, by)], 10); pen([(cx + 18, cy + h * .33), (cx + 14, by - h * .15), (cx + 32, by)], 10)
        for u in np.arange(-.75, .95, .13): v = np.sqrt(1 - u * u); x = cx + w / 2 * (.2 + .8 * (u * .5 + .5)) * .93; y = cy + h * .34 * u; l = w * .20 * v + 12; q = np.linspace(0, 1, 8); pen(np.stack([cx + w / 2 * v * .95 - l * (1 - q), y + 10 * np.sin(q * 3.1)], 1), 6)
        for _ in range(7): x, y = cx + R.uniform(-.32, .2) * w, cy + R.uniform(-.22, .18) * h; q = np.linspace(.2, 2.9, 9); pen(np.stack([x + 17 * np.cos(q), y - 13 * np.sin(q)], 1), 6)
        a = np.linspace(-.5 * np.pi - 2.6, -.5 * np.pi + 2.6, 26); polys.append([(cx + np.cos(t) * (w / 2 + 40), cy + np.sin(t) * (h * .34 + 40)) for t in a] + [(cx + 44, cy + h * .36 + 16), (cx + 60, by), (cx - 60, by), (cx - 44, cy + h * .36 + 16)])
    def hump(P_, by):
        out = []
        for (cx, h, w, sharp) in P_:
            u = np.linspace(-1, 1, 41); y = by - h * ((1 - abs(u)) ** sharp if sharp > .9 else (1 - u * u) ** 1.1); y += h * .02 * np.interp(u, np.linspace(-1, 1, 12), R.normal(0, 1, 12)); X = cx + u * w / 2; pen(np.stack([X, y], 1), 11); out.append((X, y))
            for i, t in enumerate(np.arange(.04, .93, .062)): xx = cx + t * w / 2; y0 = np.interp(t, u, y); hat(xx, y0 + 8, xx + w * .035, y0 + (by - y0) * R.uniform(.25, .72), 6)
            for t in np.arange(-.75, -.05, .17): xx = cx + t * w / 2; y0 = np.interp(t, u, y); hat(xx, y0 + 10, xx - w * .015, y0 + (by - y0) * .13, 5)
        xs = np.linspace(min(o[0][0] for o in out), max(o[0][-1] for o in out), 60); ys = np.min([np.interp(xs, o[0], o[1], left=by, right=by) for o in out], 0); polys.append([(xs[0] - 34, by)] + [(x, y - 32) for x, y in zip(xs, ys)] + [(xs[-1] + 34, by)])
    by = 1360
    if kind == 'pine': pine(700, by, 1280, 640)
    elif kind == 'round': ball(700, by, 1250, 900)
    elif kind == 'bush': ball(700, by, 900, 1250)
    elif kind == 'grove': pine(330, by - 20, 900, 430); ball(1010, by - 10, 830, 600); pine(680, by, 1240, 560)
    elif kind == 'hump': hump([(480, 520, 860, .5), (960, 380, 760, .5)], by)
    elif kind == 'peak': hump([(430, 760, 760, 1.05), (860, 1180, 980, 1.05)], by)
    im = im.filter(ImageFilter.GaussianBlur(1.1)); a = np.asarray(im, 'f4')[..., None] / 255; g = R.random((n, n, 1)); cream = np.array([238, 226, 198.]) * (1 - .05 * g); a = a * (.80 + .2 * R.random((n, n, 1))); os.makedirs(WORK, exist_ok=True); Image.fromarray((cream * (1 - a) + np.array([58, 38, 24.]) * a).astype('u1')).save(f + f'.{os.getpid()}.png'); os.replace(f + f'.{os.getpid()}.png', f + '.png'); json.dump([[(x / n, 1 - y / n) for x, y in p] for p in polys], open(f + '.json', 'w'))
def _fan(poly):
    """triangles of a simple outline (ear clipping)"""
    P = [np.array(p, 'f8') for p in poly]; A = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))); idx = list(range(len(P))); idx = idx if A > 0 else idx[::-1]; T = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); g = 0
    while len(idx) > 3 and g < 4000:
        g += 1
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(P[a], P[b], P[c]) <= 1e-12: continue
            if any(cr(P[a], P[b], P[q]) >= 0 and cr(P[b], P[c], P[q]) >= 0 and cr(P[c], P[a], P[q]) >= 0 for q in idx if q not in (a, b, c)): continue
            T.append([a, b, c]); idx.pop(k); break
        else: break
    if len(idx) == 3: T.append(idx)
    return np.array(T)
KINDS = ('pine', 'round', 'grove', 'hump', 'peak', 'bush')
def _card(S, kind):
    f = f'{WORK}/card_{kind}'
    if not os.path.exists(f + '.json'): _draw(kind, f)
    P, T, U = [], [], []; n = 0
    for z, poly in enumerate(json.load(open(f + '.json'))): t = _fan(poly); p = np.array(poly); u = p[:, 0] - .5; P.append(np.stack([u, p[:, 1] - .028, abs(u) * .22 + z * .0], 1)); T.append(t + n); U.append(p); n += len(p)
    def b(N): c = N('ShaderNodeTexImage', _image=S.img(f + '.png'), _interpolation='Cubic', Vector=N('ShaderNodeUVMap', 0)).outputs[0]; c = N.mix(1., c, (.96, .93, .87), 'MULTIPLY'); return N('ShaderNodeMixShader', 0, i0=.30, i1=N('ShaderNodeBsdfDiffuse', 0, Color=c), i2=N('ShaderNodeBsdfTranslucent', 0, Color=N.mix(1., c, (1., .93, .82), 'MULTIPLY')))
    return S.mesh('card ' + kind, np.concatenate(P), np.concatenate(T), [S.mat(('card', kind), b)], uv=np.concatenate(U), link=False)
def cards(S, places, kinds=KINDS, seed=1, front=None):
    """ink drawings cut out of paper, standing: places (x, y, z, yaw, size) or (.., kind). size = height in metres"""
    R = np.random.default_rng(seed); L = [_card(S, k) for k in kinds]; pos = np.array([p[:3] for p in places], 'f8'); idx = np.array([kinds.index(p[5]) if len(p) > 5 else R.integers(len(kinds)) for p in places]); o = S.plant('cards', L, pos, np.array([p[3] for p in places]), np.array([p[4] for p in places], 'f8'), idx)
    if front: front.sink(o, bv(pos)[np.concatenate([np.repeat(np.where(idx == k)[0], len(ob.data.vertices)) for k, ob in enumerate(L)])], blender=True)
    return o
class Sheet: pass
def blank(S, flat=((0, 0),), width=14., edge=None, size=620., cell=5.5, hills=64, cards=150, seed=4, tall=1., near=(), fine=0., front=None, col=PAPER, ring=(70, 620), contour=0., grid=34., rough=1., grow=True):
    """a wide land of folded cream paper. flat: points (x, z) of a line along which the ground is nearly level (Pip's path); near: more round places kept free, (x, z, r).
    edge: ((x, z), (nx, nz)) the sheet ends there. front: a Front that turns the ground to meadow; fine: radius round flat[0] in which the ground is cut finely (for fronts)"""
    R = np.random.default_rng(seed); W = Sheet(); W.S = S; F_ = np.array(flat, 'f8').reshape(-1, 2); o0 = F_.mean(0); W.objs = {}
    def away(x, z):
        """distance to the kept-free line"""
        x, z = np.asarray(x, 'f8'), np.asarray(z, 'f8'); d = np.hypot(x - F_[0, 0], z - F_[0, 1])
        for a, b in zip(F_[:-1], F_[1:]): e = b - a; u = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - u * e[0], z - a[1] - u * e[1]))
        for (a, b, r) in near: d = np.minimum(d, np.maximum(np.hypot(x - a, z - b) - r + width, 0))
        return d
    W.away = away
    def H(x, z): d = away(x, z); k = ss(width * .7, width * 4.5, d); f = ss(width, 260, d); return rough * ((fbm(x / 46 + 5, z / 46 + 8, 3, seed, True) ** 1.4 * (6 + 15 * f)) * k + fbm(x / 17 + 3, z / 17 + 1, 2, seed + 2, True) * (.55 + 3.4 * k) + fbm(x / 7, z / 7, 2, seed + 3) * (.30 + 1.1 * k)) - .5
    n = int(size / cell); g = (np.arange(n + 1) - n / 2); g = np.sign(g) * np.abs(g) ** 1.0 * cell
    if edge is None: e1, e2, c0 = np.array([1., 0]), np.array([0, 1.]), o0; A, Bq = np.meshgrid(g, g)
    else: p0, nn = np.array(edge[0], 'f8'), np.array(edge[1], 'f8'); nn /= np.linalg.norm(nn); e1, e2 = np.array([-nn[1], nn[0]]), -nn; c0 = p0; tear = lambda a: 1.6 * (fbm(np.asarray(a) / 9 + 60, np.asarray(a) * 0 + 3.3, 4, seed) - .5) * 2.2; A, Bq = np.meshgrid(g, np.arange(n + 1) * cell); W.edge = (p0, nn)
    j = R.uniform(-.30, .30, (2,) + A.shape) * cell
    if edge is not None: j[1][0] = 0
    A, Bq = A + j[0], Bq + j[1]
    if edge is not None: Bq = Bq + tear(A) * np.clip(1 - Bq / (4 * cell), 0, 1)
    X, Z = c0[0] + A * e1[0] + Bq * e2[0], c0[1] + A * e1[1] + Bq * e2[1]; i = np.arange(X.size).reshape(X.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 4); flip = R.random(len(q)) < .5; T = np.concatenate([np.where(flip[:, None], q[:, [0, 2, 1]], q[:, [0, 2, 3]]), np.where(flip[:, None], q[:, [1, 2, 3]], q[:, [0, 3, 1]])]); P = np.stack([X, H(X, Z), Z], -1).reshape(-1, 3)
    nrm = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(nrm[:, 1:2] < 0, T[:, [0, 2, 1]], T)
    from mathutils.bvhtree import BVHTree; bvh = BVHTree.FromPolygons(P.tolist(), T.tolist(), all_triangles=True)
    def y(x, z, top=0): l = bvh.ray_cast(Vector((float(x), 500., float(z))), Vector((0, -1, 0)), 1000)[0]; return None if l is None else l[1]
    W.y = y; W.P, W.T = P, T
    if fine:       # cut the triangles near the middle finely; they stay flat, so the folds stay hard
        for lim, _ in ((fine, 0), (fine * .55, 0), (fine * .25, 0)):
            c = P[T].mean(1); nr = np.hypot(c[:, 0] - F_[0, 0], c[:, 2] - F_[0, 1]) < lim; t = P[T[nr]]; a, b, c = t[:, 0], t[:, 1], t[:, 2]; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2; k = len(P); m = len(t); P = np.concatenate([P, a, b, c, ab, bc, ca]); i = k + np.arange(m); I = lambda q: i + q * m; T = np.concatenate([T[~nr], np.stack([I(0), I(3), I(5)], 1), np.stack([I(3), I(1), I(4)], 1), np.stack([I(5), I(4), I(2)], 1), np.stack([I(3), I(4), I(5)], 1)])
    m = paper_mat(S, col, ink=.85, contour=contour, grid=grid, front=front, thin=.05); W.ground = o = S.mesh('blank ground', P, T, [m]); W.objs['ground'] = o
    if front: put(o, 'wc', np.minimum(front.w(P[:, 0], P[:, 2]) + front.lag, FAR))
    # ---- mountains folded out of the same sheet, with pen lines on their ridges
    HP, HT, IP, IT, n1, n2 = [], [], [], [], 0, 0; placed = []; tries = 0
    while len(placed) < hills and tries < 9000:
        tries += 1; u = R.random() ** .62; d = ring[0] + (ring[1] - ring[0]) * u; a = R.random() * 6.283; x, z = o0[0] + np.cos(a) * d, o0[1] + np.sin(a) * d; r = (9 + 80 * u) * R.uniform(.7, 1.3); h = r * R.uniform(.62, 1.15) * tall
        if away(x, z) < width * 1.6 + r * 1.35 or any(np.hypot(x - q[0], z - q[1]) < .62 * (r + q[2]) for q in placed): continue
        if edge is not None and (np.array([x, z]) - p0) @ nn > -r * 1.4: continue
        yy = y(x, z)
        if yy is None: continue
        placed.append((x, z, r, h, yy)); p, t, rid = origami(r, h, seed * 1000 + tries); p = p + [x, yy - .10 * r * .5, z]; HP.append(p); HT.append(t + n1); n1 += len(p)
        for q in rid: v, w = _ribbon(p[q] + [0, .02 * h * .1, 0], .0034 * d + .05, R); IP.append(v); IT.append(w + n2); n2 += len(v)
    W.hills = placed
    if placed: W.objs['hills'] = S.mesh('paper hills', np.concatenate(HP), np.concatenate(HT), [paper_mat(S, tuple(np.array(col) * 1.06), sp=2.4, thin=.12, front=front)]); W.objs['ridges'] = S.mesh('ridge ink', np.concatenate(IP), np.concatenate(IT), [ink_line(S)]); W.objs['ridges'].visible_shadow = False
    if placed and front:
        p = points(W.objs['hills']); put(W.objs['hills'], 'wc', np.minimum(front.w(p[:, 0], -p[:, 1]) + front.lag, FAR)); p = points(W.objs['ridges']); front.sink(W.objs['ridges'], p * [1, 1, 1] - [0, 0, .6], blender=True)
    # ---- drawings cut out and stood up
    if cards:
        pl = []; tries = 0
        while len(pl) < cards and tries < 20000:
            tries += 1; d = width * 1.15 + 6 + (300 - width) * R.random() ** 1.7; b = F_[R.integers(len(F_))]; a = R.random() * 6.283; x, z = b[0] + np.cos(a) * d, b[1] + np.sin(a) * d
            if fbm(np.array([x / 38.]), np.array([z / 38.]), 2, 77)[0] < .46 or away(x, z) < width * 1.15: continue
            if any(np.hypot(x - q[0], z - q[1]) < q[2] * 1.05 for q in placed): continue
            if edge is not None and (np.array([x, z]) - p0) @ nn > -3: continue
            yy = y(x, z)
            if yy is None: continue
            k = ('pine', 'round', 'grove', 'bush', 'hump')[R.choice(5, p=[.34, .20, .24, .12, .10])]; pl.append((x, yy - .08, z, R.normal(0, .55) + (0 if R.random() < .8 else 3.14), {'pine': 7, 'round': 6, 'grove': 8.5, 'bush': 3, 'hump': 9}[k] * R.uniform(.75, 1.35), k))
        W.cards = pl; W.objs['cards'] = globals()['cards'](S, pl, seed=seed, front=front)
        if front and grow:         # every drawn tree becomes the real one
            G = {'pine': ('pine', 1.25), 'round': ('oak', 1.15), 'grove': ('birch', 1.1), 'bush': ('bush', 1.)}; q = [(x, z, *((lambda g: (g[0], h * g[1] / height(g[0])))(G[k]))) for x, _, z, _, h, k in pl if k in G]; q += [(x + R.normal() * 3.2, z + R.normal() * 3.2, ('pine', 'oak')[i % 2], h * .8 / height(('pine', 'oak')[i % 2])) for i, (x, _, z, _, h, k) in enumerate(pl) if k == 'grove']; W.wood = wood(S, front, y, q)
    if edge is not None: W.objs['lip'] = _lip(S, W, p0, nn, e1, tear, cell, seed, col)
    return W
def ink_line(S):
    def b(N): return N('ShaderNodeBsdfDiffuse', 0, Color=INK)
    return S.mat('ink line', b)
def _lip(S, W, p0, nn, e1, tear, cell, seed, col, half=70., res=.16):
    """the torn border: a frayed white strip that hangs over the end of the world"""
    a = np.arange(-half, half, res); R = np.random.default_rng(seed + 9); rows = []; f1 = fbm(a / 1.3, a * 0 + 1.7, 5, 31); f2 = fbm(a / .5, a * 0 + 4.7, 4, 33); out = [(-.62 - .35 * f1, -.10), (-.30 - .30 * f2, .022), (.1 + 1.1 * (f1 - .3), -.02), (.45 + 1.7 * (f1 - .3) + .5 * f2, -.17 - .25 * f2)]
    q = tear(a)
    for d, dy in out:
        b = -q + d; x, z = p0[0] + a * e1[0] + b * nn[0], p0[1] + a * e1[1] + b * nn[1]; bi = np.minimum(b, -q - .15); xi, zi = p0[0] + a * e1[0] + bi * nn[0], p0[1] + a * e1[1] + bi * nn[1]; hh = np.array([W.y(i, j) for i, j in zip(xi, zi)], object); ok = np.array([h is not None for h in hh]); hh = np.interp(a, a[ok], hh[ok].astype('f8')); rows.append(np.stack([x, hh + dy, z], 1))
    under = rows[-1] + [0, -.05, 0] - np.array([nn[0], 0, nn[1]]) * .1; back = rows[0] + [0, -.45, 0]; rows += [under, back]; P = np.concatenate(rows); n = len(a); i = np.arange(n - 1); T = np.concatenate([np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]) + k * n for k in range(len(rows) - 1)]); return S.mesh('torn edge', P, T, [paper_mat(S, (.93, .89, .80), ink=0., thin=.25)])
# =============================================================================================== plants
def _static(S, id, clip=None):
    """one mesh of a game model, for planting (its first picture)"""
    from actors import folder; from pipload import Model; d = folder(id); m = Model(d); c = clip or list(m.M['clips'])[0]; J, buf = m.clip(c); P, T, U, mats, MI, n = [], [], [], [], [], 0
    for i, me in enumerate(J['meshes']):
        mt = J['mats'][me['mat'][0]]
        if me['type'] in ('Sprite', 'Points', 'Line') or mt['blending'] == 'Additive': continue
        v = m.verts(c, 0, i)
        if v is None: continue
        t, A = m.geo(me['geo']); bk = m.M['bakes'].get(mt.get('bake') or '', {}); alb = bk.get('albedo') or (m.M['textures'].get(mt.get('map') or '', {}) or {}).get('file')
        if not alb or 'uv' not in A: continue
        uv = A['uv'].copy()
        if not mt['flipY']: uv[:, 1] = 1 - uv[:, 1]
        for q in v: P.append(q); T.append(t + n); U.append(uv[t]); MI += [len(mats)] * len(t); n += len(q)
        mats.append(S.paint(d + '/' + alb, leaf=.22, tint='inst', bump=.4))
    return S.mesh('lib ' + id, np.concatenate(P), np.concatenate(T), mats, uv=np.concatenate(U), mi=np.array(MI), link=False)
_HT = {}
def height(id):
    """how tall a game model is"""
    if id not in _HT: from actors import folder; from pipload import Model; m = Model(folder(id)); c = list(m.M['clips'])[0]; V = [m.verts(c, 0, i) for i in range(len(m.clip(c)[0]['meshes']))]; _HT[id] = max(v[..., 1].max() for v in V if v is not None)
    return _HT[id]
def wood(S, F, y, places, tint=.14, hinge=1., seed=3, late=.22):
    """game trees and bushes that swing up with the front. places: (x, z, name, size) or (x, z, name, size, yaw)"""
    R = np.random.default_rng(seed); names = list(dict.fromkeys(p[2] for p in places)); L = [_static(S, n) for n in names]; pos = np.array([(p[0], (y(p[0], p[1]) or 0) - .06, p[1]) for p in places], 'f8'); idx = np.array([names.index(p[2]) for p in places]); o = S.plant('wood', L, pos, np.array([p[4] if len(p) > 4 else R.random() * 6.28 for p in places]), np.array([p[3] for p in places], 'f8'), idx, 1 + (R.random((len(places), 3)) - .5) * tint * 2)
    ids = np.concatenate([np.repeat(np.where(idx == k)[0], len(ob.data.vertices)) for k, ob in enumerate(L)]); return F.rise(o, bv(pos)[ids], blender=True, late=(late * R.random(len(places)))[ids], hinge=hinge) if F else o
def _tufts(S):
    """small plants, one colour attribute 'shade' (rgb) each: 4 grass clumps, 3 clovers with leaves, 4 flowers"""
    L = []; m = S.vcol('shade', rough=.6, leaf=.5, inst=True, spec=.2)
    def grass(r, n=7, h=.42):
        P, T, C = [], [], []
        for b in range(n):
            an, lean, w, ht = r.random() * 6.28, r.uniform(.12, .55), r.uniform(.014, .026), h * r.uniform(.55, 1.2); d = np.array([np.cos(an), 0, np.sin(an)]); sd = np.array([-d[2], 0, d[0]]); o = np.array([r.normal() * .06, 0, r.normal() * .06]); i = len(P); g = np.array([.34, .50, .075]) * r.uniform(.75, 1.25)
            for u in (0, .4, .75): e = o + d * lean * ht * u * u + np.array([0, ht * u, 0]); ww = w * (1 - .55 * u); P += [e - sd * ww, e + sd * ww]; C += [g * (.45 + .8 * u)] * 2
            P.append(o + d * lean * ht + np.array([0, ht * .97, 0])); C.append(g * 1.4); T += [[i, i + 1, i + 3], [i, i + 3, i + 2], [i + 2, i + 3, i + 5], [i + 2, i + 5, i + 4], [i + 4, i + 5, i + 6]]
        return P, T, C
    def stem(P, T, C, a, b, w=.008, c=(.16, .30, .05)): i = len(P); a, b = np.array(a, 'f8'), np.array(b, 'f8'); P += [a + [w, 0, 0], a - [w, 0, 0], a + [0, 0, w], b]; C += [np.array(c)] * 4; T += [[i, i + 1, i + 3], [i + 1, i + 2, i + 3], [i + 2, i, i + 3]]
    def leaf(P, T, C, c, a, r, g):
        d = np.array([np.cos(a), 0, np.sin(a)]); e = np.array([-d[2], 0, d[0]]); i = len(P); P += [np.array(c), c + d * r * .55 - e * r * .50 + [0, .20 * r, 0], c + d * r * 1.0 - e * r * .26 + [0, .16 * r, 0], c + d * r * .86 + [0, .02, 0], c + d * r * 1.0 + e * r * .26 + [0, .16 * r, 0], c + d * r * .55 + e * r * .50 + [0, .20 * r, 0]]; C += [g * .7, g, g * 1.15, g * 1.7, g * 1.15, g]; T += [[i, i + 2, i + 1], [i, i + 3, i + 2], [i, i + 4, i + 3], [i, i + 5, i + 4]]
    for v in range(4): L.append(grass(np.random.default_rng(50 + v)))
    for v in range(3):
        r = np.random.default_rng(70 + v); P, T, C = [], [], []
        for k in range(4):
            o = np.array([r.normal() * .13, 0, r.normal() * .13]); h = r.uniform(.12, .27); c = o + [r.normal() * .04, h, r.normal() * .04]; stem(P, T, C, o, c); a0 = r.random() * 6.28; g = np.array([.115, .34, .060]) * r.uniform(.8, 1.3); n = 4 if (v == 0 and k == 0) else 3; [leaf(P, T, C, c, a0 + 2 * np.pi * i / n, r.uniform(.085, .125), g) for i in range(n)]
        L.append((P, T, C))
    V, Fc = ico(1)
    for v, (col, cen) in enumerate((((.95, .93, .86), (.95, .80, .72)), ((.93, .34, .47), (.98, .72, .74)), ((1., .66, .08), (.75, .30, .03)), ((.40, .42, .95), (1., .8, .25)))):
        r = np.random.default_rng(90 + v); P, T, C = [], [], []
        for k in range(2):
            o = np.array([r.normal() * .09, 0, r.normal() * .09]); h = r.uniform(.28, .46); c = o + [r.normal() * .06, h, r.normal() * .06]; stem(P, T, C, o, c, .010)
            if v < 2: q = V * .070 * (1 + .22 * r.random((len(V), 1))) * [1, .9, 1] + c; i = len(P); P += list(q); C += [np.array(cen) if y_ < c[1] - .01 else np.array(col) * r.uniform(.85, 1.1) for y_ in q[:, 1]]; T += (Fc + i).tolist()         # clover heads
            else:
                n = 7
                for i in range(n): a = 2 * np.pi * i / n; d = np.array([np.cos(a), .25, np.sin(a)]); e = np.array([-np.sin(a), 0, np.cos(a)]); j = len(P); P += [c, c + d * .08 - e * .032, c + d * .125, c + d * .08 + e * .032]; C += [np.array(col) * .8, np.array(col), np.array(col) * 1.1, np.array(col)]; T += [[j, j + 2, j + 1], [j, j + 3, j + 2]]
                q = V * .032 + c + [0, .012, 0]; j = len(P); P += list(q); C += [np.array(cen)] * len(q); T += (Fc + j).tolist()
            leaf(P, T, C, o + [0, .05, 0], r.random() * 6.28, .11, np.array([.14, .34, .06]))
        L.append((P, T, C))
    return [S.mesh('tuft%d' % i, np.array(p), np.array(t), [m], col=np.array(c), colname='shade', link=False) for i, (p, t, c) in enumerate(L)]
def sprout(S, F, y, xz, when=None, size=(.6, 1.3), mix_=(.62, .22, .16), seed=2, late=.12, gone=None):
    """small plants at the given points (n,2)"""
    R = np.random.default_rng(seed + 1000); L = _tufts(S); n = len(xz); g = R.choice(3, n, p=mix_); idx = np.where(g == 0, R.integers(0, 4, n), np.where(g == 1, 4 + R.integers(0, 3, n), 7 + R.choice(4, n, p=(.42, .26, .20, .12)))); h = np.array([(lambda v: np.nan if v is None else v)(y(a, b)) for a, b in xz]); q = ~np.isnan(h); xz, idx, h = np.asarray(xz)[q], idx[q], h[q]; w = None if when is None else np.asarray(when)[q]; n = len(xz); pos = np.stack([xz[:, 0], h - .015, xz[:, 1]], 1)
    tint = (.82 + .36 * R.random((n, 1))) * (1 + (R.random((n, 3)) - .5) * [.26, .10, .2]); o = S.plant('sprouts%d' % seed, L, pos, R.random(n) * 6.28, R.uniform(*size, n) * np.where(idx > 6, 1.15, 1.), idx, tint); ids = np.concatenate([np.repeat(np.where(idx == k)[0], len(ob.data.vertices)) for k, ob in enumerate(L)]); return F.rise(o, bv(pos)[ids], blender=True, late=(late * R.random(n))[ids], when=None if w is None else w[ids])
def meadow(S, F, y, center, r, n=6000, seed=2, inner=0., near=2.4, skip=None, **k):
    """grass, clover and flowers in a circle round (x, z), thicker toward the middle"""
    R = np.random.default_rng(seed); q = inner + (r - inner) * R.random(n) ** (1 / near * 1.6); a = R.random(n) * 6.283; xz = np.stack([center[0] + q * np.cos(a), center[1] + q * np.sin(a)], 1); xz = xz if skip is None else xz[~np.asarray(skip(xz[:, 0], xz[:, 1]))]; return sprout(S, F, y, xz, seed=seed, **k)
def trail(S, path, t0, t1, y, r=1.5, every=.30, phase=0., side=.24, dens=26., speed=5.5, falls=None, seed=8, late=.10, flakes=True, gold=5.):
    """where Pip's boots land the paper turns to meadow. path(t) -> game matrix or (x, z)"""
    def at(t): m = np.asarray(path(t)); return (m[0, 3], m[2, 3]) if m.shape == (4, 4) else (m[0], m[-1])
    R = np.random.default_rng(seed)
    if falls is None:
        falls = []; t = t0 + phase; i = 0
        while t < t1: a, b = np.array(at(t)), np.array(at(t + .02)); d = b - a; d /= max(np.linalg.norm(d), 1e-6); s_ = side * (1 if i % 2 else -1); falls.append((t, a[0] - d[1] * s_, a[1] + d[0] * s_)); t += every; i += 1
    A = np.array(falls, 'f8'); rr = r * R.uniform(.72, 1.25, len(A))
    def when(x, z):
        x, z = np.asarray(x, 'f8'), np.asarray(z, 'f8'); out = np.full(x.shape, FAR); wob_ = 1 + .55 * (fbm(x / .7, z / .7, 3, 12) - .5) * 2
        for (t, a, b), q in zip(A, rr): d = np.hypot(x - a, z - b) * wob_; out = np.minimum(out, np.where(d < q, t + .02 + (d / speed) ** 1.25 * 1.35, FAR))
        return out
    F = Front(S, when, edge=.022, gold=gold, climb=.10, lag=.0, pop=(15., .40)); res = .09; lo, hi = A[:, 1:].min(0) - r * 1.4, A[:, 1:].max(0) + r * 1.4; gx, gz = np.arange(lo[0], hi[0], res), np.arange(lo[1], hi[1], res)
    from scipy.spatial import cKDTree; X, Z = np.meshgrid(gx, gz); j = R.uniform(-.3, .3, (2,) + X.shape) * res; X, Z = X + j[0], Z + j[1]; D, _ = cKDTree(A[:, 1:]).query(np.stack([X, Z], -1)); use = D < r * 1.35; i = -np.ones(X.shape, int); i[use] = np.arange(use.sum()); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 4); q = q[(q >= 0).all(1)]; T = np.concatenate([q[:, [0, 2, 1]], q[:, [1, 2, 3]]]); x, z = X[use], Z[use]; h = np.array([(y(a, b) if y(a, b) is not None else -50) for a, b in zip(x, z)], 'f8'); w = when(x, z)
    cx = (.5 * (fbm(x / .35, z / .35, 2, 3) - .5)); P = np.stack([x, h + .022 + .035 * np.clip(cx + .5, 0, 1), z], 1)
    def b(N):
        g = N('ShaderNodeGroup'); g.node_tree = F.sg; N.l.new(N.attr('wc', 'Fac'), g.inputs[0]); return N('ShaderNodeMixShader', 0, i0=g.outputs[0], i1=N('ShaderNodeAddShader', 0, i0=N('ShaderNodeBsdfTransparent', 0), i1=N('ShaderNodeEmission', 0, Color=GOLD, Strength=N.math('MULTIPLY', g.outputs[1], gold))), i2=N('ShaderNodeAddShader', 0, i0=grass_bsdf(N), i1=N('ShaderNodeEmission', 0, Color=GOLD, Strength=N.math('MULTIPLY', g.outputs[1], gold))))
    o = S.mesh('trail', P, T, [S.mat(('trail', id(F)), b)]); put(o, 'wc', w); o.visible_shadow = False
    n = int(dens * np.pi * r * r * len(A) * .6); k = R.integers(0, len(A), n); a, q = R.random(n) * 6.283, np.sqrt(R.random(n)) * rr[k] * .92; xz = np.stack([A[k, 1] + q * np.cos(a), A[k, 2] + q * np.sin(a)], 1); w = when(xz[:, 0], xz[:, 1]); ok = w < FAR; sp = sprout(S, F, y, xz[ok], when=w[ok], seed=seed, late=late, mix_=(.56, .26, .18), size=(.55, 1.2)); F.trail = o; F.sprouts = sp; F.falls = A
    if flakes:
        m = 9 * len(A); k = R.integers(0, len(A), m); vx, vz, vy = R.normal(0, 1.1, m), R.normal(0, 1.1, m), R.uniform(1.2, 4.2, m); lf = R.uniform(.35, .9, m); y0 = np.array([y(A[i, 1], A[i, 2]) or 0 for i in k])
        def f(t, p0, ph): b_ = t - A[k, 0]; c = np.clip(b_, 0, 9); e = (1 - np.exp(-2.4 * c)) / 2.4; return np.stack([A[k, 1] + vx * e, y0 + .05 + vy * e - 1.6 * c * c, A[k, 2] + vz * e], 1), np.where(b_ <= 0, 0, np.clip((lf - c) / lf, 0, 1))
        F.sparks = drift(S, f'trailbits{seed}', m, ((-1, -1, -1), (1, 1, 1)), size=.055, cols=((1., .62, .20), (1., .78, .38)), shape='mote', glow=8., burst=f, seed=seed)
    return F
# =============================================================================================== the brass pin
def pin(S, path, stones=None, size=1.15, y=None, name='pin', wind=1.):
    """the brass survey pin with its red pennant, on a spike (the game's model without its heap of stones). path(t): its matrix, the origin is where the brass foot meets the ground
    (knob 1 m above it, spike .6 m below). stones=(Front, (x, y, z)): the heap of stones pushes up round it when that front starts"""
    from actors import Actor; import bmesh; f = lambda t: path(t) @ TRS((0, 0, 0), s=size) @ TRS((0, -.76, 0)); A = Actor(S, 'surveypin', [(-9., 'plant', 0., wind)], f, name=name, rough=.38, bump=.2, loop=('plant',)); o = A.obj[('base', 0)]; o.modifiers.clear(); P = bv(A.m.verts('plant', 0, 0)[0]).astype('f4'); o.data.vertices.foreach_set('co', P.ravel()); S.move(o, f); T = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', T); lab, _, _ = _islands(P, T.reshape(-1, 3), grow=-9.); lo = np.full(lab.max() + 1, 1e9); np.minimum.at(lo, lab, P[:, 2]); wid = np.zeros(lab.max() + 1); np.maximum.at(wid, lab, np.hypot(P[:, 0], P[:, 1])); brass = (lo > .6)[lab]
    def cut(me, bad): b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.where(bad)[0]], context='VERTS'); b.to_mesh(me); b.free()
    if stones:
        F, c = stones; q = o.copy(); q.data = o.data.copy(); q.animation_data_clear(); S.root.objects.link(q); cut(q.data, brass); q.matrix_world = Matrix.Identity(4); v = points(q) * size * [1., 1., .62] + bv(np.array(c)) - [0, 0, .06]; q.data.vertices.foreach_set('co', v.astype('f4').ravel()); F.rise(q, c, late=.04 + .10 * np.random.default_rng(2).random(), when=float(F.w(c[0], c[2]))); A.stones = q
    cut(o.data, ~brass); a = np.linspace(0, 2 * np.pi, 7)[:-1]; ringp = lambda r, h: np.stack([np.cos(a) * r, np.full(6, h), np.sin(a) * r], 1); V = np.concatenate([ringp(.075, .72), ringp(.055, .52), [[0, .24, 0]]]); i = np.arange(6); j = (i + 1) % 6; Tt = np.concatenate([np.stack([i, j, i + 6], 1), np.stack([j, j + 6, i + 6], 1), np.stack([i + 6, j + 6, np.full(6, 12)], 1)]); sp = S.mesh(name + ' spike', V, Tt, [S.plain((.80, .46, .11), rough=.3, metal=.85)]); S.move(sp, f); A.spike = sp; return A
# =============================================================================================== the shock
def ring(S, c, R, y=0., k=6., col=(1., .66, .26), width=1.6, wall=1.1, n=288, name='shock'):
    """a ring of light on the ground: a sharp bright front, a soft tail inside it and a low curtain of light standing on it. R(t) metres, k = brightness (number or f(t)), width of the tail in metres"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(a), np.sin(a); u = np.array([-1., -.55, -.22, -.05, .0, .06]); g = np.array([0., .05, .22, .8, 1., 0.]); up = np.array([.0, .12, .45, 1.]); gu = np.array([.55, .30, .08, 0.]); rng = np.random.default_rng(4); jag = 1 + .5 * (np.interp(np.arange(n), np.linspace(0, n, 40), np.r_[(q := rng.random(39)), q[0]]) - .5)
    hy = y if callable(y) else (lambda x, z: y)
    def f(t):
        r = max(float(R(t)), .02); w = min(width, r * .9); P = []
        for q in u: rr = np.maximum(r + q * w * jag, .001); x, z = c[0] + ca * rr, c[1] + sa * rr; P.append(np.stack([x, np.array([(hy(i, j) or 0.) for i, j in zip(x, z)]) + .05, z], 1))
        for q in up: P.append(P[4] + np.array([0, 1., 0]) * (q * wall * min(1, r / 2.5) * jag)[:, None])
        return np.concatenate(P)
    m = len(u); i = np.arange(n); j = (i + 1) % n; T = [np.concatenate([np.stack([i + r_ * n, j + r_ * n, i + (r_ + 1) * n], 1), np.stack([j + r_ * n, j + (r_ + 1) * n, i + (r_ + 1) * n], 1)]) for r_ in [*range(m - 1), *range(m, m + len(up) - 1)]]; val = np.repeat(np.concatenate([g, gu]), n) * np.tile(jag, m + len(up)); ma = bpy.data.materials.new(name); ma.use_nodes = True; ma.node_tree.nodes.clear(); N = Nodes(ma.node_tree); st = N('ShaderNodeValue'); e = N('ShaderNodeEmission', 0, Color=col, Strength=N.math('MULTIPLY', N.math('POWER', N.attr('light', 'Fac'), 1.5), st.outputs[0])); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeAddShader', 0, i0=N('ShaderNodeBsdfTransparent', 0), i1=e)); ma.cycles.emission_sampling = 'NONE'; ge = N('ShaderNodeNewGeometry'); fc = N.math('MAXIMUM', N.step(.08, .75, N.math('ABSOLUTE', N.vmath('DOT_PRODUCT', ge.outputs['Normal'], ge.outputs['Incoming'], 1))), N.step(.5, .9, N.math('ABSOLUTE', N.xyz(ge.outputs['Normal'])[2]))); q = e.node.inputs['Strength'].links[0].from_socket; N.l.new(N.math('MULTIPLY', q, fc), e.node.inputs['Strength'])      # the curtain melts away where it turns edge-on
    if callable(k): S.each(st.outputs[0], k)
    else: st.outputs[0].default_value = float(k)
    o = deform(S, name, f, np.concatenate(T), [ma], attrs={'light': val}); o.visible_shadow = o.visible_diffuse = False; return o
# =============================================================================================== the ink of the paper world
def wet_ink(S, gain=1., thin=.3, rough=.13, skin=False, run=.10, top=1., vary=.12):
    """blue-black and wet: hard facets that mirror only a cold sky, never the paper's brown; violet on one facet in thirty. skin=True: long wet lines run down it (the mesh needs coat(..))"""
    def b(N):
        M = N.math; r = N.attr('facet', 'Fac'); P = N('ShaderNodeNewGeometry').outputs['Position']; base = N.mix(N.step(.55, 1., r), np.array((.0022, .0030, .0085)) * gain, np.array((.0065, .0095, .028)) * gain); lines = 0.; k = {}
        if skin:
            ck = N('ShaderNodeValue'); ck.name = 'clock'; u, v = N.attr('su', 'Fac'), N.attr('sv', 'Fac'); v = M('SUBTRACT', v, M('MULTIPLY', ck.outputs[0], 2.2)); h = N.noise(N.vec(M('MULTIPLY', u, 1.), M('MULTIPLY', v, run), 0.), .85, 2., .55); lines = N.step(.60, .74, h); k['Normal'] = N('ShaderNodeBump', 0, Strength=.55, Distance=.5, Height=h)
        else: h = N.noise(P, 2.2, 2.); k['Normal'] = N('ShaderNodeBump', 0, Strength=.18, Distance=.12, Height=h)
        ro = N.mix(lines, M('ADD', rough, M('MULTIPLY', r, vary)), .055); col = N.mix(N.step(.955, .975, r), (.36, .50, 1.), (.66, .34, 1.)); fr = M('MINIMUM', N('ShaderNodeFresnel', 0, IOR=1.9, **k), .42 * top); fr = M('ADD', fr, M('MULTIPLY', lines, .22)) if skin else fr
        return N('ShaderNodeMixShader', 0, i0=fr, i1=N('ShaderNodeBsdfDiffuse', 0, Color=base), i2=N('ShaderNodeBsdfGlossy', 0, Color=col, Roughness=ro, **k))
    key = ('wet ink', gain, thin, rough, skin, run, top, vary); new = key not in S.mats; m = S.mat(key, b, thin)
    if skin and new: S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t)
    return m
def coat(K):
    """tells a wave (ink.wave) where on its skin every point is, so that wet_ink(skin=True) can run down it"""
    put(K.obj, 'su', K.U); put(K.obj, 'sv', K.V * 4.3 * K.Hm); return K
def ground(W, x0, x1, z0, z1, step=3., smooth=0.):
    """the blank sheet's height as a fast function of arrays (for ink.flood); outside the sheet: its edge"""
    from scipy.ndimage import map_coordinates; gx, gz = np.arange(x0, x1 + step, step), np.arange(z0, z1 + step, step); Y = np.array([[np.nan if (q := W.y(a, b)) is None else q for a in gx] for b in gz], 'f8'); Y = np.where(np.isnan(Y), np.nanmin(Y), Y)
    if smooth: from scipy.ndimage import gaussian_filter; Y = gaussian_filter(Y, smooth / step)
    return lambda x, z: map_coordinates(Y, [(np.asarray(z, 'f8') - z0) / step, (np.asarray(x, 'f8') - x0) / step], order=1, mode='nearest')
def cold(S, at, frm, size, power, col=(.42, .58, 1.)):
    """one big cold window of sky that only the ink mirrors (give it to only(..))"""
    return S.area(frm, at, size, col, power)
def kick(S, falls, y, n=16, size=.13, name='kicked', seed=6, back=4.):
    """bits of the sheet that burst up under every footfall: falls = [(t, x, z)]"""
    A = np.array(falls, 'f8'); m = n * len(A); R = np.random.default_rng(seed); k = np.repeat(np.arange(len(A)), n); y0 = np.array([(y(a, b) or 0.) for _, a, b in A])[k]; v = np.stack([R.normal(0, 1.5, m), R.uniform(1.4, 5.2, m), R.normal(-back, 1.6, m)], 1); lf = R.uniform(.35, .85, m)
    def f(t, p0, ph): u = t - A[k, 0]; c = np.clip(u, 0, 9); e = (1 - np.exp(-1.6 * c)) / 1.6; return np.stack([A[k, 1] + v[:, 0] * e, y0 + .04 + v[:, 1] * e - 3.2 * c * c, A[k, 2] + v[:, 2] * e], 1), np.where(u <= 0, 0, np.clip((lf - c) / (.4 * lf), 0, 1))
    return drift(S, name, m, ((-1, -1, -1), (1, 1, 1)), size=size, shape='paper', cols=((.88, .79, .62), (.95, .88, .74), (.78, .67, .48)), burst=f, seed=seed, spin=8., leaf=.4)
