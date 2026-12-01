# Write meta.json (what the packer reads) from out/rig.json and the dense sculpt's triangle count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz')
dense = int(sum(len(d[k]) for k in d.files if k.endswith('_f')))
z = np.load(ME + 'out/game.npz'); allp = np.concatenate([z['pos_' + n] for n in z['names']])
lo, hi = allp.min(0), allp.max(0)
R = lambda a: [round(float(x), 4) for x in a]
fl = {k: round(float(v), 3) for k, v in r['floor'].items()}
rig = {'wheel': R(r['wheel']), 'door': R(r['door']), 'vane': R(r['vane']), 'floor': fl, 'ridge': round(r['ridge'], 2),
       'size': R(hi - lo), 'wheelR': 2.6}
meta = {'key': 'watermill', 'label': 'Watermill', 'make': 'makeWatermill', 'acts': ['open', 'close'],
        'note': 'The mill from your H1 sheet: the wheel turns under its falling water, the windows and porch lantern glow, the front door opens, and Pip can stand on the little balcony on the ridge.',
        'dense': dense,
        'doc': 'makeWatermill(): %.1f x %.1f m footprint, %.1f m to the ridge (rooster %.1f m); pieces body, wheel (userData.wheelSpeed, 0.6 rad/s), door (hinge), vane, water (separate sheets, setWater); floor = ridge balcony {y %.2f, w, d, x, z}; one-shots open, close' % (hi[0] - lo[0], hi[2] - lo[2], r['ridge'], hi[1], fl['y']),
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense, 'size', (hi - lo).round(2))
