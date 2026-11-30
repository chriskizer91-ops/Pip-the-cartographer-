# Bramble reference views (sheet A = refs/batch5/bramble_turnaround_a.png): masks, part outlines, pixel <-> model mappings.
# Model units: boot soles y=0, head top 2.9, pot knob 3.6, faces +z, the badger's own left = +x. Side view = camera on +x (face to the LEFT).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/bramble/'
SHEET = {'a': W + 'refs/batch5/bramble_turnaround_a.png', 'b': W + 'refs/batch5/bramble_turnaround_b.png'}
GY = 726.0          # ground line (boot soles)
S = 157.0           # px per unit: head crown v=270 .. soles v=726 = 456 px = 2.9 units (pot knob v=163 -> 3.59)
FCX = 199.0         # front view: x=0 column (nose, between the boots)
SCZ = 872.0         # side view: z=0 column (boot shafts); z = (SCZ - u) / S
BCX = 1593.0        # back view: x=0 column; x = (BCX - u) / S
VIEW_X = [(22, 376), (376, 734), (734, 1064), (1066, 1410), (1420, 1764)]   # front, 3/4 front, side, 3/4 back, back
_c = {}
def sheet(n='a'):
    if n in _c: return _c[n]
    rgb = seg.load(SHEET[n]); fg, bg = seg.mask(rgb)
    fg[int(GY) + 1:] = False
    # the contact shadow strip under the boots: below v=716 keep only boot-dark pixels
    f = rgb.astype(np.float32); L = seg.lum(f); band = np.zeros_like(fg); band[716:int(GY) + 1] = True
    fg &= ~(band & (L > 120))
    # between the boots (and the legs): the hole fill closed the background in; drop pixels that are background-coloured and flat
    d = np.abs(f - bg).max(2); low = np.zeros_like(fg); low[600:] = True
    fg &= ~(low & (d < 22))
    fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c[n] = (rgb, fg, bg); return _c[n]
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
def mirror_f(pts): return [(2 * FCX - x, y) for x, y in pts]
def mirror_b(pts): return [(2 * BCX - x, y) for x, y in pts]
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
# ---------------- traced part outlines (sheet A pixels), intersected with the drawing's foreground ----------------
HEAD_F = [(200, 264), (240, 274), (266, 288), (300, 318), (312, 345), (323, 361), (317, 372), (322, 385), (312, 395), (317, 406), (300, 425),
          (262, 437), (200, 446), (138, 437), (100, 425), (82, 406), (87, 395), (77, 385), (82, 372), (76, 361), (87, 345), (98, 318), (133, 288), (160, 274)]
EARL_F = [(93, 261), (112, 265), (170, 292), (150, 322), (115, 346), (84, 342), (81, 300)]      # screen left = the badger's right (-x)
HEAD_S = [(756, 399), (760, 388), (776, 379), (785, 352), (800, 325), (820, 300), (845, 281), (870, 268), (900, 272), (925, 290), (938, 320),
          (943, 360), (945, 400), (936, 430), (905, 445), (860, 449), (820, 446), (795, 436), (775, 421), (762, 410)]
EAR_S = [(846, 284), (858, 253), (878, 252), (890, 262), (893, 300), (891, 339), (870, 346), (849, 326)]
# torso (shirt, apron, neckerchief, bum) without arms, head, legs below the apron hem
TORSO_F = [(150, 438), (248, 438), (282, 452), (298, 472), (302, 520), (318, 538), (321, 650), (300, 657), (282, 663), (118, 663), (98, 657), (78, 650),
           (80, 538), (97, 520), (100, 472), (116, 452)]
TORSO_S = [(800, 440), (790, 458), (783, 480), (778, 500), (774, 520), (769, 540), (765, 556), (764, 625), (768, 643), (812, 646), (818, 663), (916, 663),
           (930, 657), (960, 655), (958, 640), (948, 615), (946, 590), (945, 450), (932, 440)]
TAIL_S = [(946, 590), (975, 585), (1000, 588), (1022, 612), (1018, 640), (995, 650), (958, 652), (946, 630)]
# backpack body (without lantern, jar, herbs, pots, scrolls)
PACK_S = [(941, 322), (968, 316), (1010, 316), (1030, 330), (1040, 360), (1046, 400), (1048, 450), (1042, 480), (1046, 560), (1040, 602),
          (1000, 613), (950, 612), (941, 600)]
PACK_B = [(1505, 305), (1690, 305), (1700, 330), (1700, 560), (1690, 600), (1505, 600), (1495, 560), (1495, 330)]
def masks():
    rgb, fg, bg = sheet('a'); sh = fg.shape
    P = lambda pts: poly(sh, pts) & fg
    M = dict(rgb=rgb, fg=fg)
    M['head_f'] = P(HEAD_F); M['earR_f'] = P(EARL_F); M['earL_f'] = P(mirror_f(EARL_F))
    M['head_s'] = P(HEAD_S); M['ear_s'] = P(EAR_S)
    M['torso_f'] = P(TORSO_F); M['torso_s'] = P(TORSO_S) & ~poly(sh, TAIL_S)
    M['pack_s'] = P(PACK_S); M['pack_b'] = P(PACK_B)
    return M
def bleed(rgb, fg, erode=2):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the rim doesn't streak"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    M = masks(); dbg = M['rgb'].copy()
    cols = {'head_f': (0, 255, 0), 'earR_f': (255, 0, 255), 'earL_f': (0, 0, 255), 'head_s': (0, 255, 0), 'ear_s': (255, 0, 255),
            'torso_f': (255, 255, 0), 'torso_s': (255, 255, 0), 'pack_s': (0, 255, 255), 'pack_b': (0, 255, 255)}
    for k, col in cols.items():
        mk = M[k]; e = mk & ~ndi.binary_erosion(mk, iterations=1); dbg[e] = col
    e = M['fg'] & ~ndi.binary_erosion(M['fg']); dbg[e] = (255, 0, 0)
    big = cv2.resize(dbg, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(D + 'out/parts_f.png', cv2.cvtColor(big[2 * 240:2 * 740, 0:2 * 380], cv2.COLOR_RGB2BGR))
    cv2.imwrite(D + 'out/parts_s.png', cv2.cvtColor(big[2 * 240:2 * 740, 2 * 735:2 * 1065], cv2.COLOR_RGB2BGR))
    cv2.imwrite(D + 'out/parts_b.png', cv2.cvtColor(big[2 * 280:2 * 740, 2 * 1420:2 * 1765], cv2.COLOR_RGB2BGR))
    rows = np.nonzero(M['fg'].any(1))[0]; print('fg rows', rows.min(), rows.max())
    for x0, x1 in VIEW_X:
        r = np.nonzero(M['fg'][:, x0:x1].any(1))[0]; c = np.nonzero(M['fg'][:, x0:x1].any(0))[0]; print('view', x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
