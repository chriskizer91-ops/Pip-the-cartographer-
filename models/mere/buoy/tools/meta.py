# meta.json for the packer: key, make, one-shots, rig (the bell's pivot, how far the float hangs below the waterline, footprint radius), counts
import json, numpy as np
D = '/home/claude/work/models/mere/buoy/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
r = float(max(np.linalg.norm(g['pos_' + n][:, [0, 2]], axis=1).max() for n in g['names']))
meta = {'key': 'buoy', 'label': 'Bell buoy', 'make': 'makeBellBuoy', 'acts': ['ring'],
        'note': 'A red and cream striped float with a mossy foot, a brass frame and ring on top and a brass bell; it bobs on the water, and ring swings the bell hard.',
        'dense': bk['dense_tris'],
        'doc': 'makeBellBuoy(): 2.0 m from the float\'s bottom to the ring\'s top, y = 0 the waterline (%.2f m hangs below), float %.2f m across; parts body (float, brackets, frame, ring) and bell (on a pivot at the ring\'s bottom bar), the whole buoy bobs; no floor; one-shot ring' % (rig['below'], 2 * rig['float_r']),
        'rig': {'pivot': rig['pivot'], 'below': rig['below'], 'r': round(r, 3), 'h': rig['top']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
