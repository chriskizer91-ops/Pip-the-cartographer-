# Part masks on the two views (hand polygons for edges the art hides, intersected with the foreground).
# Occluders count as "could be this part" (a visual hull may not carve where something sits in front of the part):
# the shell mask in the 3/4 view includes the head and the leg tops in front of it. Output: out/masks.npz, out/masks.png
import numpy as np, cv2, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V
rgb, fg, bg = V.sheet(); SH = fg.shape; rows = np.arange(SH[0])[:, None]
P = lambda pts: V.poly(SH, pts)
# shell + plastron; the top line is drawn under the boulders, roots and trunk (hidden in the art), the rest follows the outline
BODY_Q = [(36, 610), (45, 520), (80, 470), (130, 445), (200, 428), (280, 415), (360, 400), (440, 392), (520, 395), (580, 410), (630, 440),
          (670, 480), (700, 520), (716, 570), (714, 630), (706, 750), (36, 750)]
BODY_S = [(928, 466), (980, 455), (1050, 452), (1100, 436), (1150, 420), (1200, 404), (1260, 394), (1320, 390), (1380, 394), (1440, 408),
          (1500, 428), (1560, 452), (1600, 488), (1630, 528), (1652, 575), (1662, 625), (1615, 652), (1606, 768), (1060, 768), (1052, 620), (1000, 556), (950, 500)]
HEAD_Q = [(98, 500), (150, 491), (250, 487), (340, 491), (360, 505), (362, 640), (330, 670), (200, 670), (126, 648), (98, 560)]
HEAD_S = [(788, 478), (945, 474), (985, 520), (1035, 588), (1052, 640), (1004, 692), (900, 694), (798, 660)]
TAIL_S = [(1590, 640), (1700, 640), (1700, 730), (1590, 730)]
TAIL_Q = [(690, 660), (750, 660), (750, 735), (690, 735)]
TREE_V = 332            # above this row the two views carry the same tree drawing
def tree_mask():
    """the tree (side drawing): everything above TREE_V, plus the trunk's flare down to row 410 (bark-coloured pixels joined to it)"""
    H, S_, Vv = V.hsv(rgb); f = rgb.astype(np.int32)
    side = V.region('side', SH) & fg
    m = side & (rows < TREE_V) & ~((S_ < .3) & (Vv > .3)); m[270:420, 1075:1268] = False   # not the big boulder beside the trunk
    m = ndi.binary_opening(m, iterations=1)
    bark = side & (H >= 10) & (H < 40) & (S_ > .45) & (Vv > .25) & (Vv < .85) & (f[..., 0] > f[..., 1] + 30)
    grey = (S_ < .25)
    trunk = np.zeros(SH, bool); trunk[TREE_V - 4:418, 1255:1470] = True; trunk &= bark & ~grey
    lab, n = ndi.label(ndi.binary_opening(trunk, iterations=2) | m)
    keep = np.unique(lab[TREE_V - 6][m[TREE_V - 6]]); keep = keep[keep > 0]
    return np.isin(lab, keep) & (m | (trunk & (rows >= TREE_V - 6)))
if __name__ == '__main__':
    out = {}
    out['body_q'] = fg & P(BODY_Q) & V.region('q', SH); out['body_s'] = fg & P(BODY_S) & V.region('side', SH)
    out['head_q'] = fg & P(HEAD_Q); out['head_s'] = fg & P(HEAD_S)
    out['tail_q'] = fg & P(TAIL_Q) & ~P(BODY_Q); out['tail_s'] = fg & P(TAIL_S) & ~P(BODY_S)
    out['tree_s'] = tree_mask(); out['fg'] = fg
    np.savez_compressed(V.ME + 'out/masks.npz', **out)
    vis = (rgb * .35).astype(np.uint8)
    for k, c in (('body_q', (255, 140, 0)), ('body_s', (255, 140, 0)), ('head_q', (120, 120, 255)), ('head_s', (120, 120, 255)), ('tail_q', (255, 0, 255)),
                 ('tail_s', (255, 0, 255)), ('tree_s', (0, 255, 0))):
        m = out[k]; vis[m] = (vis[m] * .4 + np.array(c) * .6).astype(np.uint8)
    for pts in (BODY_Q, BODY_S, HEAD_Q, HEAD_S): cv2.polylines(vis, [np.array(pts, np.int32)], True, (255, 255, 255), 1)
    cv2.imwrite(V.ME + 'out/masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    print({k: int(v.sum()) for k, v in out.items()})
