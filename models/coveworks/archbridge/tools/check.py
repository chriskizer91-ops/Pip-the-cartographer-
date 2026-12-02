# quick look: edges over the drawing + shaded model, outline overlap with the grass
import sys; sys.path.insert(0, '/home/claude/work/models/coveworks/archbridge/tools')
import model, edges, fit, views as V, numpy as np
parts, off, sw = model.all_parts(build_frame=True); q, cam = model.params()
edges.edges_img(parts, cam, V.ME + 'dbg/edges.png')
fit.overlay(parts, V.make_proj(cam), V.ME + 'dbg/fit_all.png')
ref, care = fit.ref_masks(); m = fit.raster(parts, V.make_proj(cam), V.REG, skip=())
print('IoU with grass %.4f' % fit.iou(m, ref, np.ones_like(care)), 'tris', sum(len(p[4]) for p in parts), 'grass', len(parts[-1][4]))
