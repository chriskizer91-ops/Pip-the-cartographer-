# meta.json for the packer: key, make, one-shots (none), rig (post centres, board extent, map face), counts from the bake
import json
D = '/home/claude/work/models/survey/mapboard/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'mapboard', 'label': 'Map board', 'make': 'makeMapBoard', 'acts': [],
        'note': 'A plank board on two brass-capped posts lashed with teal rope, standing on stone feet, with a parchment map pinned to it.',
        'dense': bk['dense_tris'],
        'doc': 'makeMapBoard(): %.1f m wide, %.2f m tall map board facing +z (two posts on stone feet, plank board, pinned parchment map); one still piece (board); no floor; no one-shots' % (rig['width'], rig['height']),
        'rig': {'width': rig['width'], 'height': rig['height'], 'posts': rig['posts'], 'postHalf': round(rig['pw'], 4), 'boardY': rig['boardY'], 'boardZ': rig['boardZ'], 'mapZ': rig['mapZ']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
