# meta.json for the packer: key, make, no one-shots, rig (the seal's top centre and its facing), counts from the bake
import json
D = '/home/claude/work/models/survey/mapcorner/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'mapcorner', 'label': 'Torn map corner', 'make': 'makeMapCorner', 'acts': [],
        'note': 'A torn, slightly curled corner of a parchment map (river, land and a dashed route) with a red wax seal that glows faintly; a pickup.',
        'dense': bk['dense_tris'],
        'doc': 'makeMapCorner(): 0.6 m torn map corner, map face toward +z, origin at its centre (a pickup: the scene adds spin and bob); pieces map (paper + wax seal) and ribbon (two tails, double sided); the seal glows faintly and pulses slowly; no floor; no one-shots',
        'rig': {'size': rig['size'], 'seal': rig['seal'], 'sealNormal': rig['sealNormal']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
