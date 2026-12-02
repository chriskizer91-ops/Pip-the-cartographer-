# Pose for the "spyglass in Pip's paw at the I1 pose" proof, using the game's Pip rig (pivots from src/tex.json 'piprig', joints as in
# makePip: armL -> elbowL -> handL, three.js Euler XYZ). The I1 picture puts the eyepiece at Pip's right eye (the game's handL side,
# -x) with the glass along his gaze, pointing a little toward that side; seen from the art's angle the objective faces the viewer.
#   target: eyepiece at the eye (EYE, read off front/side renders of the game Pip), axis d.
#   The game Pip's arm (0.47 m shoulder to paw) cannot reach that grip (it would sit ~1.0 m from the shoulder), so the arm is posed
#   to get the paw as close as it can, and the glass is held in the paw with the same direction d. Both are rendered (see moves/cmp).
import numpy as np, json, sys, os
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__)); import pipmesh, views as V
T = json.load(open('/home/claude/work/src/tex.json')); PV = {k: np.array(v) for k, v in json.loads(T['piprig'])['pivots'].items()}
EYE = np.array([-0.24, 1.86, 0.42]); YAW = 0.45
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def eul(e): return rx(e[0]) @ ry(e[1]) @ rz(e[2])
def from_mat(m):
    b = np.arcsin(np.clip(m[0, 2], -1, 1))
    if abs(m[0, 2]) < .9999999: a = np.arctan2(-m[1, 2], m[2, 2]); c = np.arctan2(-m[0, 1], m[0, 0])
    else: a = np.arctan2(m[2, 1], m[1, 1]); c = 0
    return [float(a), float(b), float(c)]
def chain(x):
    Ra = eul(x[0:3]); Re = eul([x[3], 0, x[4]]); e = PV['elbowL'] - PV['armL']; h = PV['handL'] - PV['elbowL']
    return PV['armL'] + Ra @ e + Ra @ Re @ h, Ra @ Re
def glass_dir():
    cam = np.array([np.sin(YAW), 0, np.cos(YAW)]); left = -np.array([np.cos(YAW), 0, -np.sin(YAW)])
    a = np.radians(42); d = np.cos(a) * left + np.sin(a) * cam; d = d / np.linalg.norm(d)
    d = d + np.array([0, -.08, 0]); return d / np.linalg.norm(d), cam
def glass_rot(d, cam):
    y = d; z = cam - (cam @ y) * y; z /= np.linalg.norm(z); x = np.cross(y, z); return np.stack([x, y, z], 1)   # columns: glass x, y, z in world
def main():
    d, cam = glass_dir(); G = glass_rot(d, cam)
    grip_art = EYE + .391 * d                               # where the art's paw would be (eyepiece at the eye)
    L = lambda x: np.linalg.norm(chain(x)[0] - grip_art) + .02 * abs(x[1])
    best = None
    for x0 in ([-2.4, 0, .3, -.3, 0], [-2.8, .3, .5, -.6, 0], [-2.0, -.3, .2, -1.0, .3]):
        r = minimize(L, x0, method='Nelder-Mead', bounds=None, options=dict(maxfev=4000, xatol=1e-5, fatol=1e-7))
        if best is None or r.fun < best.fun: best = r
    x = best.x; hand, Rh = chain(x); gap = float(np.linalg.norm(hand - grip_art))
    rot_paw = from_mat(Rh.T @ G)                                                          # glass in the paw, aimed along d
    # the art's placement, expressed in the paw's frame too (offset = where the glass would sit relative to the paw)
    pos_art = (Rh.T @ (grip_art - hand)).tolist()
    out = dict(joints={'armL': x[0:3].tolist(), 'elbowL': [float(x[3]), 0, float(x[4])], 'handL': [0, 0, 0]}, rot=rot_paw, pos_art=pos_art,
               paw=hand.tolist(), grip_art=grip_art.tolist(), gap=gap, dir=d.tolist(), eye=EYE.tolist(), yaw=YAW,
               eyepiece_paw=(hand - .391 * d).tolist())
    json.dump(out, open(V.ME + 'out/pippose.json', 'w'), indent=1)
    print('paw', np.round(hand, 3), 'art grip', np.round(grip_art, 3), 'gap %.2f m' % gap, 'eyepiece (paw pose)', np.round(hand - .391 * d, 3))
if __name__ == '__main__': main()
def side_hold(joints, d):
    """the glass in the paw (origin at the paw) aimed along d for a fixed arm pose -> rot, paw, eyepiece"""
    x = joints['armL'] + [joints['elbowL'][0], joints['elbowL'][2]]; hand, Rh = chain(np.array(x)); d = np.asarray(d, float); d /= np.linalg.norm(d)
    G = glass_rot(d, np.array([np.sin(YAW), .6, np.cos(YAW)])); return from_mat(Rh.T @ G), hand, hand - .391 * d
