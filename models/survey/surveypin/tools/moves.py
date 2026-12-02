# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> surveypin_moves.png: the model from four sides, the idle
# swing at four moments, and the blow one-shot at six moments (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/surveypin/'
F = [('front 3/4', dict(t=0, still=True), .55), ('back 3/4', dict(t=0, still=True), 3.7), ('left side', dict(t=0, still=True), -1.57), ('right side', dict(t=0, still=True), 1.57),
     ('flutter 0.0 s', dict(t=0.0), .5), ('flutter 0.4 s', dict(t=0.4), .5), ('flutter 0.8 s', dict(t=0.8), .5), ('flutter 1.2 s', dict(t=1.2), .5),
     ('plant 0.0 s', dict(t=0, act='plant', at=0), .5), ('plant 0.12 s', dict(t=0, act='plant', at=.12), .5), ('plant 0.25 s', dict(t=0, act='plant', at=.25), .5),
     ('plant 0.45 s', dict(t=0, act='plant', at=.45), .5), ('plant 0.7 s', dict(t=0, act='plant', at=.7), .5), ('plant 1.0 s', dict(t=0, act='plant', at=1.0), .5)]
job = {'js': ['/models/survey/surveypin/out/test/survey.js'], 'tex': ['/models/survey/surveypin/out/test/survey.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeSurveyPin', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .25, 'dist': 3.6, 'fov': 30, 'target': [.3, .8, 0]}, 'bg': '#e3b88c',
                         'ground': .9, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 7; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'surveypin_moves.png'); print(S.size)
