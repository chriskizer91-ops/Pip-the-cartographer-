# meta.json for the packer: key, make, no one-shots, rig (size and the three droplet tops), counts from the bake
import json
D = '/home/claude/work/models/survey/inkblot/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'inkblot', 'label': 'Ink blot', 'make': 'makeInkBlot', 'acts': [],
        'note': 'A flat, glossy dark-violet ink puddle with a rounded rim and three loose droplets, lying on the ground.',
        'dense': bk['dense_tris'],
        'doc': 'makeInkBlot(): about 1 m ink puddle lying flat on the ground (top 1.2 cm up, rounded rim band out to the ground), three small droplets to its right; origin mid-footprint, base y = 0, drawn front toward +z; one still piece ink; no floor; no one-shots',
        'rig': {'size': rig['size'], 'drops': rig['drops']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
