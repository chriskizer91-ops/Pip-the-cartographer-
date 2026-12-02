# report.json for Christopher / the lead: counts, outline overlap per drawing, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/homestead/drawbridge/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); rig = json.load(open(D + 'out/rig.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': iou, 'tex_kb': os.path.getsize(D + 'out/test/homestead.tex.json') // 1024,
       'pieces': bk['pieces'], 'links': bk['links'], 'parts': ['base', 'deck (hinge pivot)', 'chain (instanced links)'], 'hinge': rig['hinge'], 'up_deg': round(rig['up'] * 57.2958, 1),
       'size': {'width': rig['size'][0], 'tower_height': rig['size'][1], 'depth_down': rig['size'][2], 'deck': [round(rig['W'], 2), round(rig['L'], 2)]},
       'floor': rig['floor'], 'acts': meta['acts'], 'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
