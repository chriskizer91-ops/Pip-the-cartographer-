# meta.json for the packer: key, make, one-shots (none), rig (sizes, wheel hub and radius), counts from the bake
import json
D = '/home/claude/work/models/homestead/wheelbarrow/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'wheelbarrow', 'label': 'Wheelbarrow', 'make': 'makeWheelbarrow', 'acts': [],
        'note': 'A wooden wheelbarrow: flared plank tray on two rails with banded handles, two legs and a spoked iron-tyred wheel that turns on its axle.',
        'dense': bk['dense_tris'],
        'doc': 'makeWheelbarrow(): %.1f m long, %.2f m wide, %.2f m tall, wheel at +z; pieces body (still) and wheel (pivot at the hub, turns about x: userData.setRoll(angle), userData.radius = %.3f m); no floor; no one-shots' % (rig['length'], rig['width'], rig['height'], rig['radius']),
        'rig': {'length': rig['length'], 'width': rig['width'], 'height': rig['height'], 'radius': rig['radius'], 'hub': rig['hub']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
