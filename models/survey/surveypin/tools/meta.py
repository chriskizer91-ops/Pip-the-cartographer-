# meta.json for the packer: key, make, one-shots, rig (the pennant's pivot on the pin's axis), counts from the bake
import json
D = '/home/claude/work/models/survey/surveypin/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'surveypin', 'label': 'Survey pin', 'make': 'makeSurveyPin', 'acts': ['plant'],
        'note': 'A brass survey pin in a little cairn of stones; the red pennant flutters, and plant makes the brass glint.',
        'dense': bk['dense_tris'],
        'doc': 'makeSurveyPin(): 1.6 m brass pin in a stone cairn with grass, red pennant along +x; parts base (still, grass sways) and pennant (pivot on the pin axis, flutters); no floor; one-shot plant (brass glint)',
        'rig': {'pivot': rig['pivot'], 'height': rig['height'], 'flagLen': rig['flag_len'], 'flangeY': rig['flange_y']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
