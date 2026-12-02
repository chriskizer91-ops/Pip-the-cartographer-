# Write meta.json (what the packer reads) from out/rig.json and the dense sculpt's triangle count.
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; r = json.load(open(ME + 'out/rig.json'))
dense = r['dense']; z = np.load(ME + 'out/game.npz'); R = lambda a: [round(float(x), 4) for x in a]
box = {}
for st, pcs in (('whole', ('whole', 'bell', 'wplant')), ('sunk', ('sunk', 'splant'))):
    allp = np.concatenate([z['pos_' + n] for n in pcs]); box[st] = (allp.min(0), allp.max(0))
lw = r['lean']
rig = {'bell': R(r['bell']), 'water': round(r['water'], 3), 'lift': round(r['lift'], 3),
       'leanDeg': {'sideways': round(float(np.degrees(lw['az'])), 1), 'back': round(float(np.degrees(lw['ax'])), 1), 'turn': round(float(np.degrees(lw['tw'])), 1),
                   'total': round(float(np.degrees(np.arccos(np.array(r['M'])[1, 1]))), 1)},
       'whole': {'lo': R(box['whole'][0]), 'hi': R(box['whole'][1])}, 'sunk': {'lo': R(box['sunk'][0]), 'hi': R(box['sunk'][1])}}
meta = {'key': 'belfry', 'label': 'The sunken belfry', 'make': 'makeSunkenBelfry', 'acts': ['ring'],
        'note': "Your H3 belfry in two states: makeSunkenBelfry({state:'whole'}) with its swinging bell and glowing round window, and {state:'sunk'}, the broken tower leaning in the lake.",
        'dense': int(dense['whole'] + dense['sunk']),
        'doc': "makeSunkenBelfry({ state: 'whole' | 'sunk' }): whole 12 m tall, base 4.6 x 3.5 m (pieces whole, bell on pivot rig.bell, wplant; one-shot ring; window glows); sunk: broken top, leaning %.0f deg, lowest corner at y = 0, lake surface at y = rig.water = %.2f m (pieces sunk, splant); no floor" % (rig['leanDeg']['total'], r['water']),
        'rig': rig}
json.dump(meta, open(ME + 'meta.json', 'w'), indent=1); print('meta.json written, dense', dense, rig)
