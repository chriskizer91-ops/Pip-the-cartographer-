# report.json for Christopher / the lead: counts, outline overlap, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/survey/tripod/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'three_quarter': iou['q']}, 'tex_kb': os.path.getsize(D + 'out/test/survey.tex.json') // 1024,
       'pieces': bk['pieces'], 'per_part': bk['per_part'], 'parts': ['stand', 'yoke', 'glass'], 'pivot': meta['rig']['pivot'], 'boss': meta['rig']['boss'],
       'floor': None, 'acts': meta['acts'], 'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
