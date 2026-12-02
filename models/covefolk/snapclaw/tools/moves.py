# Frozen frames of every motion of the game model (headless Chrome, game lights and material), labelled -> snapclaw_moves.png
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/covefolk/snapclaw/'
CAM = {'yaw': .6, 'pitch': .32, 'dist': 4.6, 'fov': 30, 'target': [0, .62, 0]}
CAMB = {'yaw': 2.6, 'pitch': .32, 'dist': 4.6, 'fov': 30, 'target': [0, .62, 0]}
CAMF = {'yaw': 0, 'pitch': .25, 'dist': 4.6, 'fov': 30, 'target': [0, .62, 0]}
F = [('idle (out)', {'t': 0, 'still': True}, CAM), ('idle t 1.0 s', {'t': 1.0}, CAM), ('back, out', {'t': 0, 'still': True}, CAMB),
     ('TUCKED (looks like a block)', {'t': 0, 'still': True, 'tucked': True}, CAM), ('tucked, back', {'t': 0, 'still': True, 'tucked': True}, CAMB),
     ('tucked, front', {'t': 0, 'still': True, 'tucked': True}, CAMF)]
F += [('popout %.2f s' % a, {'t': 0, 'still': True, 'act': 'popout', 'at': a}, CAM) for a in (.1, .25, .4, .55, .7, .85)]
F += [('scuttle (sideways) %.2f s' % t, {'t': t, 'moving': True}, CAMF) for t in (0, .05, .1, .15, .2, .25)]
F += [('pinch %.2f s' % a, {'t': 0, 'still': True, 'act': 'pinch', 'at': a}, CAMF) for a in (.1, .2, .3, .4, .5, .65)]
F += [('hurt %.2f s' % a, {'t': 0, 'still': True, 'act': 'hurt', 'at': a}, CAM) for a in (.08, .18, .3)]
F += [('hurt + hit flash 0.6', {'t': 0, 'still': True, 'act': 'hurt', 'at': .12, 'flash': .6}, CAM), ('idle t 2.0 s', {'t': 2.0}, CAMF), ('idle t 3.1 s', {'t': 3.1}, CAMF)]
def main():
    shots = []
    for i, (lab, pose, cam) in enumerate(F):
        P = dict(pose); P.setdefault('flash', 0)
        shots.append({'make': 'makeSnapclaw', 'pose': P, 'cam': cam, 'out': ME + 'out/mv_%02d.png' % i})
    job = {'js': ['/models/covefolk/snapclaw/out/test/covefolk.js'], 'tex': ['/models/covefolk/snapclaw/out/test/covefolk.tex.json'], 'w': 360, 'h': 300, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 210, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 6; W_, H_ = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, 24 + (i // per) * H_))
    ImageDraw.Draw(S).text((8, 6), 'Snapclaw moves: idle, tucked (hiding), popout, sideways scuttle, pinch, hurt + hit flash (frozen frames of the game model)', fill=(0, 0, 0))
    S.save(ME + 'snapclaw_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
