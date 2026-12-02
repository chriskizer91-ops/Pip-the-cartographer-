# meta.json for the packer: key, make, one-shots (none), rig (floor, size), counts from the bake
import json
D = '/home/claude/work/models/coveworks/stepblock/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); F = rig['floor']; W, H, Dp = rig['size']
fl = {'y': F['y'], 'w': F['w'], 'd': F['d']}
meta = {'key': 'stepblock', 'label': 'Sandstone stepping block', 'make': 'makeStepBlock', 'acts': [],
        'note': 'A squat faceted sandstone block about 1 m across; Pip can stand on its flat top. Snapclaw hides among these.',
        'dense': bk['dense_tris'],
        'doc': 'makeStepBlock(): %.2f m wide (x), %.2f m deep (z), %.2f m tall faceted sandstone block; one still piece (block); floor { y %.2f, w %.2f, d %.2f } on the origin; no one-shots'
               % (W, Dp, H, F['y'], F['w'], F['d']),
        'rig': {'floor': fl, 'size': [W, H, Dp], 'ridge': rig['ridge']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
