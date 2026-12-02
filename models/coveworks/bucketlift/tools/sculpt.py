# Bucket lift sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - under a drawing
# pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Scale: the whole is scaled so the cage is 2.0 m wide, and centred on its footprint (x, z). The drawing shows the cage hanging about
# 0.4 m up; the game model stores it resting on the ground (setLift(0)), and the proof picture raises it by rig.drawnLift.
# Faces nobody can see are dropped: for the frame (footing, post, head), faces buried against a neighbour or the ground; for the
# pulley, the rope and the cage (they move), only faces buried inside their own piece (the ground is not counted: the cage is lifted).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (pivots, lengths, floor, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('BL_EDGE', .021))
CAGE_W = 2.0
VIEW = .5
def rest_params(P):
    q = dict(P); q['ry'] = P['ry'] - P['cy0']; q['cy0'] = 0.0; return q
def scaled(fit):
    P = rest_params(fit['P']); p = S.parts(P)
    k = CAGE_W / (2 * P['ca'])
    allv = np.concatenate([v for v, f in p.values()])
    c0 = np.array([(allv[:, 0].min() + allv[:, 0].max()) / 2, 0, (allv[:, 2].min() + allv[:, 2].max()) / 2])
    out = {n: (((np.asarray(v, np.float64) - c0) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, P, c0, k
def hidden_faces(parts, names, ndir=320, seed=0, ground=True):
    """faces of the parts that no view can see when only these parts are there (buried against a neighbour, or the ground when
    ground is set): several points on each face, rays to ndir directions, occluded by every face of names"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
    vis = np.zeros(len(F_), bool)
    for i in range(len(F_)):
        for b in bary:
            o = b @ A[i] + nrm[i] * 1e-4
            dd = d[d @ nrm[i] > .05]
            if not len(dd): continue
            P = np.cross(dd[:, None, :], E2[None]); det = (E1[None] * P).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            T = o - A[:, 0]; u = (T[None] * P).sum(-1) * inv; Q = np.cross(T, E1); v = (dd @ Q.T) * inv; t = (Q * E2).sum(-1)[None] * inv
            if ground: Lr = np.where(dd[:, 1] < -1e-6, np.minimum(3., o[1] / np.maximum(-dd[:, 1], 1e-6)), 3.)
            else: Lr = np.full(len(dd), 3.)
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5) & (t < Lr[:, None]); hit[:, i] = False
            if (~hit.any(1) & (Lr > VIEW)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for n in names:
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    fit = json.load(open(ME + 'out/fit.json')); low, P, c0, k = scaled(fit)
    hid = hidden_faces(low, S.BASE + S.POST + S.HEAD)
    hid.update(hidden_faces(low, S.PULLEY, ground=False)); hid.update(hidden_faces(low, S.ROPE, ground=False)); hid.update(hidden_faces(low, S.CAGE, ground=False))
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 600).astype(int)
        for m in np.unique(m_):
            P_, F_, N_, _ = G.subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-9s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); cam['u0'] = cam['u0'] + fit['cam']['s'] * float(c0 @ R); cam['v0'] = cam['v0'] - fit['cam']['s'] * float(c0 @ U)
    # the drawing's camera sees the cage cy0 up: shift v0 so the proof picture (cage raised drawnLift) lines up -- nothing to do, the
    # camera is the frame's; the proof raises the cage piece instead
    X = lambda p: [round(float(a), 4) for a in ((np.asarray(p, np.float64) - c0) * k)]
    ft = P['lbh'] + P['ubh']; ycut = P['bry'] - .35; rg = P['pr'] * P['prg']
    axle = [P['pcx'], P['pcy'], 0.0]
    cc = S.cage_centre(P); ring_top = P['ry'] + P['rR'] + P['rt']
    max_lift = (P['pcy'] - rg - .06) - ring_top            # the ring's top stops 6 cm under the groove
    rig = {'scale': k, 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'axle': X(axle), 'groove': round(float((rg + P['rr'] * .6) * k), 4),
           'postFoot': round(ft * k, 4), 'postCut': round(ycut * k, 4), 'postTop': round(P['ptop'] * k, 4),
           'ropeBot': round(float((P['ry'] + P['rR'] * .55) * k), 4), 'ropeTop': round(float(P['pcy'] * k), 4),
           'maxLift': round(float(max_lift * k), 4), 'minTop': round(float(max(P['pcy'] - max_lift, P['pcy'] - (ycut - ft - .4)) * k), 4),
           'drawnLift': round(float(fit['P']['cy0'] * k), 4),
           'floor': {'y': round(P['crh'] * k, 4), 'w': round(2 * P['ca'] * k, 4), 'd': round(2 * P['ca'] * k, 4), 'x': X(cc)[0], 'z': X(cc)[2]},
           'cageTop': round(P['cH'] * k, 4), 'beamTip': X([P['bx1'], 0, 0])[0], 'pulleyMidZ': X([0, 0, S.rope_z(P)])[2], 'ringC': X([S.rope_x(P), P['ry'], S.rope_z(P)]),
           'ringN': [float(np.sin(P['rturn'])), 0.0, float(np.cos(P['rturn']))], 'footTurn': float(P['bt']), 'postC': X([0, 0, 0]), 'height': round(float(max(P['ptop'], P['bt1'] + .04) * k), 4)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f; game triangles %d, dense %d; ' % (k, rig['low_tris'], tot), {kk: rig[kk] for kk in ('axle', 'maxLift', 'minTop', 'drawnLift', 'floor', 'height')})
if __name__ == '__main__': main()
