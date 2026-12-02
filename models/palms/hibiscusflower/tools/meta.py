# meta.json for the packer: key, make, rig (flower centre, height, radius), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/hibiscusflower/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'hibiscusflower', 'label': 'Hibiscus flower', 'make': 'makeHibiscusFlower', 'acts': [],
        'note': 'A 0.6 m pink hibiscus flower: five big petals, a yellow stamen and three leaves, swaying gently in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeHibiscusFlower(opts): 0.6 m tall pink hibiscus flower facing the front (+z, tilted 40 deg up), footprint centred at the origin; one piece, flower (5 petals + stamen + 3 leaves, gentle sway); no floor; no one-shots; opts { mat, sway }',
        'rig': {'centre': rig['centre'], 'h': rig['h'], 'r': rig['r'], 'flowerR': rig['flowerR']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
