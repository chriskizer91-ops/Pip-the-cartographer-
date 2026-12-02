# Frozen frames of every motion of the game model (headless Chrome, game lights and material), labelled -> cottage_moves.png
import json, sys, os, subprocess
from PIL import Image, ImageDraw
ME = '/home/claude/work/models/homestead/cottage/'
CAM = {'yaw': .5, 'pitch': .35, 'dist': 22, 'fov': 36, 'target': [0, 3.2, 0]}
CAMD = {'yaw': -.35, 'pitch': .15, 'dist': 8, 'fov': 36, 'target': [-1.6, 1.9, 2.6]}
CAMW = {'yaw': .45, 'pitch': .12, 'dist': 7, 'fov': 36, 'target': [1.6, 2.6, 2.4]}
CAMP = {'yaw': 1.2, 'pitch': .1, 'dist': 9, 'fov': 36, 'target': [4.0, 2.2, -.3]}
CAML = {'yaw': -.6, 'pitch': .1, 'dist': 5, 'fov': 36, 'target': [-4.0, 3.9, 1.0]}
F = [('idle (still), front three-quarter', {'t': 0, 'still': True}, CAM), ('idle, back', {'t': 0, 'still': True}, dict(CAM, yaw=3.5)),
     ('idle, from the left (-x) side', {'t': 0, 'still': True}, dict(CAM, yaw=-1.5))]
F += [('door open %.2f s' % a, {'t': 0, 'still': True, 'act': 'open', 'at': a}, CAMD) for a in (.15, .45, .9)]
F += [('door close %.2f s' % a, {'t': 0, 'still': True, 'act': 'close', 'at': a}, CAMD) for a in (.3, .9)]
F += [('map window glows, table inside', {'t': 0, 'still': True}, CAMW), ('lantern glows', {'t': 0, 'still': True}, CAML)]
F += [('wind: cloth, ferns sway, t %.1f s' % t, {'t': t}, CAMP) for t in (0.0, 1.3, 2.6)]
F += [('wind: thatch tufts, roof ferns, t %.1f s' % t, {'t': t}, dict(CAM, dist=14, target=[0, 5, 0], pitch=.5)) for t in (0.0, 1.5)]
def main():
    shots = [{'make': 'makeMapCottage', 'pose': pose, 'cam': cam, 'out': ME + 'out/mv_%02d.png' % i} for i, (lab, pose, cam) in enumerate(F)]
    job = {'js': ['/models/homestead/cottage/out/test/homestead.js'], 'tex': ['/models/homestead/cottage/out/test/homestead.tex.json'], 'w': 360, 'h': 300, 'shots': shots}
    json.dump(job, open(ME + 'out/moves_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/moves_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tiles = []
    for i, (lab, pose, cam) in enumerate(F):
        im = Image.open(ME + 'out/mv_%02d.png' % i).convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 250, 18), fill=(255, 255, 255)); d.text((5, 3), lab, fill=(0, 0, 0)); tiles.append(im)
    per = 4; W_, H_ = tiles[0].size; rows = (len(tiles) + per - 1) // per; S = Image.new('RGB', (W_ * per, H_ * rows + 24), (255, 255, 255))
    for i, t in enumerate(tiles): S.paste(t, ((i % per) * W_, 24 + (i // per) * H_))
    ImageDraw.Draw(S).text((8, 6), "Map cottage moves: the round door opens and closes (one-shots), the window and both lanterns glow, ferns, flowers, ivy, the cloth and the thatch tufts sway in the wind", fill=(0, 0, 0))
    S.save(ME + 'cottage_moves.png'); print('moves frames', len(tiles), 'errors', errs)
if __name__ == '__main__': main()
