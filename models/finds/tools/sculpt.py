# Finds sculpt: the faceted game shapes (fitted in fit.py) assembled in game units, then densely subdivided (flat facets kept) so the
# art can be painted onto ~1.1 million triangles and baked back onto the game shapes.
#  chest: body (outer walls, rim, inside walls and floor), 8 body corner caps (pyramid-faced), lock plate; lid (hollow shell, hinged
#         at the back-top edge) with 2 straps and 4 corner caps. Lid parts are kept in the closed pose here.
#  pedestal: five stacked chamfered blocks (plinth, step, shaft, band, slab), the glowing disc on top, raised panel frames on the
#         shaft's front and back, 5 moss drips hanging where the drawing shows them past the cap's edge. Scaled to 0.9 units tall.
#  boulder: 5 convex chunks (see boulder.py).
# Output: out/low_exact.npz, out/dense.npz, out/rig.json, out/cams_game.json (cameras for the game-unit models)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G, boulder as BO
F32 = np.float32; ME = V.ME
def pic_on_plane(cam, u, v, n, d):
    R_, U_, D_ = V.cam_vectors(cam['th'], cam['ph']); base = R_ * (u - cam['u0']) / cam['s'] + U_ * (cam['v0'] - v) / cam['s']
    n = np.asarray(n, np.float64); t = (d - n @ base) / (n @ D_); return base + D_ * t
def main():
    cams = json.load(open(ME + 'out/cams.json')); prm = json.load(open(ME + 'out/params.json')); low = {}; rig = {}
    # ---------------- chest
    P = prm['chest']; ch = S.chest_all(P, 0.0, True)
    for k, nm in (('body', 'body'), ('plate', 'plate'), ('caps', 'caps'), ('lid', 'lid'), ('straps', 'straps'), ('lidcaps', 'lidcaps')): low['c_' + nm] = ch[k]
    rig['chest'] = dict(P=P, hinge=[0, P['Hb'], -P['D'] / 2], angMid=cams['chestMid']['ang'], angOpen=cams['chestOpen']['ang'])
    # ---------------- pedestal
    Q = prm['ped']; cp = cams['ped']; pp = S.ped_parts(Q); y = 0; ys = []
    for k in range(1, 6): ys.append((y, y + Q['h%d' % k])); y += Q['h%d' % k]
    top = y; w3 = Q['w3'] / 2; (sy0, sy1) = ys[2]; sc = ((sy0 + sy1) / 2)
    fr = [S.frame_on_face((0, sc, w3), (w3, 0, 0), (0, (sy1 - sy0) / 2, 0), (0, 0, 1), .032, .028, .011),
          S.frame_on_face((0, sc, -w3), (w3, 0, 0), (0, (sy1 - sy0) / 2, 0), (0, 0, -1), .032, .028, .011)]
    # moss drips: picture (u, tip v) of each drip drawn hanging past the cap; which face it hangs from
    w5 = Q['w5'] / 2; yb = ys[3][0] + .01          # hang from just under the slab's lower band
    DR = [(125, 788, 'front', -1), (171, 776, 'front', 0), (284, 789, 'front', 0), (312, 812, 'front', 1), (380, 786, 'right', 0)]
    drips = []
    for u, vt, face, corner in DR:
        if face == 'front':
            n = (0, 0, 1); d = w5 * .985; p = pic_on_plane(cp, u, 0, n, d)
            tip = pic_on_plane(cp, u, vt, n, d); x = np.clip(p[0] if corner == 0 else corner * (w5 - .03), -w5 + .03, w5 - .03)
            p = np.array([x, ys[4][0] + .005, d]); L = max(.05, p[1] - tip[1]); drips.append(S.drip(p, (0, 0, 1), (1, 0, 0), .022, L, .022))
        else:
            n = (1, 0, 0); d = w5 * .985; tip = pic_on_plane(cp, u, vt, n, d); z = np.clip(tip[2], -w5 + .03, w5 - .03)
            p = np.array([d, ys[4][0] + .005, z]); L = max(.05, p[1] - tip[1]); drips.append(S.drip(p, (1, 0, 0), (0, 0, 1), .022, L, .022))
    # thick moss pads on the slab's top corners (the drawing shows them raised past the top's outline at the front-left and right)
    pads = []
    for cx_, cz_, rx_, rz_, rot in ((-w5 + .1, w5 - .1, .13, .12, .3), (w5 - .1, w5 - .14, .11, .15, -.2), (w5 - .12, -w5 + .15, .1, .14, .5)):
        a = rot + np.arange(6) * np.pi / 3; rr = 1 + .12 * np.cos(a * 3 + 1)
        ring = np.stack([cx_ + rx_ * rr * np.cos(a), np.full(6, top + .022), cz_ + rz_ * rr * np.sin(a)], 1)
        ring[:, 0] = np.clip(ring[:, 0], -w5 - .012, w5 + .012); ring[:, 2] = np.clip(ring[:, 2], -w5 - .012, w5 + .012)
        base = ring.copy(); base[:, 1] = top - .03
        Vp = np.vstack([ring, base]); Fp = [(0, k, k + 1) for k in range(1, 5)] + G.band(0, 6, 6)
        pads.append(G.orient_out(Vp, Fp, (cx_, top - .02, cz_)))
    kp = .9 / top                                   # 0.9 units tall
    for k, vf in (('stone', pp['stone']), ('cap', pp['cap']), ('disc', pp['disc']), ('frames', G.merge(fr)), ('drips', G.merge(drips)), ('moss', G.merge(pads))):
        v, f = vf; low['p_' + k] = (np.asarray(v, F32) * kp, f)
    # the item floats where the drawing's acorn is: its middle at picture (257, 622), above the disc (x = z = 0)
    R_, U_, D_ = V.cam_vectors(cp['th'], cp['ph']); base = R_ * (257 - cp['u0']) / cp['s'] + U_ * (cp['v0'] - 622) / cp['s']
    # the point on the vertical line x = z = 0 nearest that picture ray
    t_ = -(base[0] * D_[0] + base[2] * D_[2]) / (D_[0] ** 2 + D_[2] ** 2); a = base + D_ * t_
    rig['ped'] = dict(scale=kp, top=top * kp, anchorY=float(a[1] * kp), disc=Q['dr'] * kp)
    # ---------------- boulder
    W = np.load(ME + 'out/boulder_pts.npy'); cb = cams['boulder']; parts, hull, meta = BO.chunks(W, cb)
    for k, vf in parts.items(): low['b_' + k] = vf
    rig['boulder'] = meta
    # cameras for the game-unit models (the pedestal was scaled)
    cg = {k: dict(v) for k, v in cams.items()}; cg['ped']['s'] = cp['s'] / kp
    json.dump(cg, open(ME + 'out/cams_game.json', 'w'), indent=1)
    # ---------------- dense
    # every game triangle is cut into n x n flat pieces with n set by its size, so the dense surface is evenly fine everywhere
    # (n from the triangle's area, so slivers are not over-cut: about 1.3-1.7 picture pixels between dense vertices)
    HSTEP = {'c': .005, 'p': .005, 'b': .005}; out = {}; lo = {}; tot = 0; per = {}
    for n, (v, f) in low.items():
        v = np.asarray(v, F32); f = np.asarray(f, np.int64)
        e = np.max([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
        A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
        nn = np.clip(np.ceil(np.maximum(np.sqrt(2 * A) / HSTEP[n[0]], e / (5 * HSTEP[n[0]]))).astype(int), 2, 240); Ps, Fs, Ns, Pa = [], [], [], []; off = 0
        for k in np.unique(nn):
            sel = np.nonzero(nn == k)[0]; P_, F_, N_, par = G.subdivide(v, f[sel], int(k))
            Ps.append(P_); Fs.append(F_ + off); Ns.append(N_); Pa.append(sel[par]); off += len(P_)
        P_, F_, N_, par = np.concatenate(Ps), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Pa)
        out[n + '_v'] = P_; out[n + '_f'] = F_; out[n + '_n'] = N_; out[n + '_p'] = par
        lo[n + '_v'] = v; lo[n + '_f'] = f.astype(np.int32); tot += len(F_); per[n] = len(f)
    np.savez(ME + 'out/dense.npz', **out); np.savez(ME + 'out/low_exact.npz', **lo)
    rig['per'] = per; rig['dense'] = tot
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1, default=float)
    obj = lambda p: sum(v for k, v in per.items() if k[0] == p)
    print('game triangles per part', per); print('chest', obj('c'), 'pedestal', obj('p'), 'boulder', obj('b'), '| dense total', tot)
if __name__ == '__main__': main()
