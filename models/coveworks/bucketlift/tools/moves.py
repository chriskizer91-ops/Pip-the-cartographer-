# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> bucketlift_moves.png: the model from four sides at rest
# (cage on the ground), setLift at the drawn height and at the top of its travel, and setTop raised 3 m with the cage on the ground,
# half way and at the top (the post and rope stretch, the pulley turns as the cage rises)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/bucketlift/'
rig = json.load(open(D + 'out/rig.json')); A = rig['axle'][1]; M = rig['maxLift']
near = dict(dist=17, target=[0, 2.8, 0]); far = dict(dist=22, target=[0, 4.2, 0])
F = [('front 3/4, cage on the ground', dict(t=0, still=True), -.8, near), ('back 3/4', dict(t=0, still=True), 2.35, near),
     ('left side (-x)', dict(t=0, still=True), -1.57, near), ('right side (+x)', dict(t=0, still=True), 1.57, near),
     ('setLift(%.2f) as drawn' % rig['drawnLift'], dict(t=0, still=True, lift=rig['drawnLift']), -.8, near),
     ('setLift(%.2f) top of travel' % M, dict(t=0, still=True, lift=M), -.8, near),
     ('setTop(%.1f): post +3 m, lift 0' % (A + 3), dict(t=0, still=True, top=A + 3, lift=0), -.8, far),
     ('setTop(%.1f), setLift(1.7)' % (A + 3), dict(t=0, still=True, top=A + 3, lift=1.7), -.8, far),
     ('setTop(%.1f), setLift(%.2f) top' % (A + 3, M + 3), dict(t=0, still=True, top=A + 3, lift=M + 3), -.8, far),
     ('same, from behind', dict(t=0, still=True, top=A + 3, lift=M + 3), 2.35, far)]
job = {'js': ['/models/coveworks/bucketlift/out/test/coveworks.js'], 'tex': ['/models/coveworks/bucketlift/out/test/coveworks.tex.json'], 'w': 400, 'h': 400, 'shots': []}
for i, (nm, pose, yaw, c) in enumerate(F):
    job['shots'].append({'make': 'makeBucketLift', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .2, 'dist': c['dist'], 'fov': 30, 'target': c['target']}, 'bg': '#e3b88c',
                         'ground': 4.0, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 5; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw, c), im) in enumerate(zip(F, ims)):
    r_, cc = divmod(i, cols); S.paste(im, (cc * w, r_ * (h + 28) + 28)); d.text((cc * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'bucketlift_moves.png'); print(S.size)
