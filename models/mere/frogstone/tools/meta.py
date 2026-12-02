# meta.json for the packer: key, make, rig (footprint radius, height), counts
import json, numpy as np
D = '/home/claude/work/models/mere/frogstone/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
r = float(max(np.linalg.norm(g['pos_' + n][:, [0, 2]], axis=1).max() for n in g['names']))
meta = {'key': 'frogstone', 'label': 'Frog standing stone', 'make': 'makeFrogStone', 'acts': [],
        'note': 'A mossy carved stone frog with big round eyes and a carved smile, boulders at its feet, leaves and a pink hibiscus; the leaves sway a little.',
        'dense': bk['dense_tris'],
        'doc': 'makeFrogStone(): 2.0 m tall to the eye tops, %.2f m wide with the leaves, %.2f m deep; pieces stone (frog and boulders) and plants (leaves and flower, two-sided, wind sway); no floor, no one-shots' % (rig['w'], rig['d']),
        'rig': {'r': round(r, 3), 'h': rig['top']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
