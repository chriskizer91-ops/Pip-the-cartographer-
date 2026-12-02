# Beach grass tuft game shapes (low poly, built straight from picture traces of the K1 drawing, bottom row, first).
#  Thirteen flat-faceted blades rising from a small oval footprint on the ground (no stem mass).
#  Two kinds of blade:
#    bent  (base, bend, tip traced): a strap of 5 points, base pair - bend pair - tip         3 triangles
#    folded (base, tip traced): base left - base ridge (pushed toward the camera) - base right - tip, a roof fold   2 triangles
#  8 bent x 3 + 5 folded x 2 = 34 triangles.
# Lifting picture traces into 3D: the base point lies on the ground under its pixel; every later point of the blade is the point under
# its pixel whose world z runs from the base's z to base + dz at the tip, so blades lean forward (dz > 0) or back (dz < 0) and the
# tuft fans out round in 3D while the drawn view stays exact.
import numpy as np
import views as V
F32 = np.float32
# ---- camera of the drawing (orthographic, yaw 0 = looking at the front +z): pitch 15 deg as for the palms of this sheet; u0 / v0 =
# the tuft's centre on the ground, s = px per metre (rescaled to the card's 0.7 m height by sculpt.py)
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=280.0, u0=178.0, v0=962.0)
#   sp: picture trace base .. tip; w: half widths (px) at every point but the tip; dz: tip's forward lean (m of world z, + toward the front)
BLADES0 = {
    'ba': dict(sp=[(118, 962), (86, 902), (52, 907)], w=[11, 15], dz=0.15),        # far left, low, drooping tip
    'bb': dict(tw=-1, sp=[(126, 962), (96, 858), (53, 865)], w=[11, 14], dz=-0.10),       # left, kinked out to the left
    'bc': dict(tw=-1, sp=[(150, 958), (132, 838), (92, 797)], w=[12, 15], dz=-0.20),      # long upper-left
    'bd': dict(sp=[(143, 964), (108, 832)], w=[12], dz=0.08, fold=True),          # left inner, straight
    'be': dict(sp=[(172, 956), (166, 840), (132, 774)], w=[14, 15], dz=-0.22),    # tallest, centre-left (back)
    'bf': dict(sp=[(168, 968), (198, 827)], w=[15], dz=0.18, fold=True),         # centre, rising to the right (front)
    'bg': dict(sp=[(197, 956), (217, 835), (243, 783)], w=[14, 15], dz=-0.20),    # tall right (back)
    'bh': dict(tw=-1, sp=[(220, 958), (247, 848), (282, 823)], w=[12, 14], dz=-0.14),     # right
    'bi': dict(sp=[(232, 960), (254, 874), (283, 853)], w=[12, 14], dz=0.06),     # right, lower
    'bj': dict(tw=-1, sp=[(240, 962), (271, 894), (305, 904)], w=[11, 14], dz=0.12),      # far right, low, drooping tip
    'bk': dict(sp=[(217, 966), (198, 878)], w=[14], dz=0.20, fold=True),         # front right, leaning left
    'bl': dict(sp=[(186, 970), (197, 893)], w=[14], dz=0.24, fold=True),         # front centre
    'bm': dict(sp=[(150, 968), (124, 888)], w=[12], dz=0.18, fold=True),          # front left
}
FOLD = .5                                    # roof fold: the base ridge sits this fraction of the half width nearer the camera
TWIST = .9                                   # bent blades turn this far out of the picture plane (one edge nearer, the other farther; sign 'tw')
def cam_of(c=None): return dict(CAM0) if c is None else c
def blade(cam, d):
    """one blade from its picture trace -> v, f, t = position along the blade 0 (base) .. 1 (tip)"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']
    sp = np.asarray(d['sp'], np.float64); n = len(sp)
    a0, b0 = (sp[0, 0] - cam['u0']) / s, (cam['v0'] - sp[0, 1]) / s; dep0 = -U[1] * b0 / D[1]       # base on the ground
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; fr = L / L[-1]
    z0 = U[2] * b0 + D[2] * dep0; bb = (cam['v0'] - sp[:, 1]) / s
    dep = (z0 + fr * d['dz'] - U[2] * bb) / D[2]
    P = lambda uv, dd: V.pic_point(cam, uv[0], uv[1], dd)
    T_ = np.gradient(sp, axis=0) if n > 2 else np.repeat(np.diff(sp, axis=0), 2, 0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N = np.stack([-T_[:, 1], T_[:, 0]], 1)
    if d.get('fold'):
        w = d['w'][0]; Vv = [P(sp[0] + N[0] * w, dep[0]), P(sp[0], dep[0] + FOLD * w / s), P(sp[0] - N[0] * w, dep[0]), P(sp[1], dep[1])]
        F = [(0, 1, 3), (1, 2, 3)]; t = [0, 0, 0, 1]
    else:
        Vv = []; t = []
        for i in range(n - 1):
            w = d['w'][i]; q = d.get('tw', 1) * TWIST * w / s
            Vv += [P(sp[i] + N[i] * w, dep[i] + q), P(sp[i] - N[i] * w, dep[i] - q)]; t += [fr[i]] * 2
        Vv.append(P(sp[-1], dep[-1])); t.append(1.)
        F = [(0, 1, 3), (0, 3, 2), (2, 3, 4)]
    Vv = np.array(Vv, F32); Vv[:, 1] = np.maximum(Vv[:, 1], 0); F = np.array(F, np.int64)
    nrm = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); bad = nrm @ D < 0; F[bad] = F[bad][:, ::-1]
    return Vv, F, np.array(t, F32)
def build(cam=None, blades=BLADES0):
    """all game shapes: {'ba'..'bm': (v, f, t)}"""
    cam = cam_of(cam); return {k: blade(cam, d) for k, d in blades.items()}
