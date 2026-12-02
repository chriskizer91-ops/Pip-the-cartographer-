# meta.json for the packer: key, make, no one-shots (static), rig (length, radius), counts from the bake
import json
D = '/home/claude/work/models/survey/rolledmap/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'rolledmap', 'label': 'Rolled map', 'make': 'makeRolledMap', 'acts': [],
        'note': 'A rolled parchment map with its spiral end, tied with a teal ribbon, knot and two swallow-tail tails.',
        'dense': bk['dense_tris'],
        'doc': 'makeRolledMap(): 0.7 m parchment roll lying on the ground along x (spiral end at -x), teal ribbon band, knot and two tails on its +z side; one still piece (map); no floor; no one-shots',
        'rig': {'length': rig['length'], 'radius': round(rig['r'], 4), 'size': rig['size']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
