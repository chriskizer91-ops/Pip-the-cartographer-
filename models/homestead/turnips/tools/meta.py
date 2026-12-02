# meta.json for the packer: key, make, one-shots (none), rig (size, turnip feet), counts from the bake
import json
D = '/home/claude/work/models/homestead/turnips/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'turnips', 'label': 'Turnip patch', 'make': 'makeTurnipPatch', 'acts': [],
        'note': 'A square stone-bordered bed of dark soil with six pink-and-cream turnips in two rows; their leaves sway lightly in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeTurnipPatch(): %.1f x %.1f m bed, %.2f m to the leaf tips, centred, facing +z; parts bed (still) and leaves (sway); userData.setWind(0..2), userData.turnips (feet); no floor; no one-shots' % (rig['width'], rig['depth'], rig['height']),
        'rig': {'size': [rig['width'], rig['height'], rig['depth']], 'border': round(rig['hb'], 3), 'soil': round(rig['soil'], 3), 'turnips': rig['centres']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
