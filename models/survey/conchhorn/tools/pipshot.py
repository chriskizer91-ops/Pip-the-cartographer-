# Proof: the conch horn with the game's own Pip (src/app.js makePip, loaded through out/piptest.js) next to the I1 lower-right picture
# -> conchhorn_pip.png.  B: the horn at Pip's mouth (origin = the mouthpiece's lip end at his mouth), tipped up as drawn, at rest;
# C: the same at the top of play('blow') (0.2 s in: swollen and shaking). Paw gaps to the drawn grips are printed.
import json, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V, pippose as P
D = V.ME; P.main(); o = json.load(open(D + 'out/pippose.json'))
CAM = {'yaw': .75, 'pitch': .08, 'dist': 17, 'fov': 10, 'target': [0, 1.33, 0]}
JS = ['/models/survey/conchhorn/out/test/survey.js', '/models/survey/conchhorn/out/piptest.js']
TX = ['/src/tex.json', '/models/survey/conchhorn/out/test/survey.tex.json']
base = dict(rot=o['rot'], pos=o['pos'], joints=o['joints'], face='happy')
shots = [('B', dict(base)), ('C', dict(base, hornPose={'t': 0, 'act': 'blow', 'at': .2}))]
job = {'js': JS, 'tex': TX, 'w': 600, 'h': 600, 'shots': [{'make': 'conchPip', 'args': [a], 'pose': {'t': 0}, 'cam': CAM, 'bg': '#e3b88c',
       'out': D + f'out/pip_{k}.png'} for k, a in shots]}
json.dump(job, open(D + 'out/pip_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/pip_job.json'], capture_output=True, text=True)
print(r.stdout.strip()[-300:]); print(r.stderr[-600:] if r.returncode else '')
art = Image.open(V.SHEET).convert('RGB').crop((1030, 468, 1500, 938)).resize((600, 600), Image.LANCZOS)
ims = [art] + [Image.open(D + f'out/pip_{k}.png').convert('RGB') for k, _ in shots]
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
S = Image.new('RGB', (1800, 700), (255, 248, 238)); d = ImageDraw.Draw(S)
g = o['gaps']
caps = ['I1 picture (art)', "Game Pip, horn at his mouth (at rest)", "Game Pip, play('blow') 0.2 s in (swelled, shaking)"]
for i, (im, c) in enumerate(zip(ims, caps)): S.paste(im, (i * 600, 95)); d.multiline_text((i * 600 + 10, 8), c, fill=(59, 32, 22), font=font)
d.text((10, 36), "Rendered with the game's Pip (makePip from src/app.js) and the packed conch horn, game lights; camera turned 43 deg like the picture.", fill=(59, 32, 22), font=font)
d.text((10, 62), f"His paws reach toward the collar and the shell's neck but stop {g['L']:.2f} m / {g['R']:.2f} m short (the game Pip's arms are short).", fill=(59, 32, 22), font=font)
S.save(D + 'conchhorn_pip.png'); print('gaps', g)
