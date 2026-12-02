# meta.json for the packer: key, make, rig (collision sizes, canopy), counts from the bake
import json
D = '/home/claude/work/models/mere/willow/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'willow', 'label': 'Weeping willow', 'make': 'makeWillow', 'acts': [],
        'note': 'A 7 m weeping willow: twisted trunk, five drooping crowns of hanging fronds that sway in the wind, and bushes, pink flowers and rocks at its foot.',
        'dense': bk['dense_tris'],
        'doc': 'makeWillow(opts): 7.0 m tall willow, trunk foot at the origin; pieces tree (trunk, boughs, five crowns; fronds sway) and foot (2 bushes, 2 flowers, 2 rocks); no floor; no one-shots; opts { mat, fmat, sway }',
        'rig': {'trunkR': rig['trunk_r'], 'footR': rig['foot_r'], 'canopy': rig['canopy']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
