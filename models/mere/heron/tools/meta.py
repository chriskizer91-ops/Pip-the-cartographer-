# meta.json for the packer: key, make, rig (plinth steps, overall size), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/heron/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz'); rig = json.load(open(D + 'out/rig.json'))
p = np.concatenate([g['pos_' + n] for n in g['names']])
lo, up = rig['lower'], rig['upper']
meta = {'key': 'heron', 'label': 'Heron statue', 'make': 'makeHeronStatue', 'acts': [],
        'note': 'A carved stone heron on a two-step stone plinth, with leaves and three pink flowers at its foot.',
        'dense': bk['dense_tris'],
        'doc': 'makeHeronStatue(): 2.5 m tall stone heron on a two-step plinth (lower step %.2f x %.2f m, %.2f m high; upper step %.2f x %.2f m, %.2f m high), '
               'base y = 0, centred on the lower step; pieces stone (one-sided) and leaves (leaves, stems, flowers; double-sided); static, no floor, no one-shots'
               % (lo['w'], lo['d'], lo['h'], up['w'], up['d'], up['h']),
        'rig': {'lower': lo, 'upper': up, 'w': round(float(p[:, 0].max() - p[:, 0].min()), 3), 'd': round(float(p[:, 2].max() - p[:, 2].min()), 3),
                'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
