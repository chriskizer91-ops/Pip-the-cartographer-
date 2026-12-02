# meta.json for the packer: key, make, one-shot (crank), rig (shaft, roller axle, rope top / length, bucket travel), counts from the bake
import json
D = '/home/claude/work/models/homestead/well/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'well', 'label': 'Stone well', 'make': 'makeStoneWell', 'acts': ['crank'],
        'note': 'Round stone well with a tiled roof and a rope windlass; the shaft is open and dark so Pip can jump down it, and crank lowers the bucket into it and winds it back up.',
        'dense': bk['dense_tris'],
        'doc': 'makeStoneWell(): %.1f m tall stone well (ring %.2f m across, centred on the origin, windlass along x); parts body (still; leaves and the rope end sway), '
               'roller (drum + axle on a pivot on the axle), rope (scales from its top), bucket (moves down); userData.shaft = { r %.2f, y %.2f } (hollow, '
               'dark down to %.2f); setBucket(0..1) lowers the bucket (1 = %.2f m down); one-shot crank (lowers then raises it, about 3.6 s); no floor'
               % (2.0, 2 * rig['scale'], rig['shaft']['r'], rig['shaft']['y'], rig['shaft']['bottom'], rig['drop']),
        'rig': {'shaft': rig['shaft'], 'axle': rig['axle'], 'drumR': rig['drumR'], 'ropeTop': rig['ropeTop'], 'ropeLen': rig['ropeLen'],
                'drop': rig['drop'], 'bucketTop': rig['bucketTop']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
