# report.json for Christopher / the lead: counts, outline overlap per drawing, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/coveworks/clam/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'shut': iou['closed'], 'open': iou['open']}, 'tex_kb': os.path.getsize(D + 'out/test/coveworks.tex.json') // 1024,
       'pieces': bk['pieces'], 'parts': ['body', 'lid', 'pearl'], 'hinge': meta['rig']['hinge'], 'floor': None, 'acts': meta['acts'],
       'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
