"""Landmark pieces for the levels, from Christopher's ruin kit: walls, a broken tower, a gateway, giant trees, mushrooms.
     python3 tools/cast/ruins.py <3d-model-construction-fantasy-resource-/kit folder>      writes src/extra/ruin_<piece>.json, one each
Only the shapes are kept (no pictures): every triangle carries what it is made of and a random number, and shared/cast.js
paints it: warm sandstone in courses of blocks, moss, bark and leaves in the game's own colours. The kit's flat ivy pictures
become real little leaves, and shaggy tufts are planted along the tops of the walls."""
import sys
from glb import Glb
from bake import *

KIT = sys.argv[1] + '/models/pieces/'
STONE, TRIM, INSIDE, RUBBLE, WOOD, BARK, LEAF, IVY, TUFT, FLAG, CAP, GILL, GLOW, FLESH = range(14)      # shared/cast.js paints by these numbers
KINDS = dict(stone=STONE, stoneIn=INSIDE, dressed=TRIM, rubble=RUBBLE, wood=WOOD, flag=FLAG, bark=BARK, canopy=LEAF, shroomCap=CAP, gills=GILL, glowMush=GLOW, flesh=FLESH, ground=RUBBLE)
# piece: (kit file, share of triangles kept by material, how shaggy the tops are, how leafy the ivy is)
LIST = {
    'tower': ('tower_ruin', dict(dressed=.8), 1.3, 1.),
    'wall': ('wall_ruin_24m', {}, 1.1, 1.),
    'breach': ('wall_broken_8m', {}, 1.2, 1.2),
    'gate': ('gate_block', dict(dressed=.75), 1.4, 1.),
    'oak': ('giant_oak_far', dict(canopy=.42, bark=.7), 0, 0),
    'stump': ('giant_stump', dict(bark=.8, canopy=.7), 0, 0),
    'shrooms': ('giant_mushroom_cluster', dict(shroomCap=.24, gills=.3, flesh=.4, glowMush=.12), 0, 0),
}
rng = np.random.default_rng(11)


def leaf(at, out, size, droop):
    """one ivy leaf: two triangles folded along the middle, facing out from the wall"""
    side = np.cross([0, 1, 0], out); side /= max(np.linalg.norm(side), 1e-9); a = rng.uniform(-.7, .7); s = side * np.cos(a) + np.array([0, 1, 0]) * np.sin(a); d = np.cross(s, out)
    d = d * np.sign(-d[1] or 1); tip = at + d * size + out * size * droop; l, r = at + s * size * .48 + d * size * .35 + out * size * .16, at - s * size * .48 + d * size * .35 + out * size * .16; return [[at, l, tip], [at, tip, r]]


for name, (file, keep, shag, leafy) in LIST.items():
    g = Glb(KIT + file + '.glb'); tris, kinds = [], []
    ivy = []
    for m, W, A, T in g.prims():
        k = m['name']; P = A['POSITION'].astype('f8') @ W[:3, :3].T + W[:3, 3]
        if k == 'ivy' or k == 'leaves': ivy.append((P, T)) if k == 'ivy' else None; continue
        if k not in KINDS: continue                                  # window lights, iron bars and crystals are left out
        if name == 'gate' and k in ('wood', 'flag'): continue        # no door left in an old gateway, and the path runs through it
        f, t = weld(P, T, 3); q = P[f]
        if name == 'oak' and k == 'canopy':          # without its leaf pictures the crown needs fuller clumps
            lab = parts(t, len(q)); mids = np.array([q[lab == i].mean(0) for i in range(lab.max() + 1)]); q = mids[lab] + (q - mids[lab]) * [1.55, 1.5, 1.55]
        if keep.get(k, 1) < 1: t = simplify(q, t, keep[k])
        t = t[normals(q, t)[1] > 1e-6]; tris.append(q[t]); kinds.append(np.full(len(t), KINDS[k]))
    X = np.concatenate(tris); K = np.concatenate(kinds); n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); area = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(area * 2, 1e-12)[:, None]
    more, mk = [], []
    if shag:      # shaggy tufts where anything mossy could sit: flat stone above knee height
        flat = (n[:, 1] > .8) & (K <= RUBBLE) & (X[:, :, 1].mean(1) > 1.1); idx = np.flatnonzero(flat)
        for i in idx:
            for _ in range(rng.poisson(area[i] * 2.4 * shag)):
                b = rng.dirichlet([1, 1, 1]); p = (X[i] * b[:, None]).sum(0); h = rng.uniform(.22, .55); a = rng.uniform(0, 6.28)
                for j in range(3):
                    c = a + j * 2.1; o = np.array([np.cos(c), 0, np.sin(c)]); w = np.array([-o[2], 0, o[0]]) * .1; more.append([p - w, p + w, p + o * h * .55 + [0, h * rng.uniform(.7, 1.1), 0]]); mk.append(TUFT)
    if name == 'gate':     # the kit's gateway has no ivy: hang some on both faces
        for z in (3.02, -3.02):
            for x0, x1, y1, y0 in ((-4, -2.4, 10.6, 3.2), (2.2, 4, 9.6, 5.2), (-1.6, 1.2, 10.4, 8.2)):
                a, b, c, d = [x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]; ivy.append((np.array([a, b, c, d], 'f8'), np.array([[0, 1, 2], [0, 2, 3]] if z > 0 else [[0, 2, 1], [0, 3, 2]])))
    for P, T in ivy if leafy else []:
        # each hanging picture is two triangles: grow a few strands down it, thick with leaves at the top
        for q in range(0, len(T), 2):
            c = P[np.unique(T[q:q + 2])]; y0, y1 = c[:, 1].min(), c[:, 1].max(); nn = np.cross(P[T[q, 1]] - P[T[q, 0]], P[T[q, 2]] - P[T[q, 0]]); nn /= np.linalg.norm(nn); nn[1] = 0; nn /= max(np.linalg.norm(nn), 1e-9)
            side = np.cross([0, 1, 0], nn); s = c @ side; mid = c.mean(0); w = np.ptp(s)
            for _ in range(int(5 * leafy)):
                u = rng.uniform(-.5, .5) * w; y = y1 + .1; end = y1 - (y1 - y0) * rng.uniform(.35, 1.)
                while y > end:
                    u += rng.normal(0, .07); d = (y1 - y) / max(y1 - y0, 1e-6); p = mid + side * u + nn * .06; p[1] = y
                    for l in leaf(p, nn, rng.uniform(.26, .44) * (1.1 - .4 * d), rng.uniform(.15, .5)): more.append(l); mk.append(IVY)
                    y -= rng.uniform(.13, .24)
    if more: X = np.concatenate([X, np.array(more)]); K = np.concatenate([K, mk])
    # one list of points for the whole piece; each triangle carries what it is and a random number of its own
    flatP = X.reshape(-1, 3); lo = flatP.min(0); k = 65535 / np.ptp(flatP, axis=0).max(); q = np.round((flatP - lo) * k).astype(int); u, inv = np.unique(q, axis=0, return_inverse=True); T = inv.ravel().reshape(-1, 3)
    # a triangle's leaf pairs share their number, so the two halves of a leaf match
    r = rng.integers(0, 256, len(T)); L = np.flatnonzero(K == IVY); r[L[1::2]] = r[L[::2]]; o = np.lexsort((T.min(1), K)); T, tag = T[o], (K * 256 + r)[o]
    data = squeeze([T, u, tag]); print('%-8s %5d triangles (%s)' % (name, len(T), ', '.join('%s %d' % (kn, (K == kv).sum()) for kn, kv in dict(KINDS, ivy=IVY, tuft=TUFT).items() if (K == kv).any())), 'size', np.ptp(flatP, axis=0).round(1), 'from', lo.round(1))
    write('ruin_' + name, {'ruin_' + name + '_meta': json.dumps(dict(tris=len(T), verts=len(u), lo=lo.round(4).tolist(), k=1 / k), separators=(',', ':')), 'ruin_' + name + '_mesh': data})
