"""The blades Pip can carry, from Christopher's own fantasy weapons, small enough for his paw: one shared picture, one file.
     python3 tools/cast/blades.py <fantasy-item-modeling-resource- folder> <The-cast-of-five folder>      writes src/extra/blades.json
Each ends up like makeCloverBlade(): the middle of the grip at the origin, the blade along +y, its flat facing +z."""
import sys
from glb import Glb
from bake import *

F, C = sys.argv[1] + '/collections/', sys.argv[2] + '/assets/3d/items/weapons/'
# file, triangles to keep, turn about z (degrees), where the hand holds it (y in the model's own size, after the turn),
# how tall it ends up, how much fuller than life it is made (x, z) so it reads on a phone, how big it is painted
LIST = [
    ('seaglass', F + 'ritual-items/models/01-Worn-pieces/03-sea-glass-knife.glb', 1500, 0, -.02, .90, 1.3, 1.6, 1.),
    ('acorn', F + 'ritual-items/models/01-Worn-pieces/02-acorn-knife.glb', 1700, 0, -.025, .95, 1.3, 1.6, 1.),
    ('compass', C + 'Compass-Blade.glb', 1792, 43.5, None, 1.08, 1., 1.15, 1.),
    ('frost', F + 'ritual-items/models/01-Worn-pieces/06-frost-scythe.glb', 1700, 0, -.09, 1.04, 1.0, 1.2, .9),
    ('claymore', F + 'fantasy-weapons/models/r1-the-highland-claymore.glb', 2100, 0, -.085, 1.40, 1.75, 2.6, 1.1),
]


def trim(P, U, im):
    """some of these were cut out with a see-through edge: pull that edge in to where the paint ends, for a clean outline"""
    a = np.asarray(im.convert('RGBA')); clear = a[:, :, 3] < 140
    if not clear.any(): return P, im.convert('RGB')
    from scipy.ndimage import binary_dilation, distance_transform_edt
    h, w = clear.shape; far, (iy, ix) = distance_transform_edt(binary_dilation(clear, iterations=2), return_indices=True); rgb = a[iy, ix, :3]
    X = np.c_[U, np.ones(len(U))]; M, *_ = np.linalg.lstsq(X, P[:, :2], rcond=None)                       # picture to model, front on
    px = np.clip((U * [w, h]).astype(int), 0, [w - 1, h - 1]); out = far[px[:, 1], px[:, 0]] > 0; to = np.c_[(ix[px[:, 1], px[:, 0]] + .5) / w, (iy[px[:, 1], px[:, 0]] + .5) / h, np.ones(len(U))] @ M
    P = P.copy(); P[out, :2] = to[out]; print('   trimmed %d of %d edge points' % (out.sum(), len(P))); return P, Image.fromarray(rgb)


VV, TT, GG, CL, info, o = [], [], [], [[], [], []], [], 0
for name, path, want, turn, grip, tall, fx, fz, gain in LIST:
    g = Glb(path); im = g.image(); Ps, Ts, Us, k = [], [], [], 0
    for m, W, A, T in g.prims(): p = A['POSITION'].astype('f8'); Ps.append(np.c_[p, np.ones(len(p))] @ W.T[:, :3]); Ts.append(T + k); Us.append(A['TEXCOORD_0']); k += len(p)
    P, T, U = np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Us); P, im = trim(P, U, im); a = np.radians(turn); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); P = P @ R.T
    if grip is None: grip = P[:, 1].min() + .25 * np.ptp(P[:, 1]) ; print(name, 'spans', P.min(0).round(3), P.max(0).round(3))
    near = abs(P[:, 1] - grip) < .03 * np.ptp(P[:, 1]); ax = (P[near].min(0) + P[near].max(0)) / 2; P = P - [ax[0], grip, ax[2]]
    s = tall / np.ptp(P[:, 1]); P = P * [s * fx, s, s * fz]
    pa = np.asarray(im); p, n, c = paint_from(P, T, U, im, 500000)
    first, t = weld(P, T); q = P[first]; t = simplify(q, t, want / len(t)); t = t[normals(q, t)[1] > 1e-10]
    # each blade is set apart so its paint can't be taken from its neighbour
    far = np.array([len(info) * 10., 0, 0]); VV.append(q + far); TT.append(t + o); GG.append(np.full(len(t), gain)); o += len(q)
    for x, y in zip(CL, (p + far, n, c)): x.append(y)
    info.append((name, len(t), q)); print('%-10s %5d triangles, y %.2f to %.2f, x %.2f to %.2f' % (name, len(t), P[:, 1].min(), P[:, 1].max(), P[:, 0].min(), P[:, 0].max()))
P, T, gain = np.concatenate(VV), np.concatenate(TT), np.concatenate(GG)
close = P - np.round(P[:, :1] / 10) * [10, 0, 0] + np.round(P[:, :1] / 10) * [1.2, 0, 0]          # (nearer together, for the packing)
size = 1024; V, F2, U = unwrap(close, T, size, gain); pic = bake(P[V], F2, U, size, [np.concatenate(x) for x in CL], over=2)
if '--proof' in sys.argv: pic.save('/tmp/cast-blades.png')
out, meta = {}, {}
who = np.round(P[V][F2[:, 0], 0] / 10).astype(int)
for i, (name, _, _) in enumerate(info):
    f = F2[who == i]; f, keep = order(f, len(V)); p = P[V][keep] - [i * 10, 0, 0]; lo = p.min(0); k = 65535 / np.ptp(p, axis=0).max()
    out['blades_' + name] = squeeze([f, np.round((p - lo) * k), np.round(U[keep] * 65535)]); meta[name] = dict(tris=len(f), verts=len(p), lo=lo.round(5).tolist(), k=1 / k)
write('blades', {'blades_meta': json.dumps(meta, separators=(',', ':')), **out, 'blades_atlas': webp(pic, 88)})
