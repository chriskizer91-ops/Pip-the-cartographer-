# where each dense vertex's colour came from (debug): red = the drawing, yellow = deck mirror, green = underside mirror, blue = own opposite face,
# cyan = nearest painted, magenta = drawn patch tiled
import sys; sys.path.insert(0, '/home/claude/work/models/coveworks/archbridge/tools')
import numpy as np, paint as Pn, cv2
d = np.load(Pn.ME + 'out/dense_painted.npz'); names = sorted({k.rsplit('_', 1)[0] for k in d.files})
pal = np.array([(255, 60, 60), (240, 220, 0), (60, 200, 60), (60, 60, 255), (0, 220, 220), (0, 0, 0), (255, 0, 255), (0, 0, 0), (0, 0, 0), (128, 128, 128)], np.uint8)
G = {n: dict(v=d[n + '_v'], col=pal[d[n + '_src']], piece='') for n in names}
Pn.views_img(G, Pn.ME + 'dbg/src_view.png'); 
for g in G.values(): g['col'] = g['col']
Pn.other_views(G, Pn.ME + 'dbg/src_other.png')
