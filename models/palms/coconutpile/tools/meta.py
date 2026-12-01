# meta.json for the packer: key, make, rig (size, coconut centres and radii for collision), counts from the bake
import json
D = '/home/claude/work/models/palms/coconutpile/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'coconutpile', 'label': 'Coconut pile', 'make': 'makeCoconutPile', 'acts': [],
        'note': 'A little pile of three faceted coconuts, each with its three dark eyes: two on the ground and one resting on top behind them.',
        'dense': bk['dense_tris'],
        'doc': 'makeCoconutPile(opts): 0.8 m wide, %.2f m tall pile of 3 coconuts centred on the origin; one still piece (pile); no floor; no one-shots; opts { mat }' % rig['size'][1],
        'rig': {'size': rig['size'], 'nuts': [{'c': rig['centres'][n], 'r': rig['r'][n]} for n in ('nut0', 'nut1', 'nut2')]}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig']['size'])
