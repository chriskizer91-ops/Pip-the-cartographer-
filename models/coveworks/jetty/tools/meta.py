# meta.json for the packer: key, make, one-shots (none), rig (floor, post centres and tops), counts from the bake
import json
D = '/home/claude/work/models/coveworks/jetty/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); F = rig['floor']
fl = {'y': F['y'], 'w': F['w'], 'd': F['d']}
meta = {'key': 'jetty', 'label': 'Wooden jetty', 'make': 'makeJetty', 'acts': [],
        'note': 'Six thick planks on four rope-lashed posts standing on blue-grey stones; Pip can walk on the flat plank deck.',
        'dense': bk['dense_tris'],
        'doc': 'makeJetty(): 6.0 m long (z) wooden jetty, deck %.2f m wide, top %.2f m up; four rope-lashed posts on stones; one still piece (jetty); floor { y %.2f, w %.2f, d %.2f } on the origin; no one-shots'
               % (F['w'], F['y'], F['y'], F['w'], F['d']),
        'rig': {'floor': fl, 'posts': {k: [round(a, 4) for a in v] for k, v in rig['posts'].items()}, 'postTops': rig['post_tops'], 'postHalf': round(rig['pw'], 4)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
