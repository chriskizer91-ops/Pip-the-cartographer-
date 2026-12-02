# report.json for Christopher / the lead: counts, outline overlap per view, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/survey/conchhorn/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); pp = json.load(open(D + 'out/pippose.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'three_quarter': iou['q'], 'side': iou['s'], 'end': iou['e']},
       'tex_kb': os.path.getsize(D + 'out/test/survey.tex.json') // 1024, 'pieces': bk['pieces'], 'per_part': bk['per_part'],
       'parts': ['horn', 'rope'], 'grip': [0, 0, 0], 'grip_note': "origin = the lip end of the brass mouthpiece (put it at Pip's mouth), horn along +z",
       'length_m': meta['rig']['length'], 'floor': None, 'acts': meta['acts'],
       'pip_proof': {'method': 'game Pip (makePip from src/app.js) loaded in the test stage, horn on his head joint at the mouth',
                     'paw_gaps_m': {k: round(v, 2) for k, v in pp['gaps'].items()}},
       'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
