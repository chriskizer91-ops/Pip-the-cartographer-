# Write meta.json (what the packer reads) from the rig measured by sculpt.py and the dense count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz')
dense = int(sum(len(d[k]) for k in d.files if k.endswith('_f')))
R = lambda a: [round(float(x), 4) for x in a]
rig = {'body': R(r['body']), 'eye': {'l': R(r['eyel']), 'r': R(r['eyer'])},
       'legs': {n: {k: R(v) for k, v in r['leg' + n].items()} for n in ('fl', 'fr', 'rl', 'rr')},
       'top': round(r['top'], 3), 'span': R(r['span']), 'pad': R(r['pad'])}
meta = {'key': 'pondskater', 'label': 'Pondskater, water strider (foe)', 'make': 'makePondskater', 'acts': ['bump', 'hurt'],
        'note': 'A teal water strider that skates on the pond on four flat foot pads; it glides, lunges to bump Pip and flinches when hit.',
        'dense': dense,
        'doc': 'makePondskater(): 1.5 m across the feet, 1.85 m front to rear pads, 0.9 m tall; pieces body, eyel, eyer, thigh/shin/pad x 4 legs '
               '(fl fr rl rr, two-bone legs solved each frame, pads flat on y = 0 = the water); no floor; moving = skate glide; one-shots bump, hurt',
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense)
