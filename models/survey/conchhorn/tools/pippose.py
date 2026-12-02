# Pose for the "Pip blowing the conch" proof, using the game's Pip rig (pivots from src/tex.json 'piprig', joints as in makePip:
# arm -> elbow -> hand, three.js Euler XYZ). The I1 lower-right picture: the mouthpiece at Pip's mouth, the horn along his gaze and
# tipped up a little, both paws on it (one round the mouthpiece's collar, one under the shell's neck).
#   horn: on the head joint, origin (lip end of the mouthpiece) at the front of the mouth just under the snout, tipped up TILT.
#   arms: each arm posed to bring its paw as close as it can to its spot on the horn; the gaps are printed (the game Pip's arms are
#   short - 0.47 m shoulder to paw - like the spyglass found).
import numpy as np, json, sys, os
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__)); import views as V
T = json.load(open('/home/claude/work/src/tex.json')); PV = {k: np.array(v) for k, v in json.loads(T['piprig'])['pivots'].items()}
MOUTH = np.array([-0.06, 1.60, 0.49])          # front of the mouth under the snout (snout tip y 1.75, z 0.59 on the game Pip's head mesh)
TILT = 0.30                                  # horn tipped up (radians), as drawn
TURN = -0.2                                  # and turned toward his right paw's side (the art points it more sideways than his gaze)
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def eul(e): return rx(e[0]) @ ry(e[1]) @ rz(e[2])
def chain(S, x):
    Ra = eul(x[0:3]); Re = eul([x[3], 0, x[4]]); e = PV['elbow' + S] - PV['arm' + S]; h = PV['hand' + S] - PV['elbow' + S]
    return PV['arm' + S] + Ra @ e + Ra @ Re @ h
def main():
    Rh = rx(-TILT) @ ry(TURN); ax = Rh @ np.array([0, 0, 1.]); dn = Rh @ np.array([0, -1., 0])
    targ = {'L': MOUTH + ax * .25 + dn * .12 + np.array([-.07, 0, 0]), 'R': MOUTH + ax * .38 + dn * .15 + np.array([.07, 0, 0])}
    joints = {}; gaps = {}
    for S in 'LR':
        L = lambda x: np.linalg.norm(chain(S, x) - targ[S]) + .01 * abs(x[1])
        best = None
        for x0 in ([-1.6, 0, 0, -.6, 0], [-2.2, 0, .3 * (1 if S == 'L' else -1), -.3, 0], [-1.2, .3, 0, -1.0, 0]):
            r = minimize(L, x0, method='Nelder-Mead', options=dict(maxfev=4000, xatol=1e-5, fatol=1e-7))
            if best is None or r.fun < best.fun: best = r
        x = best.x; joints['arm' + S] = x[0:3].tolist(); joints['elbow' + S] = [float(x[3]), 0, float(x[4])]; joints['hand' + S] = [0, 0, 0]
        gaps[S] = float(np.linalg.norm(chain(S, x) - targ[S]))
    out = dict(joints=joints, rot=[-TILT, TURN, 0], pos=(MOUTH - PV['head']).tolist(), gaps=gaps, targets={k: v.tolist() for k, v in targ.items()})
    json.dump(out, open(V.ME + 'out/pippose.json', 'w'), indent=1); print('paw gaps (m)', {k: round(v, 2) for k, v in gaps.items()})
if __name__ == '__main__': main()
