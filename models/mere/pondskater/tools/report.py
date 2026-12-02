# report.json for the lead: triangles, dense count, outline overlap per drawing, page size, parts, floor, one-shots, what still differs
import json, os
ME = '/home/claude/work/models/mere/pondskater/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json'))
tex_kb = os.path.getsize(ME + 'out/test/mere.tex.json') // 1024
rep = {'tris': c['tris'], 'dense': m['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['body', 'eyel', 'eyer'] + [p + n for n in ('fl', 'fr', 'rl', 'rr') for p in ('thigh', 'shin', 'pad')],
       'floor': None, 'acts': m['acts'], 'walk': 'moving = true: skate glide (feet stay on y = 0, legs solved each frame)',
       'mismatches': [
           'The four drawings do not agree on where the legs are. The top-down drawing (the clearest) puts all four feet the same '
           'distance out from the body; the front drawing spreads the rear feet half as wide again as the front feet, and the '
           'three-quarter drawing draws its rear-left foot nearer the viewer than its front-left foot while its face is turned toward the '
           'viewer. I followed the top-down drawing for the feet and the side drawing for the heights and knees, so the front (0.58) and '
           'three-quarter (0.57) outlines score low: the body, head and eyes line up there, the legs do not.',
           'Size: 1.5 m across the feet (left to right, pad edges), as the card asks; with the drawing\'s proportions that makes it 1.85 m '
           'from the front pads to the rear pads and 0.9 m tall.',
           'Every drawing draws the pupils looking straight at its own camera. The model\'s pupils look out and forward (between the front '
           'and side drawings), so from straight in front they sit a little toward the outside of each eye. Both eyes are painted from the '
           'three-quarter drawing\'s near eye (the only one the head does not partly cover); the right eye is its mirror image.',
           'The side drawing shows the far rear leg in a different place from the near one (a walking pose); the model is symmetric, so '
           'that far leg hides behind the near one.',
           'The body has fewer facets than the drawn one (body piece 145 triangles); the drawn facet edges and the lime stripes are painted on, '
           'so they do not always meet the model\'s edges. The head is a little smaller and its crest spikes thinner than in the '
           'three-quarter drawing.',
           'Legs: as thick as drawn (6-sided, about 6 cm across) with one clear knee each; each leg facet is one clean teal with a little '
           'grain, not the drawn light and dark sides.',
           'Pads: shaped and coloured as drawn (teal band, lime-green bevel, teal dome), every pad painted from the same drawn pad, ring by '
           'ring; their lit side is not lighter the way the drawn ones are.',
           'The cream belly was traced by hand in the drawings (it is nearly the background colour), and pulled back under the abdomen so '
           'it does not show from above; its brown lower facets are the drawing\'s own shading.']}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps({k: rep[k] for k in ('tris', 'dense', 'iou', 'tex_kb')}))
