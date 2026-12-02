# meta.json for the packer: key, make, one-shots (none), rig (per-block centre, yaw, width, height, top; whole size), counts from the bake
import json
D = '/home/claude/work/models/coveworks/blockstack/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); W, H, Dp = rig['size']; B = rig['blocks']
meta = {'key': 'blockstack', 'label': 'Sandstone block stack (3, grass caps)', 'make': 'makeBlockStack', 'acts': [],
        'note': 'Three grass-capped sandstone blocks, two on the ground and one resting on top; each block is its own piece and the grass tufts sway.',
        'dense': bk['dense_tris'],
        'doc': 'makeBlockStack(): %.2f m wide (x), %.2f m deep (z), %.2f m tall; three still pieces a (left ground block), b (right ground block), '
               'c (top block), each about 1 m across (a %.2f m tall, b %.2f, c %.2f), each its stone and grass cap; tuft tips sway; '
               'userData.blocks gives each block centre/yaw/width/top; no one-shots' % (W, Dp, H, B['a']['h'], B['b']['h'], B['c']['h']),
        'rig': {'size': [W, H, Dp], 'blocks': B}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
