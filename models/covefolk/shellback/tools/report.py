# report.json for Christopher / the lead: counts, outline overlap per view, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/covefolk/shellback/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json'))
tj = os.path.getsize(D + 'out/test/covefolk.tex.json') // 1024
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': iou, 'tex_kb': tj, 'pieces': bk['pieces'], 'parts': list(meta['rig']['pivots']),
       'floor': meta['rig']['floor'], 'waterline': meta['rig']['waterline'], 'acts': meta['acts'], 'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
