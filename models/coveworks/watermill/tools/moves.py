# Frozen frames of every motion of the game model (headless Chrome, game lights and material), labelled -> watermill_moves.png
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/coveworks/watermill/'
CAM = {'yaw': .6, 'pitch': .4, 'dist': 26, 'fov': 36, 'target': [0, 4, 0]}
CAMW = {'yaw': 1.45, 'pitch': .15, 'dist': 15, 'fov': 36, 'target': [4.4, 2.6, -2]}
CAMD = {'yaw': .35, 'pitch': .2, 'dist': 10, 'fov': 36, 'target': [-2.4, 2.6, 3.4]}
CAMV = {'yaw': .7, 'pitch': .45, 'dist': 9, 'fov': 36, 'target': [-.4, 8.8, .8]}
F = [('idle (still)', {'t': 0, 'still': True}, CAM), ('idle, back', {'t': 0, 'still': True}, dict(CAM, yaw=3.6)),
     ('water hidden (setWater false)', {'t': 0, 'still': True, 'water': False}, CAM)]
F += [('wheel turning, t %.1f s' % t, {'t': t}, CAMW) for t in (0, .6, 1.2, 1.8)]
F += [('door open %.2f s' % a, {'t': 0, 'still': True, 'act': 'open', 'at': a}, CAMD) for a in (.15, .45, .9)]
F += [('door close %.2f s' % a, {'t': 0, 'still': True, 'act': 'close', 'at': a}, CAMD) for a in (.3, .9)]
F += [('vane wanders, t %d s' % t, {'t': t}, CAMV) for t in (0, 6, 14)]
F += [('balcony floor (Pip stands here)', {'t': 0, 'still': True}, dict(CAMV, pitch=.9, dist=8))]
def main():
    shots = [{'make': 'makeWatermill', 'pose': pose, 'cam': cam, 'out': ME + 'out/mv_%02d.png' % i} for i, (lab, pose, cam) in enumerate(F)]
    job = {'js': ['/models/coveworks/watermill/out/test/coveworks.js'], 'tex': ['/models/coveworks/watermill/out/test/coveworks.tex.json'], 'w': 360, 'h': 300, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 230, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 4; W_, H_ = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, 24 + (i // per) * H_))
    ImageDraw.Draw(S).text((8, 6), 'Watermill moves: the wheel turns, the door opens and closes (one-shots), the rooster vane wanders, the water can be hidden; the ridge balcony is Pip\'s floor', fill=(0, 0, 0))
    S.save(ME + 'watermill_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
