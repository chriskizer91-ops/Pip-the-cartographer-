# report.json for Christopher / the lead: counts, outline overlap per view, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/survey/spyglass/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); pp = json.load(open(D + 'out/pippose.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'three_quarter': iou['q'], 'side': iou['s'], 'end': iou['e']},
       'tex_kb': os.path.getsize(D + 'out/test/survey.tex.json') // 1024, 'pieces': bk['pieces'], 'per_part': bk['per_part'],
       'parts': ['body', 'draw1', 'draw2'], 'grip': [0, 0, 0], 'length_closed_m': meta['rig']['length'],
       'length_open_m': round(meta['rig']['length'] + meta['rig']['ext1'] + meta['rig']['ext2'], 3), 'floor': None, 'acts': meta['acts'],
       'pip_proof': {'method': 'game Pip (makePip from src/app.js) loaded in the test stage', 'paw_gap_m': round(pp['gap'], 2)},
       'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
