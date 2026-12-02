# meta.json for the packer: key, make, rig (deck floor, pole foot / tip / half width, footprint), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/raft/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz'); rig = json.load(open(D + 'out/rig.json'))
p = g['pos_raft']; q = g['pos_pole']
fl = rig['floor']
meta = {'key': 'raft', 'label': 'Log raft with pole', 'make': 'makeLogRaft', 'acts': [],
        'note': 'Five lashed logs with cut, ringed ends, two rope-bound cross-sticks and a punting pole leaning back over the deck.',
        'dense': bk['dense_tris'],
        'doc': 'makeLogRaft(): five 0.56 m logs, 3.0 m long (along z, cut ends to +z) and 2.8 m across, bottoms at y = 0, centred on the origin; '
               'two cross-sticks with rope and four lashings; pieces raft (still) and pole (its own pivot at the foot: parts.pole, the level can lift it); '
               'floor = flat log tops { y %.2f, w %.2f, d %.2f }; no one-shots' % (fl['y'], fl['w'], fl['d']),
        'rig': {'floor': fl, 'poleFoot': rig['poleFoot'], 'poleTip': rig['poleTip'], 'poleHalf': rig['poleHalf'],
                'w': round(float(p[:, 0].max() - p[:, 0].min()), 3), 'd': round(float(p[:, 2].max() - p[:, 2].min()), 3),
                'h': round(float(max(p[:, 1].max(), q[:, 1].max())), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
