# meta.json for the packer: key, make, rig (bush size, foot), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/palms/hibiscusbush/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz')
p = g['pos_hibiscus']; rr = np.linalg.norm(p[:, [0, 2]], axis=1); r = float(np.percentile(rr, 95)); foot = float(np.percentile(rr[p[:, 1] < .08], 90))
meta = {'key': 'hibiscusbush', 'label': 'Hibiscus bush', 'make': 'makeHibiscusBush', 'acts': [],
        'note': 'A 1.5 m round leafy hibiscus bush with big pink flowers and a bud, swaying gently in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeHibiscusBush(opts): 1.5 m round leafy bush, foot centre at the origin; one piece, hibiscus (leaves + 5 pink flowers + bud, gentle sway); no floor; no one-shots; opts { mat, sway }',
        'rig': {'r': round(r, 3), 'h': round(float(p[:, 1].max()), 3), 'footR': round(foot, 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
