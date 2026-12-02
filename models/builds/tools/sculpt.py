# Builds sculpt: the faceted game shapes (fitted in fit.py) with every small part placed once in 3D from where the drawing shows it
# (rivets, mushroom spots, windmill door, windows, beam ends, rocks, ivy leaves), then densely subdivided (flat facets kept) so the
# art can be painted onto ~1.2 million triangles and baked back onto the game shapes.
#  fence: two posts (box + cap block + pyramid), two rails centred front-to-back, 4 studs on each post (2 front as drawn, 2 back mirrored)
#  sign: post with a pyramid point, arrow board (extruded, tilted as drawn) against the post's front, 4 studs front + 4 back
#  mushroom: cap and stem (rotationally symmetric, 16 / 12 sides), cream spots as raised patches on the cap: the 7 drawn ones where
#            the drawing shows them, 6 more on the hidden back (the drawn set turned 180 deg and mirrored, so the back is not bald)
#  torch: 4 corner stones, iron collar / band / top collar, square post, octagonal brazier (bowl, two rings, 8 slats), 28 rivets, the
#         glowing fire bed inside (the flames are their own additive light, built in lowbake.py)
#  windmill: 16-sided tapered tower, timber band with 12 beam ends, 4-tier roof cone, gold finial, arched door in a stone arch with a
#            ring knocker, 3 arched windows (surround, glass, cross bars, sill), 4 base rocks, ivy leaves where the drawing has ivy,
#            hub and 4 sails (each its own part here so it can be painted from its own drawn arm)
# Output: out/low_exact.npz, out/dense.npz, out/rig.json
import numpy as np, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
def raycast(v, f, O, Dd):
    """first hit of rays O + t Dd (t > 0) on triangles (v, f) -> t (inf = miss), face index"""
    v = np.asarray(v, np.float64); A = v[f[:, 0]]; E1 = v[f[:, 1]] - A; E2 = v[f[:, 2]] - A
    O = np.atleast_2d(O).astype(np.float64); Dd = np.atleast_2d(Dd).astype(np.float64); T = np.full(len(O), np.inf); I = np.full(len(O), -1)
    for i in range(len(O)):
        P = np.cross(Dd[i], E2); det = (E1 * P).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        Tv = O[i] - A; uu = (Tv * P).sum(1) * inv; Q = np.cross(Tv, E1); vv = (Q @ Dd[i]) * inv; t = (Q * E2).sum(1) * inv
        hit = ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-6)
        if hit.any(): j = np.argmin(np.where(hit, t, np.inf)); T[i] = t[j]; I[i] = j
    return T, I
def fnorm(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def pic_hit(vf, cam, u, vv):
    """the surface point of mesh vf seen at picture (u, v), and its face normal"""
    v, f = vf; b, D = V.pic_ray(cam, u, vv); t, i = raycast(v, f, b + D * 20, -D)
    if not np.isfinite(t[0]): return None, None
    return b + D * 20 - D * t[0], fnorm(np.asarray(v, np.float64), f)[i[0]]
def rock(c, r, seed, flat=.7):
    rng = np.random.default_rng(seed); P = []
    for k in range(14):
        a = rng.uniform(0, 2 * np.pi); e = rng.uniform(-.2, 1); P.append([np.cos(a) * np.cos(e * 1.2) * r[0], max(0, np.sin(e * 1.2)) * r[1] * 1.6 * flat, np.sin(a) * np.cos(e * 1.2) * r[2]])
    P += [[r[0] * np.cos(a), 0, r[2] * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 6, endpoint=False) + seed]
    P = np.array(P) * (1 + rng.uniform(-.08, .08, (len(P), 1))); P[:, 1] = np.maximum(P[:, 1], 0)
    v, f = S.hull_tris(P) if hasattr(S, 'hull_tris') else hull(P)
    keep = ~(np.abs(fnorm(v, f)[:, 1] + 1) < 1e-3); f = f[keep]          # no bottom face
    return v + np.asarray(c, F32), f
def hull(P):
    from scipy.spatial import ConvexHull
    h = ConvexHull(P); v = np.asarray(P, F32)[h.vertices]; rm = -np.ones(len(P), int); rm[h.vertices] = np.arange(len(h.vertices)); f = rm[h.simplices]
    return G.orient_out(v, f, v.mean(0))
# ---------------------------------------------------------------- arched features on the windmill wall
def wall_frame(P, a, y):
    """point on the round wall (radius from the fitted profile) at azimuth a (rad, 0 = front) and height y; side, up, out vectors"""
    r = S.mill_r_at(P, y); dr = (S.mill_r_at(P, y + .05) - S.mill_r_at(P, y - .05)) / .1
    out = np.array([np.sin(a), -dr, np.cos(a)]); out /= np.linalg.norm(out); side = np.array([np.cos(a), 0, -np.sin(a)])
    up = np.cross(out, side); up /= np.linalg.norm(up); c = np.array([r * np.sin(a), y, r * np.cos(a)]) * np.cos(np.pi / S.MILL_N)
    return c, side, up, out
def arch_contour(hw, top, K=7, y0=0.0):
    """inverted-U contour, bottom-left -> up -> round arch -> bottom-right; spring line at top - hw"""
    sp = top - hw; pts = [(-hw, y0)]
    for k in range(K + 1): t = np.pi * (1 - k / K); pts.append((hw * np.cos(t), sp + hw * np.sin(t)))
    pts.append((hw, y0)); return np.array(pts)
def place2d(pts2, c, side, up, out, off):
    return np.array([c + side * x + up * y + out * off for x, y in pts2], F32)
def u_band(P2o, P2i, fr, h, d):
    """a raised arch surround: the band between outer and inner contours, front at +h, running back to -d (into the wall)"""
    c, side, up, out = fr; n = len(P2o); Of = place2d(P2o, c, side, up, out, h); If = place2d(P2i, c, side, up, out, h)
    Ob = place2d(P2o, c, side, up, out, -d); Ib = place2d(P2i, c, side, up, out, -d); Vv = np.vstack([Of, If, Ob, Ib]); F = []; W = []
    for i in range(n - 1):
        F += [(i, i + 1, n + i + 1), (i, n + i + 1, n + i)]; W += [out, out]                                   # front
        mo = (P2o[i] + P2o[i + 1]) / 2; e = P2o[i + 1] - P2o[i]; no = np.array([-e[1], e[0]])                 # outer wall (outward = away from the arch middle)
        if no @ mo < 0: no = -no
        F += [(i, i + 1, 2 * n + i + 1), (i, 2 * n + i + 1, 2 * n + i)]; W += [side * no[0] + up * no[1]] * 2
        mi = (P2i[i] + P2i[i + 1]) / 2; e = P2i[i + 1] - P2i[i]; ni = np.array([-e[1], e[0]])                 # inner reveal (toward the opening)
        if ni @ mi > 0: ni = -ni
        F += [(n + i, n + i + 1, 3 * n + i + 1), (n + i, 3 * n + i + 1, 3 * n + i)]; W += [side * ni[0] + up * ni[1]] * 2
    for i in (0, n - 1): F += [(i, n + i, 3 * n + i), (i, 3 * n + i, 2 * n + i)]; W += [-up, -up]               # the jambs' feet
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return Vv.astype(F32), F
def arch_panel(P2, fr, off):
    """flat arched panel (door leaf, window glass): a fan from the bottom middle"""
    c, side, up, out = fr; pts = place2d(P2, c, side, up, out, off); m = place2d([(0, P2[0][1])], c, side, up, out, off)
    Vv = np.vstack([m, pts]); F = [(0, i + 1, i + 2) for i in range(len(pts) - 1)]
    return G.orient_dir(Vv, F, out)
def main():
    cams = json.load(open(ME + 'out/cams.json')); prm = json.load(open(ME + 'out/params.json')); low = {}; rig = {}
    rgb, M, bg = V.masks(); H, Sa, Vv_ = V.hsv(rgb)
    # ---------------- fence
    P = prm['fence']; c = cams['fence']; fp = S.fence_parts(P)
    for k in ('postL', 'postR', 'rails'): low['f_' + k] = fp[k]
    st = []
    for (u, v) in ((672, 558), (675, 629), (879, 561), (879, 633)):
        p = V.pic_on_plane(c, u, v, (0, 0, 1), P['pw'])
        for zs in (1, -1): st.append(S.stud((p[0], p[1], zs * P['pw']), (0, 0, zs), (1, 0, 0), .062, .045, K=6, rot=np.radians(30)))
    low['f_studs'] = G.merge(st)
    rig['fence'] = dict(span=P['span'], pw=P['pw'], H=P['hp'] + P['chh'] + P['pyr'])
    # ---------------- sign
    P = prm['sign']; c = cams['sign']; sp = S.sign_parts(P); low['s_post'] = sp['post']; low['s_board'] = sp['board']
    st = []; zf = P['pw'] + P['bt']
    for (u, v) in ((1030, 509), (1035, 546), (1150, 493), (1152, 530)):
        p = V.pic_on_plane(c, u, v, (0, 0, 1), zf); t = S.rot_z(P['tilt']) @ np.array([1., 0, 0])
        st.append(S.stud((p[0], p[1], zf), (0, 0, 1), t, .05, .036, K=6, rot=np.radians(30)))
        st.append(S.stud((p[0], p[1], P['pw']), (0, 0, -1), t, .05, .036, K=6, rot=np.radians(30)))
    low['s_studs'] = G.merge(st)
    rig['sign'] = dict(zmid=P['pw'] + P['bt'] / 2)
    # ---------------- mushroom: spots found on the drawing (cream patches on the cap), placed on the cap where the drawing shows them
    P = prm['mush']; c = cams['mush']; ph_c = 0.0; mp = S.mush_parts(P, ph_c, 0.0); low['m_cap'] = mp['cap']; low['m_stem'] = mp['stem']
    m = M['mush']; capm = m.copy(); yy = np.arange(m.shape[0])[:, None]
    cream = m & (Sa < .42) & (Vv_ > .72) & (H > 15) & (H < 50) & (yy < 1062)
    cream = ndi.binary_opening(cream, iterations=2); lab, n = ndi.label(cream); spots = []
    capvf = mp['cap']
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 60: continue
        cu, cv = xs.mean(), ys.mean(); p0, n0 = pic_hit(capvf, c, cu, cv)
        if p0 is None: continue
        # radius on the cap: back-project the patch's edge pixels onto the cap and average their distance from the centre
        e = (lab == i) & ~ndi.binary_erosion(lab == i); ey, ex = np.nonzero(e); d = []
        for j in np.linspace(0, len(ex) - 1, min(24, len(ex))).astype(int):
            q, _ = pic_hit(capvf, c, ex[j], ey[j])
            if q is not None: d.append(np.linalg.norm(q - p0))
        spots.append((p0, float(np.median(d)) if d else .08, len(xs)))
    print('mushroom spots on the drawing:', len(spots), [(np.round(p, 2).tolist(), round(r, 3)) for p, r, a in spots])
    def spot_patch(p0, r, rot):
        # hexagon patch with a mid ring, every vertex put back on the cap surface (radially), raised a little
        a0 = np.arctan2(p0[0], p0[2]); cv_ = S.mush_cap_prof(P)
        nrm = p0 / max(np.linalg.norm(p0 - [0, .35, 0]), 1e-6); n_ = p0 - np.array([0, .35, 0]); n_ /= np.linalg.norm(n_)
        t1 = np.cross([0, 1, 0], n_); t1 /= np.linalg.norm(t1); t2 = np.cross(n_, t1); pts = [p0]
        for rr in (r * .55, r):
            for k in range(6):
                a = rot + k * np.pi / 3 + (np.pi / 6 if rr < r else 0); pts.append(p0 + rr * (np.cos(a) * t1 + np.sin(a) * t2))
        out = []
        for q in pts:   # back onto the faceted cap: cast from outside toward the cap centre line
            o = np.array([0, q[1], 0]) + (q - [0, q[1], 0]) * 3; d_ = np.array([0, q[1], 0]) - o
            o2 = np.array([0, .35, 0]) + (q - [0, .35, 0]) * 3; d2 = np.array([0, .35, 0]) - o2
            t, _ = raycast(capvf[0], capvf[1], o2, d2 / np.linalg.norm(d2))
            hp = o2 + d2 / np.linalg.norm(d2) * t[0] if np.isfinite(t[0]) else q
            out.append(hp + (hp - [0, .35, 0]) / np.linalg.norm(hp - [0, .35, 0]) * .016)
        Vv = np.array(out, F32); F = [(0, 1 + k, 1 + (k + 1) % 6) for k in range(6)]
        for k in range(6): F += [(1 + k, 7 + k, 7 + (k + 1) % 6), (1 + k, 7 + (k + 1) % 6, 1 + (k + 1) % 6)]
        return G.orient_out(Vv, F, (0, .35, 0))
    sps = [spot_patch(p, r, 0.3 * i) for i, (p, r, a) in enumerate(spots)]
    back = []
    for i, (p, r, a) in enumerate(spots[:6]):        # the hidden back: the drawn set turned 180 deg and mirrored left-right
        q = np.array([p[0], p[1], -p[2]]); q = S.rot_y(np.radians(17)) @ q; back.append(spot_patch(q, r * .95, 1.1 * i))
    low['m_spots'] = G.merge(sps); low['m_spotsb'] = G.merge(back)
    rig['mush'] = dict(capY=float(P['yu']), nspots=len(sps) + len(back))
    # ---------------- torch
    P = prm['torch']; tp = S.torch_parts(P)
    for k in ('stones', 'iron', 'post', 'brazier', 'slats', 'embers'): low['t_' + k] = tp[k]
    rv = []
    for y, hw, cnt in (((P['cb0'] + P['cb1']) / 2, P['cb'], 1), ((P['mb0'] + P['mb1']) / 2, P['mb'], 1), ((P['uc0'] + P['uc1']) / 2, P['uc'], 1)):
        for nrm in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
            n_ = np.array(nrm, np.float64); rv.append(S.pyramid(n_ * hw, n_, (0, 1, 0), .032, .03, K=5, rot=np.pi / 2))
    a8 = np.radians(22.5) + 2 * np.pi * np.arange(8) / 8
    for r, y in ((P['br'], (P['b0'] + P['b1']) / 2), (P['tr'], (P['t0'] + P['t1']) / 2)):
        for a in a8:
            n_ = np.array([np.sin(a), 0, np.cos(a)]); rv.append(S.pyramid(n_ * r + [0, y, 0], n_, (0, 1, 0), .028, .026, K=5, rot=np.pi / 2))
    low['t_rivets'] = G.merge(rv)
    rig['torch'] = dict(fireY=P['b1'], top=P['t1'], tr=P['tr'], br=P['br'])
    # ---------------- windmill
    P = prm['mill']; c = cams['mill']; P['hubZ'] = S.MILL_HUBZ; mp = S.mill_parts(P)   # hub moved forward: the sails sweep clear of the balcony
    for k in ('tower', 'band', 'roof', 'finial', 'hub'): low['w_' + k] = mp[k]
    sail = S.mill_sail(P); GAME_ANG = [np.radians(-45), np.radians(45), np.radians(135), np.radians(-135)]
    for k, a in enumerate(GAME_ANG): low['w_sail%d' % k] = S.xform(S.xform(sail, S.rot_z(-a)), None, (0, P['hubY'], P['hubZ']))
    ends = []; y0 = P['bandY'] - P['bandH'] / 2
    for k in range(12):
        a = np.radians(15 + 30 * k); fr = wall_frame(P, a, y0 - .06); cc, side, up, out = fr; R = P['bandR']
        cc = np.array([np.sin(a) * (R - .04), y0 - .09, np.cos(a) * (R - .04)])
        ends.append(S.frame_box(cc - out * .12, side * .085, up * .085, out * .2))
    low['w_ends'] = G.merge(ends)
    s_ = c['s']; cph = np.cos(c['ph'])
    def feat(u_c, v_b):
        """wall frame at the picture point (u_c, v_b) on the tower"""
        p, n = pic_hit(low['w_tower'], c, u_c, v_b); a = np.arctan2(p[0], p[2]); return wall_frame(P, a, p[1]), a
    px = lambda d: d / s_; pv = lambda d: d / (s_ * cph)
    # door (inner opening 920-1005 px, top 1107; stone arch outer 892-1032, top 1082; bottom 1236)
    fr, a = feat(962, 1236); fr = wall_frame(P, a, 0.0); hw_i, hw_o = px(42.5), px(70)     # the door stands on the ground
    door_i = arch_contour(hw_i, pv(1236 - 1107)); door_o = arch_contour(hw_o, pv(1236 - 1082))
    low['w_doorframe'] = u_band(door_o, door_i, fr, .09, .35)
    low['w_door'] = arch_panel(door_i, fr, .025)
    cc, side, up, out = fr; kc = cc + up * pv(1236 - 1180) + out * .02          # ring knocker: a small 6-sided ring standing off the door
    rv_, rf_ = S.revolve([(.06, -.012), (.085, -.012), (.085, .012), (.06, .012), (.06, -.012)], 6, 0.0); rv_ = np.asarray(rv_, np.float64)
    Mx = np.stack([side, out, np.cross(side, out)], 1); rv_ = rv_ @ Mx.T + kc + out * .025; low['w_knock'] = (rv_.astype(F32), rf_)
    # windows: (centre u, bottom v of the glass, glass half-width, glass top, surround half-width, surround top, sill half-width, sill bottom v)
    WIN = [(958, 1015, 23.5, 965, 38.5, 947, 40, 1027), (845, 1147, 15, 1102, 30, 1085, 34, 1162), (1075, 1147, 15, 1100, 31.5, 1085, 29, 1162)]
    glass, frames, info = [], [], []
    for u_c, v_b, gh, gt, oh, ot, sh, sb in WIN:
        fr, a = feat(u_c, v_b); k = 1 / max(np.cos(a - c['th']), .5)          # undo the drawing's foreshortening of side windows
        gi = arch_contour(px(gh) * k, pv(v_b - gt), K=6); go = arch_contour(px(oh) * k, pv(v_b - ot), K=6)
        frames.append(u_band(go, gi, fr, .07, .3)); glass.append(arch_panel(gi, fr, .012))
        cc, side, up, out = fr; mid = cc + up * pv(v_b - gt) * .5 + out * .03
        frames.append(S.frame_box(mid, side * .022, up * pv(v_b - gt) * .5, out * .02))                               # cross bars
        frames.append(S.frame_box(cc + up * pv(v_b - gt) * .55 + out * .03, side * px(gh) * k, up * .022, out * .02))
        frames.append(S.frame_box(cc - up * pv(sb - v_b) * .5 + out * .05, side * px(sh) * k * 1.05, up * pv(sb - v_b) * .5, out * .1))   # sill
        info.append(dict(c=cc.tolist(), a=float(a)))
    low['w_glass'] = G.merge(glass); low['w_frames'] = G.merge(frames)
    # base rocks (centre u, bottom v, half-size px)
    rocks = []
    for i, (u_c, v_b, hw, hh) in enumerate(((805, 1232, 31, 26), (826, 1232, 16, 11), (1105, 1232, 31, 25), (1142, 1232, 11, 18))):
        rr0 = S.mill_r_at(P, 0) + px(hw) * .45; a = np.arcsin(np.clip((u_c - c['u0']) / s_ / rr0, -1, 1)) + c['th']   # on the ring round the tower's foot, under its drawn place
        q = np.array([np.sin(a) * rr0, 0, np.cos(a) * rr0]); rocks.append(rock(q, (px(hw), pv(2 * hh) / 1.12, px(hw) * .9), 7 + i))
    low['w_rocks'] = G.merge(rocks)
    # ivy: leaves where the drawing shows ivy (green), spread evenly over the green (farthest-point picks), on the wall / rocks
    m = M['mill']; green = m & (H > 62) & (H < 150) & (Sa > .38) & (Vv_ > .25)
    green = ndi.binary_opening(green, iterations=1); ys, xs = np.nonzero(green); pts = np.stack([xs, ys], 1).astype(np.float64)
    rng = np.random.default_rng(5); sel = [int(rng.integers(len(pts)))]; d = np.linalg.norm(pts - pts[sel[0]], axis=1)
    for _ in range(54): i = int(np.argmax(d)); sel.append(i); d = np.minimum(d, np.linalg.norm(pts - pts[i], axis=1))
    leaves = []; obst = G.merge([low['w_tower'], low['w_rocks'], low['w_doorframe'], low['w_frames'], low['w_band']])
    for j, i in enumerate(sel):
        u_, v_ = pts[i]; p, n = pic_hit(obst, c, u_, v_)
        if p is None: continue
        dr = np.array([np.cos(j * 2.4), -1.2 + .5 * np.sin(j * 1.7), 0]); dr = dr[0] * np.array([np.cos(np.arctan2(p[0], p[2])), 0, -np.sin(np.arctan2(p[0], p[2]))]) + dr[1] * np.array([0, 1., 0])
        L = .2 + .05 * np.sin(j * 3.1); leaves.append(S.leaf(p + n * .03, n + np.array([0, .25, 0]) + .2 * np.array([np.sin(j), 0, np.cos(j)]), dr, L, L * .8))
    low['w_ivy'] = G.merge(leaves); print('ivy leaves', len(leaves))
    # Windmill Rise upgrade (not in the drawing): a board on each sail (moves with that sail), the cap balcony on the timber band, the windshaft
    board = S.mill_board(P); pins = []
    for k, a in enumerate(GAME_ANG): pin = S.mill_board_pin(P, a); pins.append(pin.tolist()); low['w_board%d' % k] = S.xform(board, None, pin)   # level, on its pin
    bal = S.mill_balcony(P); low['w_deck'] = bal['deck']; low['w_rail'] = bal['rail']; low['w_joists'] = bal['joists']; low['w_axle'] = S.mill_axle(P)
    rig['mill'] = dict(hub=[0, P['hubY'], P['hubZ']], gameAng=[float(a) for a in GAME_ANG], drawnAng=[P['a0'], P['a1'], P['a2'], P['a3']], windows=info,
                       top=P['fin'], sailR=P['sailR'], sailIn=P['sailIn'], sailW=P['sailW'], bandR=P['bandR'], bandY=P['bandY'], bandH=P['bandH'],
                       board=dict(S.MILL_BOARD, y=S.MILL_BOARD['t'] / 2, z=S.MILL_BOARD['z0'] + S.MILL_BOARD['d'] / 2), pins=pins, balcony=S.mill_balcony_dims(P),
                       balc=dict(S.MILL_BALC), joistAng=[15 + 30 * k for k in range(12)], ph=S.MILL_PH, N=S.MILL_N)
    # ---------------- dense: every game triangle cut into n x n flat pieces, n from its size (~1.4 picture px between dense vertices)
    HSTEP = {k[0]: 1.35 / cams[{'f': 'fence', 's': 'sign', 'm': 'mush', 't': 'torch', 'w': 'mill'}[k[0]]]['s'] for k in low}
    out = {}; lo = {}; tot = 0; per = {}
    for n, (v, f) in low.items():
        v = np.asarray(v, F32); f = np.asarray(f, np.int64); hs = HSTEP[n[0]]
        e = np.max([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
        A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
        nn = np.clip(np.ceil(np.maximum(np.sqrt(2 * A) / hs, e / (5 * hs))).astype(int), 2, 260); Ps, Fs, Ns, Pa = [], [], [], []; off = 0
        for k in np.unique(nn):
            sel_ = np.nonzero(nn == k)[0]; P_, F_, N_, par = G.subdivide(v, f[sel_], int(k))
            Ps.append(P_); Fs.append(F_ + off); Ns.append(N_); Pa.append(sel_[par]); off += len(P_)
        P_, F_, N_, par = np.concatenate(Ps), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Pa)
        out[n + '_v'] = P_; out[n + '_f'] = F_; out[n + '_n'] = N_; out[n + '_p'] = par
        lo[n + '_v'] = v; lo[n + '_f'] = f.astype(np.int32); tot += len(F_); per[n] = len(f)
    np.savez(ME + 'out/dense.npz', **out); np.savez(ME + 'out/low_exact.npz', **lo)
    rig['per'] = per; rig['dense'] = tot
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1, default=float)
    obj = lambda p: sum(v for k, v in per.items() if k[0] == p)
    dobj = lambda p: sum(len(out[k]) for k in out if k[0] == p and k.endswith('_f'))
    print('game triangles per part', per)
    print('fence', obj('f'), 'sign', obj('s'), 'mushroom', obj('m'), 'torch', obj('t'), 'windmill', obj('w'), '| dense total', tot,
          {p: dobj(p) for p in 'fsmtw'})
if __name__ == '__main__': main()
