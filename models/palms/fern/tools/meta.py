# meta.json for the packer: key, make, rig (root point, clump size), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/fern/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
p = g['pos_fern']; r = float(np.percentile(np.linalg.norm(p[:, [0, 2]], axis=1), 95))
meta = {'key': 'fern', 'label': 'Fern clump', 'make': 'makeFernClump', 'acts': [],
        'note': 'A 1.2 m clump of nine arching saw-toothed fern fronds that sway gently in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeFernClump(opts): 1.2 m tall fern clump, root at the origin; one piece, fern (9 fronds, gentle sway); no floor; no one-shots; opts { mat, sway }',
        'rig': {'root': rig['crown'], 'r': round(r, 3), 'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
