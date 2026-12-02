# Frozen frames of every motion of the game model (headless Chrome, game lights and material), labelled -> belfry_moves.png
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/mere/belfry/'
W_ = {'state': 'whole'}; S_ = {'state': 'sunk'}
CAM = {'yaw': .55, 'pitch': .22, 'dist': 30, 'fov': 36, 'target': [0, 6.0, 0]}
CAMB = {'yaw': .3, 'pitch': .05, 'dist': 9, 'fov': 36, 'target': [0, 7.6, 0]}
CAMS_ = {'yaw': .55, 'pitch': .25, 'dist': 26, 'fov': 36, 'target': [0, 4.5, 0]}
F = [('whole, front three-quarter (still)', W_, {'t': 0, 'still': True}, CAM), ('whole, back three-quarter', W_, {'t': 0, 'still': True}, dict(CAM, yaw=3.6)),
     ('whole, from the left (-x)', W_, {'t': 0, 'still': True}, dict(CAM, yaw=-1.4)),
     ('sunk, front three-quarter', S_, {'t': 0, 'still': True}, CAMS_), ('sunk, back three-quarter', S_, {'t': 0, 'still': True}, dict(CAMS_, yaw=3.5)),
     ('sunk, from above (broken top)', S_, {'t': 0, 'still': True}, dict(CAMS_, pitch=.9, yaw=.3))]
F += [('ring %.2f s' % a, W_, {'t': 0, 'still': True, 'act': 'ring', 'at': a}, CAMB) for a in (.3, .65, 1.0, 2.2)]
F += [('wind: bell stirs, vines sway, t %.1f s' % t, W_, {'t': t}, dict(CAM, dist=16, target=[1.2, 5.5, 1.0])) for t in (0.0, 1.4)]
F += [('wind: sunk vines sway, t %.1f s' % t, S_, {'t': t}, dict(CAMS_, dist=14, target=[1.5, 5.0, 0.5])) for t in (0.0, 1.4)]
def main():
    shots = [{'make': 'makeSunkenBelfry', 'args': [a], 'pose': pose, 'cam': cam, 'out': ME + 'out/mv_%02d.png' % i} for i, (lab, a, pose, cam) in enumerate(F)]
    job = {'js': ['/models/mere/belfry/out/test/mere.js'], 'tex': ['/models/mere/belfry/out/test/mere.tex.json'], 'w': 360, 'h': 400, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, a, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 250, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 4; W, H = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W * per, H * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W, 24 + (i // per) * H))
    ImageDraw.Draw(S).text((8, 6), "Sunken belfry moves: the whole tower's bell swings when rung (one-shot 'ring') and stirs in the wind, the window glows, vines, flower and grass sway; the sunk tower (no water: the level adds the lake)", fill=(0, 0, 0))
    S.save(ME + 'belfry_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
