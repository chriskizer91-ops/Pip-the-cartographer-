# meta.json for the packer: key, make, one-shots, the rig pivots (from the sculpt) and the counts (from the bake)
import json
D = '/home/claude/work/models/covefolk/odo/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
piv = {k: [round(float(x), 4) for x in v] for k, v in rig['pivots'].items()}
meta = {'key': 'odo', 'label': 'Odo the otter miller', 'make': 'makeOdo', 'acts': ['wave', 'talk', 'nod', 'flag'],
        'note': 'Odo the otter miller, flour sack on his back; the flag one-shot is for when Pip blows the first conch.',
        'dense': bk['dense_tris'],
        'doc': 'makeOdo(): otter miller NPC, 2.7 m to the hat top; parts body, head, hat, armL (holds the sack rope), armR, legL, legR, tail, sack, flag (hidden except in its one-shot); no floor; one-shots wave, talk, nod, flag',
        'rig': {'pivots': piv}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
