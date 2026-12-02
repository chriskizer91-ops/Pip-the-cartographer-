# meta.json for the packer: key, make, one-shots (none), rig (each cloth's pivot at its pegs, sizes), counts from the bake
import json
D = '/home/claude/work/models/homestead/laundry/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
piv = {n: [p[0], p[1], 0.0] for n, p in rig['pivots'].items()}      # on the rope's centre line
meta = {'key': 'laundry', 'label': 'Laundry line', 'make': 'makeLaundryLine', 'acts': [],
        'note': 'Two posts in stones with a sagging rope; a shirt, a red cloth and a white cloth pegged on it swing and flutter in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeLaundryLine(): %.1f m long, %.1f m tall, line along x, facing +z; parts frame (still, grass sways) and shirt / red / white (each on a pivot at its pegs, swing + flutter); userData.setWind(0..2); no floor; no one-shots' % (rig['length'], rig['height']),
        'rig': {'pivots': piv, 'length': rig['length'], 'height': rig['height']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
