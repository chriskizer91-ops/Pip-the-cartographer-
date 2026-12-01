# report.json for Christopher / the lead: counts, outline overlap per view, page size, parts, floor, one-shots, honest mismatches
import json, os
D = '/home/claude/work/models/survey/quill/'
bk = json.load(open(D + 'out/bake.json')); iou = json.load(open(D + 'out/cmp_iou.json')); meta = json.load(open(D + 'meta.json')); sh = json.load(open(D + 'out/shape.json'))
fit = json.load(open(D + 'out/fit.json'))
rep = {'tris': bk['game_tris'], 'dense': bk['dense_tris'], 'iou': {'front': iou['f'], 'edge': iou['e'], 'back': iou['b']},
       'tex_kb': os.path.getsize(D + 'out/test/survey.tex.json') // 1024, 'pieces': bk['pieces'], 'per_part': bk['per_part'],
       'parts': ['body', 'drop'], 'origin': 'the grip: centre of the teal collar band', 'length_m': round(meta['rig']['tip_y'] - meta['rig']['nib_y'], 3),
       'pulse_rad_per_s': meta['rig']['pulse'], 'feather_depth_from_edge_view': {k: sh[k] for k in ('T', 'BEND', 'CURL_L', 'CURL_R')},
       'fitted_turn_deg': {k: round(fit[k]['cam']['a'] * 57.2958, 1) for k in fit}, 'floor': None, 'acts': meta['acts'],
       'mismatches': json.load(open(D + 'tools/mismatches.json'))}
json.dump(rep, open(D + 'report.json', 'w'), indent=1); print('report', rep['tris'], rep['iou'], rep['tex_kb'], 'KB')
