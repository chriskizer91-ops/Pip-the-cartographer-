# meta.json for the packer: key, make, one-shots, rig (grip frame sizes and the two draw-tube travels), counts
import json
D = '/home/claude/work/models/survey/spyglass/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'spyglass', 'label': "Surveyor's spyglass", 'make': 'makeSpyglass', 'acts': ['extend', 'retract'],
        'note': "Pip's brass spyglass with a blue lens, teal stitched wrap and a star on the eyepiece; the draw tubes slide out and back.",
        'dense': bk['dense_tris'],
        'doc': "makeSpyglass(): 0.80 m brass spyglass (1.07 m extended); origin = the grip in the middle of the teal wrap (hold it in Pip's "
               "paw like the Clover Blade), tube along y with the lens at +y and the eyepiece at -y, X stitches toward +z; pieces body (still), "
               "draw1 and draw2 (slide along -y); no floor; one-shots extend, retract",
        'rig': {k: rig[k] for k in ('length', 'grip', 'axis', 'objective_y', 'eyepiece_y', 'ext1', 'ext2', 'rimR', 'wrapR')}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
