# Write meta.json (what the packer reads) from out/rig.json and the dense sculpt's triangle count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz')
dense = int(sum(len(d[k]) for k in d.files if k.endswith('_f')))
z = np.load(ME + 'out/game.npz'); allp = np.concatenate([z['pos_' + n] for n in z['names']])
lo, hi = allp.min(0), allp.max(0)
R = lambda a: [round(float(x), 3) for x in a]
fl = r['floor']; dk = r['deck']
rig = {'floor': fl, 'size': R(hi - lo), 'crown': round(dk['crown'], 3), 'deckW': round(dk['W'], 3), 'arch': [round(dk['arch_span'], 2), round(dk['arch_rise'], 2)]}
meta = {'key': 'archbridge', 'label': 'Stone arch footbridge', 'make': 'makeArchBridge', 'acts': [],
        'note': 'The stone footbridge from your K2 kit sheet: Pip can walk over its curved deck between the timber railings; the grass tufts sway.',
        'dense': dense,
        'doc': 'makeArchBridge(): %.1f m long (z) x %.1f m wide, deck crown %.2f m, arch %.1f m wide x %.1f m high; pieces body, grass (sways); floor = { profile [[z, y] x %d] along the span, w %.2f (clear width), x }; no one-shots' % (hi[2] - lo[2], hi[0] - lo[0], dk['crown'], dk['arch_span'], dk['arch_rise'], len(fl['profile']), fl['w']),
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense, 'size', (hi - lo).round(2))
