# meta.json for the packer: key, make, one-shots (none), rig (sizes), counts from the bake
import json
D = '/home/claude/work/models/homestead/haystack/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'haystack', 'label': 'Haystack', 'make': 'makeHaystack', 'acts': [],
        'note': 'A round straw stack in two shingled layers, tied round the neck with a rope band, a spiky straw crown and loose straw at its foot.',
        'dense': bk['dense_tris'],
        'doc': 'makeHaystack(): %.1f m tall, %.1f m across the stack (%.1f m with the loose straw), centred on the origin; one still piece (stack); no floor; no one-shots' % (rig['height'], 2 * rig['radius'], rig['width']),
        'rig': {'height': rig['height'], 'radius': rig['radius'], 'width': rig['width']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
