# report.json for the lead: triangles, dense count, outline overlap per drawing, page size, parts, floor, one-shots, what still differs
import json, os
ME = '/home/claude/work/models/coveworks/watermill/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json')); st = json.load(open(ME + 'out/low_stats.json'))
tex_kb = os.path.getsize(ME + 'out/test/coveworks.tex.json') // 1024
rep = {'tris': c['tris'], 'per_piece': st['per_piece'], 'dense': m['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['body', 'wheel (pivot rig.wheel, turns about x)', 'door (pivot rig.door, hinge)', 'vane (pivot rig.vane, turns about y)', 'water (separate sheets, setWater)'],
       'floor': m['rig']['floor'], 'acts': m['acts'], 'size_m': m['rig']['size'],
       'mismatches': json.load(open(ME + 'tools/mismatches.json'))}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
