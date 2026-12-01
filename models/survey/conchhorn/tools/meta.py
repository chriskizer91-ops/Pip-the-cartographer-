# meta.json for the packer: key, make, one-shots, rig (mouthpiece frame, bell, rope pivot and swing axis), counts
import json
D = '/home/claude/work/models/survey/conchhorn/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'conchhorn', 'label': 'Conch horn', 'make': 'makeConchHorn', 'acts': ['blow'],
        'note': "Pip's pink striped conch horn with a brass mouthpiece and a teal rope loop; blowing it makes the shell swell and shake.",
        'dense': bk['dense_tris'],
        'doc': "makeConchHorn(): 1.12 m pink conch horn; origin = the lip end of the brass mouthpiece (put it at Pip's mouth), horn along +z "
               "(bell and spire away from Pip), rope loop hanging below (-y); pieces horn (still) and rope (swings on a pivot between its "
               "two brass rings); no floor; one-shot blow (0.7 s swell and shake)",
        'rig': {k: rig[k] for k in ('length', 'grip', 'axis', 'bell', 'bellR', 'ropePivot', 'ropeAxis')}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
