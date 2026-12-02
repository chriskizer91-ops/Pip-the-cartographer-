# report.json for the lead: triangles, dense count, outline overlap, page size, parts, floor, one-shots, what still differs
import json, os
ME = '/home/claude/work/models/coveworks/archbridge/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json')); st = json.load(open(ME + 'out/low_stats.json'))
tex_kb = os.path.getsize(ME + 'out/test/coveworks.tex.json') // 1024
rep = {'tris': c['tris'], 'per_piece': st['per_piece'], 'dense': m['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['body (stone and timber, still)', 'grass (sways: per-vertex weight, material sway .05 m)'],
       'floor': m['rig']['floor'], 'acts': m['acts'], 'size_m': m['rig']['size'],
       'mismatches': json.load(open(ME + 'tools/mismatches.json'))}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
