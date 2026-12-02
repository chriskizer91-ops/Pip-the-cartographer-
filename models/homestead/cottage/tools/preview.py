# quick look: the game model from a few angles (headless Chrome, game look) -> dbg/preview.png
import json, sys, subprocess
from PIL import Image
ME = '/home/claude/work/models/homestead/cottage/'
cams = [dict(yaw=.6, pitch=.45, dist=20, fov=36, target=[0, 3.2, 0]), dict(yaw=1.57, pitch=.1, dist=20, fov=36, target=[0, 3.2, 0]),
        dict(yaw=-.7, pitch=.4, dist=20, fov=36, target=[0, 3.2, 0]), dict(yaw=3.6, pitch=.4, dist=20, fov=36, target=[0, 3.2, 0])]
if len(sys.argv) > 1: cams = [json.loads(a) for a in sys.argv[1:]]
shots = [{'make': 'makeMapCottage', 'pose': {'t': 0, 'still': True}, 'cam': c, 'out': ME + 'out/pv_%d.png' % i} for i, c in enumerate(cams)]
json.dump({'js': ['/models/homestead/cottage/out/test/homestead.js'], 'tex': ['/models/homestead/cottage/out/test/homestead.tex.json'], 'w': 700, 'h': 560, 'shots': shots}, open(ME + 'out/pv_job.json', 'w'))
r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/pv_job.json'], capture_output=True, text=True); print(r.stdout[-300:], r.stderr[-300:])
ims = [Image.open(s['out']) for s in shots]; W = Image.new('RGB', (1400, 560 * ((len(ims) + 1) // 2)))
for i, im in enumerate(ims): W.paste(im, ((i % 2) * 700, (i // 2) * 560))
W.save(ME + 'dbg/preview.png')
