# meta.json for the packer: key, make, rig (pad size, floor, flower centre), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/lilypad/'
bk = json.load(open(D + 'out/bake.json')); rig = json.load(open(D + 'out/rig.json')); fit = json.load(open(D + 'out/fit.json'))
rr = float(min(fit['P']['rr'])); fl = {'y': round(rig['T'], 3), 'r': round(.95 * rr, 3)}
meta = {'key': 'lilypad', 'label': 'Lily pad with flower', 'make': 'makeLilyPad', 'acts': [],
        'note': 'A 1 m faceted lily pad with a notch and a pink water-lily; Pip can stand on its flat top.',
        'dense': bk['dense_tris'],
        'doc': 'makeLilyPad(opts): 1 m round lily pad (6 cm thick, wedge notch to the front-left) with a pink water-lily (0.4 m tall); '
               'one still piece "pad", 40 triangles; floor { y: %.2f, r: %.2f } (the flat pad top); no one-shots; opts { mat }' % (fl['y'], fl['r']),
        'rig': {'r': rig['r'], 'h': rig['h'], 'flower': rig['flower'], 'floor': fl}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig'])
