# report.json for Christopher / the lead: counts, outline overlap, page size, parts, floor, one-shots (none), Snapclaw match, honest mismatches
import json, os
D = '/home/claude/work/models/coveworks/blockstack/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json'))
sc = json.load(open(D + 'out/snapcmp.json')) if os.path.exists(D + 'out/snapcmp.json') else {}
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'three_quarter': iou['q']}, 'tex_kb': os.path.getsize(D + 'out/test/coveworks.tex.json') // 1024,
       'pieces': bk['pieces'], 'parts': list(bk['pieces']), 'floor': None, 'size': meta['rig']['size'], 'blocks': meta['rig']['blocks'], 'acts': meta['acts'],
       'snapclaw_mean_colour': sc, 'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
