# Find the drawn thorns and leaves in every view (2D): connected blobs of the thorn colours (pale tan / shaded pink-brown, never green)
# and of the lime leaf colour, outside the face. A blob that crosses the body outline is a rim blob (seen side-on).
# Output: out/blobs.json, out/blobs.png (debug), out/inpaint.npz (pixels to paint out of the coat image)
import numpy as np, cv2, sys, os, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, classes as CL
rgb, fg, bg = V.sheet(); C = CL.classes(rgb, fg); H, S, Vv = V.hsv(rgb)
O = np.load(V.ME + 'out/outlines.npz'); INFO = json.load(open(V.ME + 'out/outlines.json'))
VN = ['front', 'q1', 'side', 'q3', 'back', 'ball']
def region(nm):
    m = np.zeros(fg.shape, bool)
    if nm == 'ball': x0, y0, x1, y1 = V.BALL_BOX; m[y0:y1, x0:x1] = True
    else: x0, x1 = V.VIEW_X[VN.index(nm)]; m[:396, x0:x1] = True
    return m
thorn_col = (C['warm'] | C['tan']) & ~C['pink'] & (Vv > .55)
blobs = {}; inpaint = np.zeros(fg.shape, bool); dbg = rgb.copy()
for nm in VN:
    reg = region(nm) & fg; body = O[nm]; prot = O[nm + '_prot']
    fge = ndi.binary_erosion(fg, iterations=2); out = []
    # rim thorns: what sticks out past the body outline, thorn-coloured (not lime leaf tips, not the pink snout)
    lab, n = ndi.label(prot & reg); tl = thorn_col & reg & fge
    for i, sl in enumerate(ndi.find_objects(lab)):
        cm = lab == i + 1; area = int(cm.sum())
        if area < 40: continue
        inner = cm & ndi.binary_erosion(fg, iterations=1)
        if (C['pink'] & inner).sum() > .2 * max(1, inner.sum()) or (C['green'] & inner).sum() > .45 * max(1, inner.sum()): continue
        # its base inside the outline: thorn-coloured pixels joined to it within 22 px
        grow = cm.copy()
        for _ in range(22): grow = grow | (ndi.binary_dilation(grow) & tl)
        ys, xs = np.nonzero(grow); bys, bxs = np.nonzero(grow & body)
        # tip: the protruding pixel farthest from the view centre; base: the outline crossing
        c = INFO[nm]['c']; py, px_ = np.nonzero(cm); d = np.hypot(px_ - c[0], py - c[1]); k = int(np.argmax(d))
        edge = cm & ndi.binary_dilation(body, iterations=2); ey, ex = np.nonzero(edge)
        if not len(ex): continue
        out.append(dict(kind='thorn', rim=1.0, u=float(ex.mean()), v=float(ey.mean()), tip=[float(px_[k]), float(py[k])], base_w=float(np.hypot(ex.max() - ex.min(), ey.max() - ey.min())),
                        area=area, px=np.stack([xs, ys], 1).tolist()))
        inpaint |= ndi.binary_dilation(grow, iterations=3)
    used = ndi.binary_dilation(inpaint, iterations=2)
    # interior thorns: thorn-coloured blobs inside the outline, ringed by green coat
    m = thorn_col & reg & fge & ndi.binary_erosion(body, iterations=2) & ~used; m = ndi.binary_closing(m, iterations=1); m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m)
    for i, sl in enumerate(ndi.find_objects(lab)):
        cm = lab[sl] == i + 1; area = int(cm.sum())
        if area < 50 or area > 2600: continue          # the face/belly blob is far bigger
        ys, xs = np.nonzero(cm); ys = ys + sl[0].start; xs = xs + sl[1].start
        if Vv[ys, xs].mean() < .6: continue
        ring = ndi.binary_dilation(lab == i + 1, iterations=3) & ~(lab == i + 1)
        rg = (C['green'][ring].sum() + (~fge[ring]).sum()) / max(1, ring.sum())
        if rg < .55: continue
        out.append(dict(kind='thorn', u=float(xs.mean()), v=float(ys.mean()), area=area, rim=0.0, ring=float(rg), px=np.stack([xs, ys], 1).tolist()))
        inpaint |= ndi.binary_dilation(lab == i + 1, iterations=3)
    # leaves
    m = C['leaf'] & reg; m = ndi.binary_opening(m, iterations=1); m = ndi.binary_closing(m, iterations=2); m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m)
    for i, sl in enumerate(ndi.find_objects(lab)):
        cm = lab[sl] == i + 1; area = int(cm.sum())
        if area < 160: continue
        ys, xs = np.nonzero(cm); ys = ys + sl[0].start; xs = xs + sl[1].start
        out.append(dict(kind='leaf', u=float(xs.mean()), v=float(ys.mean()), area=area, rim=float(prot[ys, xs].mean()), px=np.stack([xs, ys], 1).tolist()))
        inpaint[ys, xs] = True
    blobs[nm] = out
    print(nm, 'thorns', sum(b['kind'] == 'thorn' for b in out), 'leaves', sum(b['kind'] == 'leaf' for b in out), 'rim thorns', sum(b['kind'] == 'thorn' and b['rim'] > .5 for b in out))
for nm, out in blobs.items():
    for b in out:
        px = np.array(b['px']); col = (255, 0, 0) if b['kind'] == 'thorn' and b['rim'] > .5 else (0, 120, 255) if b['kind'] == 'thorn' else (255, 255, 0)
        dbg[px[:, 1], px[:, 0]] = (dbg[px[:, 1], px[:, 0]] * .3 + np.array(col) * .7).astype(np.uint8)
json.dump(blobs, open(V.ME + 'out/blobs.json', 'w'))
np.savez_compressed(V.ME + 'out/inpaint.npz', m=inpaint)
cv2.imwrite(V.ME + 'out/blobs.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
