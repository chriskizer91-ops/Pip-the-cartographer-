# report.json for the lead: triangles per state, dense count, outline overlap per drawing, page size, parts, floor, one-shots, lean,
# waterline, what still differs
import json, os
ME = '/home/claude/work/models/mere/belfry/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json')); st = json.load(open(ME + 'out/low_stats.json'))['per_piece']
r = json.load(open(ME + 'out/rig.json'))
tex_kb = os.path.getsize(ME + 'out/test/mere.tex.json') // 1024
rep = {'tris': {'whole': st['whole'] + st['bell'] + st['wplant'], 'sunk': st['sunk'] + st['splant']}, 'per_piece': st,
       'dense': m['dense'], 'dense_per_state': r['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['whole (still body of the whole tower)', 'bell (pivot rig.bell, swings about z)', 'wplant (vines, hibiscus, grass; double-sided, sway)',
                 'sunk (still body of the sunk tower + its four boulders)', 'splant (vines, hibiscus; double-sided, sway)'],
       'floor': None, 'acts': m['acts'], 'lean_deg': m['rig']['leanDeg'], 'waterline_y': m['rig']['water'],
       'size_m': {'whole': m['rig']['whole'], 'sunk': m['rig']['sunk']},
       'mismatches': json.load(open(ME + 'tools/mismatches.json')) if os.path.exists(ME + 'tools/mismatches.json') else []}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
