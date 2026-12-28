"""The hare ranger and the fox weaver, from Christopher's own rigged models to game size.
     python3 tools/cast/characters.py <folder with the two GLBs>        writes src/extra/hare.json and src/extra/fox.json"""
import sys
from glb import Glb
from bake import *

# how many of each part's triangles to keep, and how big it is painted: the face gets the most of both
RULES = {
    'Callisto-Hare': dict(group='hare', keep=[('head ear', .82, 2.3), ('curl hair ribbon neck', .55, 1.4), ('hand fingers thumb grip', .45, 1.), ('foot', .17, .8), ('shin thigh', .27, .85), ('bow sword knife pouch lantern charm chain', .42, 1.), ('', .33, 1.15)]),
    'Europa-Fox': dict(group='fox', keep=[('head ear mask', .9, 2.2), ('hair', .62, 1.3), ('hand fingers thumb grip', .42, 1.), ('foot', .5, .8), ('shin thigh', .42, .8), ('skirt', .3, .9), ('tail', .75, .9), ('', .46, 1.15)]),
}
src = sys.argv[1]
for name, R in RULES.items():
    g = Glb('%s/assets_3d_characters_%s.glb' % (src, name)); img = g.image().convert('RGB'); _, _, A, T0 = next(g.prims()); P0 = A['POSITION'].astype('f8'); UV0 = A['TEXCOORD_0']
    sk = g.j['skins'][0]; bones = [g.j['nodes'][i]['name'] for i in sk['joints']]; W = g.world(); rest = np.array([W[i][:3, 3] for i in sk['joints']])
    par = {c: i for i, n in enumerate(g.j['nodes']) for c in n.get('children', [])}; parent = [sk['joints'].index(par[i]) if par.get(i) in sk['joints'] else -1 for i in sk['joints']]
    first, T = weld(P0, T0); P = P0[first]; JN = A['JOINTS_0'][first].astype(int); WT = A['WEIGHTS_0'][first]
    dom = JN[np.arange(len(P)), WT.argmax(1)]; lab = parts(T, len(P)); ft = lab[T[:, 0]]; print(name, len(T), 'triangles in', lab.max() + 1, 'pieces')
    # every loose piece belongs to the bone that holds most of it
    votes = np.zeros((lab.max() + 1, len(bones))); np.add.at(votes, (lab[T].ravel(), dom[T].ravel()), 1); own = votes.argmax(1)
    rule = np.array([next(i for i, (w, _, _) in enumerate(R['keep']) if w == '' or any(bones[b].startswith(x) for x in w.split())) for b in own])
    N, G = [], []
    for i, (w, keep, gain) in enumerate(R['keep']):
        t = T[rule[ft] == i]
        if not len(t): continue
        s = simplify(P, t, keep); N.append(s); G.append(np.full(len(s), gain)); print('   %-46s %6d -> %5d' % (w or 'the rest', len(t), len(s)))
    T1 = np.concatenate(N); gain = np.concatenate(G); keepA = normals(P, T1)[1] > 1e-10; T1 = T1[keepA]; gain = gain[keepA]
    size = 1024; V, F, U = unwrap(P, T1, size, gain); F, o = order(F, len(V)); V = V[o]; U = U[o]
    pic = bake(P[V], F, U, size, paint_from(P0, T0, UV0, img)); pic.save('/tmp/cast-%s.png' % R['group']) if '--proof' in sys.argv else None
    # weights: the four strongest, as whole parts of 255
    w = WT[V] / WT[V].sum(1, keepdims=True); w = np.round(w * 255).astype(int); w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1); j = np.where(w > 0, JN[V], 0)
    lo, hi = P[V].min(0), P[V].max(0); k = 65535 / (hi - lo).max()
    data = squeeze([F, np.round((P[V] - lo) * k), np.round(U * 65535), j, w])
    print('   %d triangles, %d vertices, height %.3f' % (len(F), len(V), hi[1]))
    meta = dict(tris=len(F), verts=len(V), lo=lo.round(6).tolist(), k=1 / k, bones=bones, parent=parent, rest=np.round(rest, 5).tolist())
    write(R['group'], {R['group'] + '_meta': json.dumps(meta, separators=(',', ':')), R['group'] + '_mesh': data, R['group'] + '_atlas': webp(pic)})
