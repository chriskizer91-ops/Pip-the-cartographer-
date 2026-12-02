# meta.json for the packer: key, make, one-shots, the rig pivots (from the sculpt), the rod / line numbers and the counts (from the bake)
import json
D = '/home/claude/work/models/mere/fennimore/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
r4 = lambda v: [round(float(x), 4) for x in v]
piv = {k: r4(v) for k, v in rig['pivots'].items()}
rod = rig['rod']
meta = {'key': 'fennimore', 'label': 'Fennimore, frog fisherman', 'make': 'makeFennimore', 'acts': ['cast', 'reel', 'talk'],
        'note': 'Fennimore the frog fisherman: yellow rain hat, patched vest, creel basket, and a rod on his back that he swings off to cast and reel.',
        'walk': True, 'dense': bk['dense_tris'],
        'doc': 'makeFennimore(): frog NPC, 2.7 m to the hat top; parts body (+ strap, buckle, buttons), head, hat, armL, armR, legL, legR, bag (creel), '
               'rod (on his back; in his right hand for cast and reel), line + bob (bobber and hook, hang from the rod tip); no floor; walk; one-shots cast, reel, talk',
        'rig': {'pivots': piv, 'rodB': r4(rod['b']), 'rodT': r4(rod['t']), 'lineAt': r4(rod['lineAt']), 'bobTop': r4(rod['bobTop']),
                'handR': [-.86, .93, -.06], 'handL': [.86, .93, -.06]}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
