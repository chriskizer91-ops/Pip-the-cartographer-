# meta.json for the packer: key, make, one-shots, rig (hinge, up angle, rings, tips, link sizes, floor), counts from the bake
import json, math
D = '/home/claude/work/models/homestead/drawbridge/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'drawbridge', 'label': 'Drawbridge', 'make': 'makeDrawbridge', 'acts': ['lower', 'raise'],
        'note': 'Two stone towers with orange banners and a plank drawbridge on iron chains; lower swings the deck down flat to walk on, raise hauls it back up.',
        'dense': bk['dense_tris'],
        'doc': 'makeDrawbridge(): %.1f m wide, %.1f m tall towers, %.1f m deep with the deck down (deck %.1f x %.1f m); parts base (towers, banners, plants: still, sway), deck (hinge pivot: userData.setDeck(0..1), 0 = up %.0f deg as drawn, 1 = down) and chain (%d instanced links); floor = the deck top when fully down; one-shots lower / raise (2.5 s)'
               % (rig['size'][0], rig['size'][1], rig['size'][2], rig['W'], rig['L'], math.degrees(rig['up']), bk['links']),
        'rig': {k: rig[k] for k in ('hinge', 'up', 'ringL', 'ringR', 'tipL', 'tipR', 'link', 'pitch', 'nlinks', 'floor')}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
