# meta.json for the packer: key, make, one-shots, the rig pivots (from the sculpt) and the counts (from the bake)
import json
D = '/home/claude/work/models/homestead/vellum/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
piv = {k: [round(float(x), 4) for x in v] for k, v in rig['pivots'].items()}
meta = {'key': 'vellum', 'label': 'Aunt Vellum, barn owl mapmaker', 'make': 'makeAuntVellum', 'acts': ['talk', 'nod', 'give'],
        'note': 'Aunt Vellum the barn owl mapmaker: glasses, teal shawl, satchel and a rolled scroll she hands over in the give one-shot.',
        'walk': True, 'dense': bk['dense_tris'],
        'doc': 'makeAuntVellum(): barn owl NPC, 3.0 m to the head top; parts body, head (+ glasses), shawl, wingL (holds the scroll), wingR, legL, legR, bag, scroll; no floor; walk = waddle; one-shots talk, nod, give',
        'rig': {'pivots': piv}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
