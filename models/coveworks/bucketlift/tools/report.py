# report.json for Christopher / the lead: counts, outline overlap, page size, parts, floor, moves, honest mismatches
import json, os
D = '/home/claude/work/models/coveworks/bucketlift/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); R = meta['rig']
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'three_quarter': iou['q']}, 'tex_kb': os.path.getsize(D + 'out/test/coveworks.tex.json') // 1024,
       'pieces': bk['pieces'], 'per_part': bk['per_part'], 'parts': ['base', 'post', 'head', 'pulley', 'rope', 'cage'],
       'axle': R['axle'], 'maxLift': R['maxLift'], 'minTop': R['minTop'], 'drawnLift': R['drawnLift'],
       'floor': dict(R['floor'], part='cage'), 'acts': meta['acts'], 'moves': ['setLift(h)', 'setTop(y)'], 'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
