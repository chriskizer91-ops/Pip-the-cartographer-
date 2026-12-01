# meta.json for the packer: key, make, no one-shots (static), rig (height, size), counts from the bake
import json
D = '/home/claude/work/models/survey/inkbottle/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'inkbottle', 'label': 'Ink bottle and quill', 'make': 'makeInkBottle', 'acts': [],
        'note': 'A faceted dark-violet glass ink bottle with a brass neck ring and a cream feather quill standing in it.',
        'dense': bk['dense_tris'],
        'doc': 'makeInkBottle(): 0.5 m tall with the quill (bottle about 0.23 m), axis at x = z = 0, base at y = 0, quill leaning toward +x; still pieces bottle and quill (double-sided); no floor; no one-shots',
        'rig': {'height': rig['height'], 'size': rig['size']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
