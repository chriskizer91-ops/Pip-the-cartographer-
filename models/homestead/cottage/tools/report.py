# report.json for the lead: triangles, dense count, outline overlap per drawing, page size, parts, floor, one-shots, what still differs
import json, os
ME = '/home/claude/work/models/homestead/cottage/'
c = json.load(open(ME + 'out/cmp.json')); m = json.load(open(ME + 'meta.json')); st = json.load(open(ME + 'out/low_stats.json'))
tex_kb = os.path.getsize(ME + 'out/test/homestead.tex.json') // 1024
rep = {'tris': c['tris'], 'per_piece': st['per_piece'], 'dense': m['dense'], 'iou': c['iou'], 'tex_kb': tex_kb,
       'parts': ['body (walls, thatch, chimney, arches, room + map table, lanterns, rack, post, rope, rocks)', 'door (pivot rig.door, hinge on its left edge, opens outward)',
                 'glass (additive window pane)', 'plants (double-sided, wind sway: ferns, flowers, ivy, cloth)'],
       'floor': None, 'acts': m['acts'], 'size_m': m['rig']['size'],
       'mismatches': json.load(open(ME + 'tools/mismatches.json'))}
json.dump(rep, open(ME + 'report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
