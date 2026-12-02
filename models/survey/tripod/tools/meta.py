# meta.json for the packer: key, make, one-shots (none), rig (pivot at the knob, boss axis, rest direction of the spyglass), counts
import json
D = '/home/claude/work/models/survey/tripod/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'tripod', 'label': "Surveyor's tripod", 'make': 'makeSurveyTripod', 'acts': [],
        'note': "Wooden tripod with brass fittings; the brass-and-wood spyglass with its blue lens turns and tilts on the head (setAim).",
        'dense': bk['dense_tris'],
        'doc': "makeSurveyTripod(): 1.7 m tall wooden tripod (three legs, two braces, brass cap, clamps, collars and feet) with a 1.1 m spyglass; "
               "parts stand (still), yoke (brass post + pivot knob, turns with the yaw) and glass (spyglass + lens, yaw and pitch about the knob's axis); "
               "userData.setAim(yaw, pitch) in radians from the drawn pose (pitch + = objective up, limits -0.6..0.6); no floor; no one-shots",
        'rig': {'pivot': rig['pivot'], 'boss': rig['boss'], 'dir': rig['dir'], 'headTop': rig['headTop'], 'capR': rig['capR']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])
