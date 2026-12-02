# Frozen frames of the game model (headless Chrome, game lights and material), labelled -> archbridge_moves.png
# The bridge has no moving parts: the frames show it from all round, the grass swaying, and the walking surface (floor profile) Pip uses.
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/coveworks/archbridge/'
CAM = {'yaw': 1.14, 'pitch': .3, 'dist': 17, 'fov': 36, 'target': [0, 1.4, 0]}
CAMG = {'yaw': 1.0, 'pitch': .25, 'dist': 6, 'fov': 36, 'target': [.3, .5, 3.6]}
F = [('as drawn (front, from the steps end)', {'t': 0, 'still': True}, CAM), ('back', {'t': 0, 'still': True}, dict(CAM, yaw=1.14 + 3.14)),
     ('other end (pillar side)', {'t': 0, 'still': True}, dict(CAM, yaw=-.6)), ('from above: the deck Pip walks on', {'t': 0, 'still': True}, dict(CAM, pitch=1.2, dist=15)),
     ('under the arch', {'t': 0, 'still': True}, dict(CAM, yaw=1.57, pitch=-.08, dist=12, target=[0, 1.2, 0]))]
F += [('grass sway t %.1f s' % t, {'t': t}, CAMG) for t in (0, .9, 1.8)]
def main():
    shots = [{'make': 'makeArchBridge', 'pose': pose, 'cam': cam, 'out': ME + 'out/mv_%02d.png' % i} for i, (lab, pose, cam) in enumerate(F)]
    job = {'js': ['/models/coveworks/archbridge/out/test/coveworks.js'], 'tex': ['/models/coveworks/archbridge/out/test/coveworks.tex.json'], 'w': 400, 'h': 300, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 250, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 4; W_, H_ = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, 24 + (i // per) * H_))
    ImageDraw.Draw(S).text((8, 6), 'Stone arch footbridge: no moving parts, the grass sways in the wind; Pip walks on the deck (floor profile along the span)', fill=(0, 0, 0))
    S.save(ME + 'archbridge_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
