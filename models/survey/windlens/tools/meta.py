# meta.json for the packer: key, make, one-shots (none), rig (sizes in the lens-centre frame, spin speed), counts
import json
D = '/home/claude/work/models/survey/windlens/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'windlens', 'label': 'Wind Lens', 'make': 'makeWindLens', 'acts': [],
        'note': 'A round gold-rimmed lens with a ring loop on top and crystal-feathered wings; the wind curls in the glass glow and drift slowly round.',
        'dense': bk['dense_tris'],
        'doc': "makeWindLens(): %.2f m across the gold rim (%.2f m wing tip to wing tip, %.2f m tall with the loop); origin = the centre of the lens "
               "(pickup / key item), glass facing +z, ring loop at +y; pieces body (rim, loop, wings - still) and curls (the glass, turns slowly "
               "about z; its curls glow); no floor; no one-shots" % (rig['across'], rig['span'], rig['top'] - rig['bottom']),
        'rig': {k: rig[k] for k in ('centre', 'axis', 'across', 'rimR', 'glassR', 'depth', 'top', 'bottom', 'span', 'loop', 'spin')}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
