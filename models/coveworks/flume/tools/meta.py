# meta.json for the packer: key, make, one-shots (none), rig (channel, length, trestles, straps, spill lip), counts from the bake
import json
D = '/home/claude/work/models/coveworks/flume/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json')); ch = rig['channel']
meta = {'key': 'flume', 'label': 'Water flume section', 'make': 'makeFlume', 'acts': [],
        'note': 'A 4 m timber trough on three trestles with iron straps; sections tile end to end, the water and the spill off the end are separate pieces.',
        'dense': bk['dense_tris'],
        'doc': 'makeFlume(opt): 4.0 m long (z, ends flush at -2 / +2 so sections tile) x %.2f m wide, %.2f m tall; pieces flume, water (setWater), spill (setSpill, +z end; opt.spill false hides it); channel { y %.2f, w %.2f, x %.2f }; no one-shots'
               % (rig['width'], rig['top'], ch['y'], ch['w'], ch['x']),
        'rig': {'channel': ch, 'len': rig['len'], 'width': rig['width'], 'top': rig['top'], 'trestles': rig['trestles'], 'straps': rig['straps'], 'spill': rig['spill']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
