# Write meta.json (what the packer reads) from the rig measured by sculpt.py and the dense count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json')); d = np.load(ME + 'out/dense.npz')
dense = int(sum(len(d[k]) for k in d.files if k.endswith('_f')))
R = lambda a: [round(float(x), 4) for x in a]
piv = {k.lower(): R(v) for k, v in r.items() if isinstance(v, list) and len(v) == 3}
q = r['q']
rig = {'piv': piv, 'tuck': {'rx': round(r['tuck']['rx'], 4), 'dy': round(r['tuck']['dy'], 4)}, 'top': round(r['shellTop'], 3),
       'core': [0, .8, 0], 'eye': R([q['ex'], q['ey'], q['ez']]), 'w': 1.2, 'h': round(r['shellTop'], 2)}
meta = {'key': 'snapclaw', 'label': 'Snapclaw, sandstone hermit crab (foe)', 'make': 'makeSnapclaw', 'acts': ['popout', 'pinch', 'hurt'],
        'note': 'A hermit crab under a sandstone block: tucked in it looks like a plain cove stepping block; it pops out, scuttles sideways and pinches.',
        'dense': dense,
        'doc': 'makeSnapclaw(): shell block 1.2 m wide, 1.34 m tall standing; pieces shell, gap, body, eyes, claws + pincer fingers, 8 legs; no floor; one-shots popout, pinch, hurt; walk = sideways scuttle; userData.setTucked(bool)',
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense)
