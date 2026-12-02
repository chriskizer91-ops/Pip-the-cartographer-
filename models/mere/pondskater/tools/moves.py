# Frozen frames of every motion of the game model (headless Chrome, game lights and material), labelled -> pondskater_moves.png
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/mere/pondskater/'
CAM = {'yaw': .75, 'pitch': .38, 'dist': 4.2, 'fov': 30, 'target': [0, .4, 0]}
CAMS = {'yaw': 1.5708, 'pitch': .12, 'dist': 4.2, 'fov': 30, 'target': [0, .4, 0]}
F = [('idle', {'t': 0, 'still': True}, CAM), ('idle t 1.0 s', {'t': 1.0}, CAM), ('idle t 2.3 s', {'t': 2.3}, CAM)]
F += [('glide %.2f s' % t, {'t': t, 'moving': True}, CAMS) for t in (0, .2, .4, .6, .8, 1.0)]
F += [('glide %.2f s (3/4)' % t, {'t': t, 'moving': True}, CAM) for t in (.1, .7)]
F += [('bump %.2f s' % a, {'t': 0, 'still': True, 'act': 'bump', 'at': a}, CAMS) for a in (.1, .2, .35, .45, .6, .75)]
F += [('hurt %.2f s' % a, {'t': 0, 'still': True, 'act': 'hurt', 'at': a}, CAM) for a in (.08, .18, .3, .45)]
F += [('hurt + hit flash 0.6', {'t': 0, 'still': True, 'act': 'hurt', 'at': .15, 'flash': .6}, CAM)]
def main():
    shots = []
    for i, (lab, pose, cam) in enumerate(F):
        P = dict(pose); P.setdefault('flash', 0)
        shots.append({'make': 'makePondskater', 'pose': P, 'cam': cam, 'ground': 3, 'out': ME + 'out/mv_%02d.png' % i})
    job = {'js': ['/models/mere/pondskater/out/test/mere.js'], 'tex': ['/models/mere/pondskater/out/test/mere.tex.json'], 'w': 360, 'h': 270, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 6; W_, H_ = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, 24 + (i // per) * H_))
    ImageDraw.Draw(S).text((8, 6), 'Pondskater moves: idle, skate glide (rear pair then front pair push; pads stay flat on the water), bump (lunge), hurt + hit flash (frozen frames of the game model)', fill=(0, 0, 0))
    S.save(ME + 'pondskater_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
