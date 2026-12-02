# meta.json for the packer: key, make, one-shots, rig (the conch's hang point), counts from the bake
import json
D = '/home/claude/work/models/coveworks/conchpost/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'conchpost', 'label': 'Conch post', 'make': 'makeConchPost', 'acts': ['blow'],
        'note': 'Bent timber post on a stone footing; the pink conch swings on its chain, and blow kicks it into a bigger swing.',
        'dense': bk['dense_tris'],
        'doc': 'makeConchPost(): 3.0 m tall bent timber post on five stones, the arm reaching 1.6 m along +x; parts post (still, grass sways) and conch (chain + shell on a pivot under the arm rope); no floor; one-shot blow',
        'rig': {'pivot': rig['pivot'], 'conchX': round(rig['conch_axis_x'], 4)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
