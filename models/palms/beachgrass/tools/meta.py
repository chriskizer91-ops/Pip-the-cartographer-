# meta.json for the packer: key, make, rig (tuft size), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/beachgrass/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
p = g['pos_grass']; r = float(np.percentile(np.linalg.norm(p[:, [0, 2]], axis=1), 95))
meta = {'key': 'beachgrass', 'label': 'Beach grass tuft', 'make': 'makeBeachGrass', 'acts': [],
        'note': 'A 0.7 m tuft of thirteen faceted yellow-green grass blades that sway in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeBeachGrass(opts): 0.7 m tall beach grass tuft, foot centred at the origin; one piece, grass (13 blades, wind sway); no floor; no one-shots; opts { mat, sway }',
        'rig': {'r': round(r, 3), 'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
