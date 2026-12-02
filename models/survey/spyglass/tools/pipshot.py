# Proof: the spyglass with the game's own Pip (src/app.js makePip, loaded through out/piptest.js) next to the I1 picture -> spyglass_pip.png
#  B: the glass placed as the I1 picture has it (eyepiece at Pip's eye, along his gaze), carried by the paw (handL) with the arm
#     raised as far toward it as the game arm goes - the gap between the paw and the drawn grip is printed;
#  C: the glass gripped in the paw at its grip origin (the way the game would hold it), held up at Pip's side.
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V, pippose as P
D = V.ME; P.main(); o = json.load(open(D + 'out/pippose.json'))
JC = {'armL': [-1.2, 0, -0.9], 'elbowL': [-0.9, 0, 0], 'handL': [0, 0, 0]}; rotC, pawC, eyeC = P.side_hold(JC, [-0.55, 0.05, 0.85])
CAM = {'yaw': o['yaw'], 'pitch': .08, 'dist': 17, 'fov': 10, 'target': [0, 1.33, 0]}
JS = ['/models/survey/spyglass/out/test/survey.js', '/models/survey/spyglass/out/piptest.js']
TX = ['/src/tex.json', '/models/survey/spyglass/out/test/survey.tex.json']
shots = [('B', dict(rot=o['rot'], pos=o['pos_art'], joints=o['joints'], face='happy')), ('C', dict(rot=rotC, joints=JC, face='happy'))]
job = {'js': JS, 'tex': TX, 'w': 600, 'h': 600, 'shots': [{'make': 'spyglassPip', 'args': [a], 'pose': {'t': 0}, 'cam': CAM, 'bg': '#e3b88c',
       'out': D + f'out/pip_{k}.png'} for k, a in shots]}
json.dump(job, open(D + 'out/pip_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/pip_job.json'], capture_output=True, text=True)
print(r.stdout.strip()[-400:]); print(r.stderr[-600:] if r.returncode else '')
art = Image.open(V.SHEET).convert('RGB').crop((1030, 10, 1500, 470)).resize((600, 587), Image.LANCZOS)
ims = [art] + [Image.open(D + f'out/pip_{k}.png').convert('RGB') for k, _ in shots]
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
S = Image.new('RGB', (1800, 690), (255, 248, 238)); d = ImageDraw.Draw(S)
caps = ['I1 picture (art)', f"Game Pip, glass placed as in the art (eyepiece at\nhis eye); paw {o['gap']:.2f} m short of the grip (mostly depth)",
        "Game Pip, glass gripped in his paw at the grip\norigin (his arm is too short to reach his eye)"]
for i, (im, c) in enumerate(zip(ims, caps)): S.paste(im, (i * 600, 95)); d.multiline_text((i * 600 + 10, 8), c, fill=(59, 32, 22), font=font)
d.text((10, 60), "Rendered with the game's Pip (makePip from src/app.js) and the packed spyglass, game lights; camera turned 26 deg like the picture.", fill=(59, 32, 22), font=font)
S.save(D + 'spyglass_pip.png'); print('paw C', np.round(pawC, 3), 'eyepiece C', np.round(eyeC, 3))
