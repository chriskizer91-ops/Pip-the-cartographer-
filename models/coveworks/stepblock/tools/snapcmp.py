# Side by side: this stepping block next to a TUCKED Snapclaw (the hiding crab, models/covefolk/snapclaw, its packed test build, read
# only), both rendered with the game's lights at the same camera and the same scale, from three angles -> stepblock_vs_snapclaw.png.
# Also prints the mean colour of each model's top and of its whole visible body in the drawn view (simple numbers for the match).
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/stepblock/'; SC = '/models/covefolk/snapclaw/out/test/'
A = [('drawn view (front 3/4)', .74, .3), ('back 3/4', 3.9, .3), ('from above', .5, 1.1)]
M = [('stepping block (this model)', 'makeStepBlock', {'t': 0, 'still': True}), ('Snapclaw tucked in', 'makeSnapclaw', {'t': 0, 'still': True, 'tucked': True})]
job = {'js': ['/models/coveworks/stepblock/out/test/coveworks.js', SC + 'covefolk.js'],
       'tex': ['/models/coveworks/stepblock/out/test/coveworks.tex.json', SC + 'covefolk.tex.json'], 'w': 380, 'h': 300, 'shots': []}
for i, (an, yaw, pitch) in enumerate(A):
    for j, (mn, mk, pose) in enumerate(M):
        job['shots'].append({'make': mk, 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 3.4, 'fov': 32, 'target': [0, .3, 0]},
                             'bg': '#e3b88c', 'ground': 1.0, 'mask': True, 'out': D + f'out/sc_{i}_{j}.png'})
json.dump(job, open(D + 'out/snapcmp_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/snapcmp_job.json'], capture_output=True, text=True)
lines = [json.loads(l) for l in r.stdout.split('\n') if l.startswith('{')]
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
for l in lines[:2]: print(l['out'].split('/')[-1], 'box', np.round(l['box'], 2).tolist(), 'tris', l['tris'])
ims = {(i, j): Image.open(D + f'out/sc_{i}_{j}.png').convert('RGB') for i in range(len(A)) for j in range(len(M))}
w, h = ims[0, 0].size
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
except Exception: font = ImageFont.load_default()
S = Image.new('RGB', (2 * w, len(A) * (h + 26) + 30), (255, 248, 238)); d = ImageDraw.Draw(S)
d.text((8, 6), 'left: block (this model), right: Snapclaw tucked; same camera + scale', fill=(59, 32, 22), font=font)
stats = {}
for i, (an, _, _) in enumerate(A):
    for j in range(len(M)):
        S.paste(ims[i, j], (j * w, 30 + i * (h + 26) + 26))
        a = np.asarray(ims[i, j]).astype(int); m = np.asarray(Image.open(D + f'out/sc_{i}_{j}_m.png').convert('RGB')).astype(int)
        body = ~((m[..., 1] > 200) & (m[..., 0] < 90) & (m[..., 2] < 90)); stats[an, j] = a[body].mean(0).round().astype(int).tolist()
    d.text((8, 30 + i * (h + 26) + 4), an + ': mean colour block %s, Snapclaw %s' % (stats[an, 0], stats[an, 1]), fill=(59, 32, 22), font=font)
S.save(D + 'stepblock_vs_snapclaw.png'); json.dump({k[0] + '|' + M[k[1]][0]: v for k, v in stats.items()}, open(D + 'out/snapcmp.json', 'w'), indent=1)
print(S.size, stats)
