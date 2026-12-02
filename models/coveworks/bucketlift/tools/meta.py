# meta.json for the packer: key, make, one-shots (none), rig (pivot, lengths, floor), counts from the bake
import json
D = '/home/claude/work/models/coveworks/bucketlift/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
K = ('axle', 'postC', 'beamTip', 'groove', 'postFoot', 'postCut', 'postTop', 'ropeBot', 'ropeTop', 'maxLift', 'minTop', 'drawnLift', 'floor', 'cageTop', 'height')
meta = {'key': 'bucketlift', 'label': 'Bucket lift cage', 'make': 'makeBucketLift', 'acts': [],
        'note': 'Timber gallows post on a stone footing with a big pulley; a slatted cage hangs from the rope (setLift raises it, setTop sets the pulley height for the level).',
        'dense': bk['dense_tris'],
        'doc': 'makeBucketLift(): %.1f m tall timber lift (post on a stone footing at +x, beam reaching %.1f m along -x, pulley axle %.2f m up), '
               '2 x 2 m slatted cage under the pulley; parts base (still, grass sways), post (stretches), head (beam/brace/strap), pulley '
               '(pivot at the axle, turns with the lift), rope (stretches), cage (with ring + slings); userData.setLift(h) raises the cage h m '
               'off the ground (0 .. maxLift(), %.2f m at the drawn top), userData.setTop(y) puts the pulley axle at y m (>= %.2f; the post and '
               'rope stretch, the travel grows with it); floor = the cage floor { y %.2f, w %.1f, d %.1f, x %.2f, z %.2f, part: cage }; no one-shots'
               % (rig['height'], rig['postC'][0] - rig['beamTip'], rig['axle'][1], rig['maxLift'], rig['minTop'], rig['floor']['y'], rig['floor']['w'], rig['floor']['d'], rig['floor']['x'], rig['floor']['z']),
        'rig': {k: rig[k] for k in K}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
