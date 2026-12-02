# Windmill Rise check: the four level boards (Ferris seats) over a full turn of the sails (720 steps) against every sail, the hub, the
# windshaft, the balcony, the roof / tower and each other. Each board is level and only its pin touches its own sail. 1x units here
# (the game model is 4x). Prints the smallest gaps.
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
L = np.load(V.ME + 'out/low_exact.npz'); R = json.load(open(V.ME + 'out/rig.json'))['mill']; hub = np.array(R['hub']); B = R['board']
part = lambda n: L[n + '_v'].astype(np.float64)
board = part('w_board0') - np.array(R['pins'][0])                        # board in its own (level) frame
plank = board[board[:, 2] > B['z0'] - 1e-6]                              # everything but the pin (only the pin meets its sail)
zf = plank[:, 2].min() + R['pins'][0][2]                                  # the plank's back edge in the model (same at every turn: it only turns about z)
turning = {n: part(n) for n in ['w_sail%d' % k for k in range(4)] + ['w_hub']}
still = {n: part(n) for n in ('w_axle', 'w_deck', 'w_rail', 'w_tower', 'w_roof', 'w_finial', 'w_band', 'w_ends', 'w_frames', 'w_doorframe', 'w_rocks', 'w_ivy', 'w_knock')}
zmax = {n: float(v[:, 2].max()) for n, v in {**turning, **still}.items()}
print('front of the plank (all boards, every turn): z >= %.3f; the furthest-forward other part: %s at z %.3f -> gap %.3f (x4 = %.2f m)'
      % (zf, max(zmax, key=zmax.get), max(zmax.values()), zf - max(zmax.values()), 4 * (zf - max(zmax.values()))))
lo, hi = plank.min(0), plank.max(0); best = 1e9; worst = None
for s in np.linspace(0, 2 * np.pi, 720, endpoint=False):
    P = [np.array([np.sin(a - s), np.cos(a - s)]) * B['rp'] + hub[:2] for a in R['gameAng']]   # sails turn anticlockwise (sail angle - s)
    for i in range(4):
        for j in range(i + 1, 4):
            d = np.abs(P[i] - P[j]); gx = d[0] - (hi[0] - lo[0]); gy = d[1] - (hi[1] - lo[1]); g = max(gx, gy)   # > 0: apart
            if g < best: best = g; worst = (round(float(np.degrees(s)), 1), i, j)
    low_y = min(p[1] for p in P)
print('boards vs each other over a full turn: smallest gap %.3f (x4 = %.2f m) at turn %s deg (boards %d, %d)' % (best, 4 * best, worst[0], worst[1], worst[2]))
print('lowest board top %.3f (x4 = %.2f m), highest %.3f (x4 = %.2f m); balcony deck %.3f (x4 = %.2f m)' % (hub[1] - B['rp'] + B['y'], 4 * (hub[1] - B['rp'] + B['y']),
      hub[1] + B['rp'] + B['y'], 4 * (hub[1] + B['rp'] + B['y']), R['balcony']['y1'], 4 * R['balcony']['y1']))
print('CLEAR' if zf > max(zmax.values()) and best > 0 else 'COLLISION')
