# close-up renders of the painted dense model. usage: dbgview.py out.png yaw,pitch[,cy,ppu] ...
import numpy as np, cv2, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
d = np.load(V.D + 'out/dense_painted.npz'); P = ['shell', 'body', 'eyeR', 'eyeL']
v = np.concatenate([d[n + '_v'] for n in P]); c = np.concatenate([d[n + '_col'] for n in P])
ims = []
for a in sys.argv[2:]:
    x = [float(t) for t in a.split(',')]; yaw, pitch = x[0], x[1]; cy = x[2] if len(x) > 2 else 1.3; ppu = x[3] if len(x) > 3 else 260
    ims.append(R.splat(v, c, yaw, ppu=ppu, size=(560, 560), center=(0, cy), k=3, pitch=pitch)[0])
cv2.imwrite(sys.argv[1], cv2.cvtColor(np.hstack(ims), cv2.COLOR_RGB2BGR))
