# meta.json for the packer: key, make, rig (crown pivot, walkable trunk line, sizes), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/leaningpalm/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); L = np.load(D + 'out/low_exact.npz')
tv = L['trunk_v']; ring = lambda i: float(np.linalg.norm(tv[i * 7:(i + 1) * 7] - tv[i * 7:(i + 1) * 7].mean(0), axis=1).max())
fr = np.concatenate([L[k + '_v'] for k in ('fa', 'fb', 'fc', 'fd', 'fe', 'ff', 'fg', 'f8', 'f9')])
cr = np.array(rig['crown'])
canopy = {'c': [round(float(c), 3) for c in cr], 'y': round(float(fr[:, 1].mean()), 3),
          'r': round(float(np.percentile(np.linalg.norm(fr[:, [0, 2]] - cr[[0, 2]], axis=1), 95)), 3)}
# walkable top line: the middle of the trunk's flat top face, from just above the flared foot (ring 1) to the last ring before
# the coconuts (ring 8); the full bend is in pts (Pip should follow pts; a -> b is its straight chord)
P = rig['line_pts'][:8]; W = rig['line_w'][:8]
line = {'a': P[0], 'b': P[-1], 'w': round(float(np.mean(W[1:])), 2), 'pts': P}
meta = {'key': 'leaningpalm', 'label': 'Leaning palm', 'make': 'makeLeaningPalm', 'acts': [],
        'note': 'A 6 m palm whose ringed trunk bends about 5 m out; Pip can walk up the flat top of the trunk. Nine saw-toothed fronds sway in the wind; three coconuts hang under the crown.',
        'dense': bk['dense_tris'],
        'doc': 'makeLeaningPalm(opts): 6.0 m tall palm leaning about 4.8 m toward +x (crown at x 4.8), foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); userData.line = { a, b, w, pts } along the trunk top (pts = the bend); no floor; no one-shots; opts { mat, nmat, sway }',
        'rig': {'crown': rig['crown'], 'footR': round(ring(0), 3), 'canopy': canopy, 'line': line}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], json.dumps(meta['rig'])[:400])
