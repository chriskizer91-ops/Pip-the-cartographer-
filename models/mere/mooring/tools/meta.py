# meta.json for the packer: key, make, rig (footprint radius incl. the trailing rope, height), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/mooring/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
p = g['pos_post']; r = float(np.linalg.norm(p[:, [0, 2]], axis=1).max())
meta = {'key': 'mooring', 'label': 'Mooring post', 'make': 'makeMooringPost', 'acts': [],
        'note': 'A 1.5 m square mooring post with a mossy top and pebbled foot, two rope turns round its middle and the loose end trailing along the ground to a knot and a frayed tip.',
        'dense': bk['dense_tris'],
        'doc': 'makeMooringPost(): 1.5 m tall square post (0.57 m wide), foot centred at the origin, wide drawn face to +z; one still piece post (timber, two rope turns, trailing rope, knot, frayed tip; the rope runs off toward +x and a little -z, tip about 1.3 m out); no floor; no one-shots',
        'rig': {'r': round(r, 3), 'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
