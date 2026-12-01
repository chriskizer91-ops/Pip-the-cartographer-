# meta.json for the packer: key, make, rig (crown pivot, collision sizes), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/coconutpalm/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); L = np.load(D + 'out/low_exact.npz')
tv = L['trunk_v']; ring = lambda i: float(np.linalg.norm(tv[i * 7:(i + 1) * 7][:, [0, 2]] - tv[i * 7:(i + 1) * 7][:, [0, 2]].mean(0), axis=1).max())
fr = np.concatenate([L['f%d_v' % i] for i in range(1, 10)])
canopy = {'y': round(float(fr[:, 1].mean()), 3), 'r': round(float(np.percentile(np.linalg.norm(fr[:, [0, 2]] - [rig['axis_x'], 0], axis=1), 95)), 3)}
meta = {'key': 'coconutpalm', 'label': 'Coconut palm', 'make': 'makeCoconutPalm', 'acts': [],
        'note': 'A 6 m coconut palm: ringed trunk, nine saw-toothed fronds that sway in the wind, and three coconuts under the crown.',
        'dense': bk['dense_tris'],
        'doc': 'makeCoconutPalm(opts): 6.0 m tall palm, foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); no floor; no one-shots; opts { mat, nmat, sway }',
        'rig': {'crown': rig['crown'], 'trunkR': round(ring(3), 3), 'footR': round(ring(0), 3), 'canopy': canopy}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
