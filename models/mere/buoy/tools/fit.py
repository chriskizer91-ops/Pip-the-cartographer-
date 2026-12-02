# Bell buoy fit: the shapes were placed by hand from pixel measurements of the drawing (row-by-row outline widths, ring, posts,
# brackets, bell rings, clapper) with the K4 sheet's camera pitch (19.5 deg, the same as the finished mooring post on this sheet).
# The drawn ring is a near-perfect circle and the brackets sit level, so the frame faces the camera: yaw about 2 deg with the
# frame in the model's x-y plane. Outline overlap of this hand fit is already about 0.94, so no optimiser is run (lean small prop).
# Output: out/fit.json, dbg/fit.png, dbg/views3d.png
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay, views3d
rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; P = dict(S.P0)
p = S.build(P); m = raster(p.values(), V.make_proj(S.cam_of(P))); sc = iou(m, ref)
d = S.tojson(P); d['iou'] = sc; os.makedirs(V.ME + 'out', exist_ok=True); json.dump(d, open(V.ME + 'out/fit.json', 'w'), indent=1)
cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR)); views3d(p)
print('IoU all %.4f' % sc, 'yaw %.1f pitch %.1f s %.1f' % (np.degrees(P['th']), np.degrees(P['ph']), P['s']))
