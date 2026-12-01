# meta.json for the packer: key, make, rig (crown point, collision sizes), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/youngpalm/'; NS = 6
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); L = np.load(D + 'out/low_exact.npz')
tv = L['trunk_v']; ring = lambda i: float(np.linalg.norm(tv[i * NS:(i + 1) * NS][:, [0, 2]] - tv[i * NS:(i + 1) * NS][:, [0, 2]].mean(0), axis=1).max())
fr = np.concatenate([L['f%d_v' % i] for i in range(1, 6)])
canopy = {'y': round(float(fr[:, 1].mean()), 3), 'r': round(float(np.percentile(np.linalg.norm(fr[:, [0, 2]] - [rig['axis_x'], 0], axis=1), 95)), 3)}
meta = {'key': 'youngpalm', 'label': 'Young palm', 'make': 'makeYoungPalm', 'acts': [],
        'note': 'A 2.5 m young palm: a short stepped trunk on a wide foot and five broad saw-toothed fronds that sway in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeYoungPalm(opts): 2.5 m tall young palm, foot at the origin; one piece, palm (trunk + 5 fronds, fronds sway); no floor; no one-shots; opts { mat, sway }',
        'rig': {'crown': rig['crown'], 'trunkR': round(ring(3), 3), 'footR': round(ring(0), 3), 'canopy': canopy}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
