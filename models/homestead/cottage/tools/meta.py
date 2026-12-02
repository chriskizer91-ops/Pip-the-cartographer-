# Write meta.json (what the packer reads) from out/rig.json and the dense sculpt's triangle count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz')
dense = int(sum(len(d[k]) for k in d.files if k.endswith('_f')))
z = np.load(ME + 'out/game.npz'); allp = np.concatenate([z['pos_' + n] for n in z['names']])
lo, hi = allp.min(0), allp.max(0)
R = lambda a: [round(float(x), 4) for x in a]
rig = {'door': R(r['door']), 'doorOpen': -1.6, 'wallR': r['wallR'], 'size': R(hi - lo), 'lo': R(lo), 'hi': R(hi)}
meta = {'key': 'cottage', 'label': "Pip's map cottage", 'make': 'makeMapCottage', 'acts': ['open', 'close'],
        'note': "Pip's round stone cottage from your H2 sheet: the teal door opens, the big map window glows with the map table inside, the two lanterns glow, and the ferns, flowers, cloth and thatch tufts sway in the wind.",
        'dense': dense,
        'doc': "makeMapCottage(): round house 7 m across (wall radius 3.5, centred on the origin), %.1f x %.1f m with the rack and laundry post, %.1f m to the chimney top; pieces body, door (hinge, opens outward), glass (additive window pane), plants (double-sided, sway); one-shots open, close; no floor" % (hi[0] - lo[0], hi[2] - lo[2], hi[1]),
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense, 'size', (hi - lo).round(2))
