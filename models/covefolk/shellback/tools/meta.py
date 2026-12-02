# meta.json for the packer: key, make, one-shots, the rig (pivots, floor, waterline from the sculpt) and the counts (from the bake)
import json
D = '/home/claude/work/models/covefolk/shellback/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
fl = rig['floor']
meta = {'key': 'shellback', 'label': 'Shellback the ferry turtle', 'make': 'makeShellback', 'acts': ['dive', 'surface'],
        'note': 'Shellback the ferry turtle: Pip rides the round plank deck; swim = slow flipper strokes, dive sinks the deck just under the water and comes back.',
        'dense': bk['dense_tris'],
        'doc': 'makeShellback(): ferry turtle, 3.5 m nose to tail, deck top %.2f m above the belly; parts body (shell, deck, rail, mast, crate, blanket, straps), head, ffll, fflr, rfll, rflr, lamp (swings, glass glows), pennant (flutters); floor { y %.2f, r %.2f, part body }; waterline %.2f; one-shots dive, surface' % (fl['y'], fl['y'], fl['r'], rig['waterline']),
        'rig': {'pivots': rig['pivots'], 'floor': fl, 'waterline': rig['waterline'], 'deckTop': rig['deckTop']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
