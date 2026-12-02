# meta.json for the packer: key, make, rig (clump size), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/cattails/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
p = np.concatenate([g['pos_reeds'], g['pos_stones']]); r = float(np.percentile(np.linalg.norm(p[:, [0, 2]], axis=1), 95))
meta = {'key': 'cattails', 'label': 'Cattail reeds', 'make': 'makeCattails', 'acts': [],
        'note': 'A 1.5 m clump of cattails: ten faceted leaves, three orange-brown heads with pale spikes, five stones at the foot; sways in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeCattails(opts): 1.5 m tall cattail clump, foot centred at the origin; pieces reeds (10 leaves, 3 stems, 3 heads, 3 spikes, wind sway) and stones (5, still); the drawn pool is not included; no floor; no one-shots; opts { mat, sway }',
        'rig': {'r': round(r, 3), 'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
