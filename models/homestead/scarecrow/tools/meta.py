# meta.json for the packer: key, make, one-shots (none), rig (the arm's shoulder pivot), counts from the bake
import json
D = '/home/claude/work/models/homestead/scarecrow/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'scarecrow', 'label': 'Scarecrow', 'make': 'makeScarecrow', 'acts': [],
        'note': 'A straw-hatted scarecrow with a red neckerchief; its gloved arm points (setPoint / pointAt) and its straw sways in the wind.',
        'dense': bk['dense_tris'],
        'doc': 'makeScarecrow(): 2.5 m scarecrow on a post, facing +z, pointing arm along +x; parts body (still, straw sways) and arm (pivot at the left shoulder; userData.setPoint(yaw) / pointAt(x, z) aim it); no floor; no one-shots',
        'rig': {'pivot': rig['pivot'], 'height': rig['height'], 'armLen': rig['arm_len'], 'tip': rig['tip']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
