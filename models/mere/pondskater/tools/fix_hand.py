# Hand corrections after fit.py (out/fit.json -> out/fit_hand.json): both crest spikes stand up from the head as the side drawing
# shows (the outline fit hid the second one inside the head), and the eyes sit as far out as the front drawing shows them (the fit
# pulled them in toward the top-down drawing, where the head covers their inner half); the belly is kept under the abdomen.
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import fit, views as V
J = json.load(open(V.ME + 'out/fit.json')); q = J['q']; C = J['cams']
q.update(c1z=.47, c1y=.875, c2z=.36, c2y=.84, cw=.035, ex=.15, er=.125)
q['pdh'] = .085      # the pads are low discs (three-quarter drawing: 22 px tall, 95 px wide; side drawing 0.09 m with its shadow line)
# the cream belly stays under the abdomen: the fit stretched it forward under the head, where it showed beside the narrow neck from
# above (the top-down drawing shows no belly); its rear end is kept, its front is pulled back to the abdomen's front
rear = q['bez'] - q['berz']; front = q['af'] + .03; q['berz'] = (front - rear) / 2; q['bez'] = (front + rear) / 2; q['bex'] = min(q['bex'], .24)
J['q'] = q; J['iou'] = fit.ious(q, C); json.dump(J, open(V.ME + 'out/fit_hand.json', 'w'), indent=1)
fit.overlay(q, C, V.ME + 'dbg/fit_hand.png'); print('hand-corrected fit', {k: round(v, 3) for k, v in J['iou'].items()})
