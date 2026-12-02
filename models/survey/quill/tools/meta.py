# meta.json for the packer: key, make, one-shots (none), rig (sizes in the grip frame, drop pivot, pulse speed), counts
import json
D = '/home/claude/work/models/survey/quill/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'quill', 'label': 'Inkwell Quill', 'make': 'makeInkwellQuill', 'acts': [],
        'note': 'A cream crystal-cut feather quill with a gold-and-teal collar; the gold nib\'s point and the little drop under it glow with a slow pulse.',
        'dense': bk['dense_tris'],
        'doc': "makeInkwellQuill(): %.2f m long (nib point to feather tip); origin = the grip in the middle of the teal collar band (hold it in "
               "Pip's paw like the Clover Blade), quill along +y (feather up, nib point at y = %.3f), drawn face and gem toward +z; pieces body "
               "(feather, collar, nib - still) and drop (pivot at its top, swells with the pulse); nib point and drop glow, pulsing slowly; "
               "no floor; no one-shots" % (rig['tip_y'] - rig['nib_y'], rig['nib_y']),
        'rig': {k: rig[k] for k in ('grip', 'axis', 'length', 'tip_y', 'nib_y', 'nib_tip', 'drop', 'drop_h', 'collarR', 'pulse')}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
