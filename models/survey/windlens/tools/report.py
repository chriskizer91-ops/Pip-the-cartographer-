# report.json for Christopher / the lead: counts, outline overlap per view, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/survey/windlens/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); sh = json.load(open(D + 'out/shape.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'front': iou['f'], 'edge': iou['e'], 'front_three_quarter': iou['q']},
       'tex_kb': os.path.getsize(D + 'out/test/survey.tex.json') // 1024, 'pieces': bk['pieces'], 'per_part': bk['per_part'],
       'parts': ['body', 'curls'], 'origin': 'centre of the lens', 'across_m': meta['rig']['across'], 'span_m': meta['rig']['span'],
       'height_m': round(meta['rig']['top'] - meta['rig']['bottom'], 3), 'spin_rad_per_s': meta['rig']['spin'],
       'shape_from_edge_view': {'rim_depth_m': meta['rig']['depth'], 'wing_sweep_deg': sh['SWEEP']}, 'floor': None, 'acts': meta['acts'],
       'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
