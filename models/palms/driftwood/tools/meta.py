# meta.json for the packer: key, make, rig (size, each limb's centre line and radius for simple collision), counts from the bake
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import shapes as S
D = '/home/claude/work/models/palms/driftwood/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); L = np.load(D + 'out/low_exact.npz')
limbs = {}
for n, (k, nodes) in S.LIMBS.items():
    v = L[n + '_v'].reshape(-1, k, 3); c = v.mean(1); r = np.linalg.norm(v - c[:, None], axis=2).max(1)
    limbs[n] = {'pts': [[round(float(x), 3) for x in p] for p in c], 'r': [round(float(x), 3) for x in r]}
meta = {'key': 'driftwood', 'label': 'Driftwood log', 'make': 'makeDriftwood', 'acts': [],
        'note': 'A pale, weathered driftwood log lying on the sand: hollow at its front end, with two long branches, a short stub and patches of moss.',
        'dense': bk['dense_tris'],
        'doc': 'makeDriftwood(opts): %.1f m wide, %.2f m tall, %.1f m deep log centred on its footprint, hollow end at the front left; one still piece (log); no floor; no one-shots; opts { mat }' % tuple(rig['size']),
        'rig': {'size': rig['size'], 'limbs': limbs}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig']['size'])
