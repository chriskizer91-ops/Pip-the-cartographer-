# report.json for the lead: triangles, dense count, outline overlap per drawing, page size, parts, floor, one-shots, what still differs
import json, os
ME = '/home/claude/work/models/covefolk/snapclaw/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json'))
tex_kb = os.path.getsize(ME + 'out/test/covefolk.tex.json') // 1024
rep = {'tris': c['tris'], 'dense': m['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['shell', 'gap (dark opening under the lip)', 'body', 'eyel', 'eyer', 'clawl', 'clawr', 'pinchl', 'pinchr'] + ['leg%s%d' % (s, k) for s in 'lr' for k in range(4)],
       'floor': None, 'acts': m['acts'], 'tucked': 'userData.setTucked(bool); pose {tucked:true}',
       'mismatches': [
           'Size: the block is 1.2 m wide as the card says, but with the drawing\'s proportions the standing crab is 1.34 m tall (card: about 1.1 m).',
           'Tucked: the block rests flat on its slanted bottom, so its top leans about 8 degrees toward the front; a small darker smudge stays low on its front.',
           'Front three-quarter view: overlap 0.86, the lowest; the drawn block is turned further than one camera can match with the other views, and the drawing keeps all feet on one line while also showing the top.',
           'The block\'s facets are simpler than the drawn ones (the block piece is 58 triangles); the drawn facet lines are painted on, so they don\'t always meet our edges.',
           'Claws are a little duller and blurrier than the drawn ones; the cream pincer fingers are thinner, straighter wedges.',
           'Legs: the right thickness now, three segments with dark joint lines, but they slant out more and their lower segments are less upright than drawn.',
           'Side view: the eye sits a little forward of the drawn spot on a longer stalk, and there is no dark shadow behind it under the lip.',
           'The block\'s top is painted from the cove kit\'s stepping block (K2), since every crab drawing sees the top almost edge-on.']}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
