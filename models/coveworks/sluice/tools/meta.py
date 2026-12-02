# meta.json for the packer: key, make, one-shots (open, close), rig (gate travel, wheel pivot + axle), counts from the bake
import json
D = '/home/claude/work/models/coveworks/sluice/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'sluice', 'label': 'Sluice gate', 'make': 'makeSluiceGate', 'acts': ['open', 'close'],
        'note': 'Plank gate with iron bands between two stone piers; open winds the crank wheel and slides the gate up, close lowers it.',
        'dense': bk['dense_tris'],
        'doc': 'makeSluiceGate(): 3.0 m wide sluice (two stepped stone piers, lintel beam, iron posts); parts body (still, grass sways), '
               'gate (slides up %.2f m in its posts: userData.setGate(0..1), 1 = fully up) and wheel (crank wheel on a pivot at the hub, %g turns over the travel); '
               'no floor; one-shots open / close (about 2 s)' % (rig['rise'], rig['turns']),
        'rig': {'hub': rig['hub'], 'axle': rig['axle'], 'rise': rig['rise'], 'turns': rig['turns'], 'gateX': rig['gateX'], 'gateW': rig['gateW'],
                'gateH': rig['gateH'], 'opening': rig['opening'], 'beamTop': rig['beamTop']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
