# Colour classes of the belfry sheet by nearest prototype colour (in Lab): each drawn pixel is labelled with the material whose
# sampled colours it is closest to. Prototypes were sampled from clean spots of the four drawings.
import numpy as np, cv2
PROTO = {
 'stone': [(253, 182, 121), (227, 155, 101), (244, 168, 101), (248, 180, 117), (220, 165, 130), (190, 130, 100), (163, 100, 77), (133, 94, 94),
           (105, 76, 69), (99, 78, 88), (132, 108, 95), (188, 129, 99), (226, 180, 139), (200, 150, 120), (240, 200, 160), (175, 140, 130), (150, 115, 115)],
 'moss': [(166, 167, 15), (199, 202, 18), (116, 132, 28), (141, 133, 42), (167, 153, 33), (90, 110, 30), (220, 215, 60), (110, 100, 40)],
 'leaf': [(24, 59, 25), (38, 53, 31), (42, 71, 15), (120, 170, 40), (80, 140, 30), (150, 200, 50), (60, 100, 30), (100, 160, 60), (180, 220, 80)],
 'flower': [(193, 28, 62), (249, 88, 126), (255, 112, 134), (255, 160, 180), (220, 60, 100), (255, 190, 200)],
 'wood': [(130, 55, 23), (122, 75, 58), (131, 62, 34), (161, 68, 32), (189, 81, 18), (96, 37, 8), (151, 62, 16), (72, 34, 19), (200, 110, 50), (81, 51, 42), (220, 130, 60)],
 'gold': [(168, 82, 3), (250, 226, 77), (230, 170, 40), (200, 140, 30), (254, 254, 191), (120, 60, 10), (255, 200, 60), (220, 150, 20)],
 'slate': [(126, 117, 144), (54, 59, 80), (101, 98, 138), (117, 115, 152), (80, 80, 110), (150, 145, 175), (40, 40, 60), (70, 65, 95)],
 'glass': [(252, 163, 8), (253, 231, 27), (254, 215, 11), (255, 240, 150), (255, 190, 40)],
 'darkglass': [(23, 48, 60), (16, 34, 43), (40, 70, 100), (60, 90, 120), (30, 60, 80)],
 'interior': [(78, 41, 29), (59, 34, 26), (110, 60, 40), (45, 25, 22), (90, 55, 50)],
 'water': [(3, 91, 123), (52, 165, 135), (23, 124, 121), (100, 200, 220), (40, 150, 200)],
}
NAMES = list(PROTO)
def lab(rgb): return cv2.cvtColor(np.asarray(rgb, np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
def label(rgb):
    """per pixel: index into NAMES of the nearest prototype colour, and the distance"""
    L = lab(rgb.reshape(-1, 3)); best = np.full(len(L), 1e9, np.float32); idx = np.zeros(len(L), np.int16)
    for i, n in enumerate(NAMES):
        P = lab(np.array(PROTO[n]))
        d = np.min(((L[:, None] - P[None]) ** 2).sum(-1), 1)
        sel = d < best; best[sel] = d[sel]; idx[sel] = i
    return idx.reshape(rgb.shape[:2]), np.sqrt(best).reshape(rgb.shape[:2])
if __name__ == '__main__':
    import views as V
    rgb, fg, bg = V.sheet(); idx, d = label(rgb)
    pal = {'stone': (230, 190, 150), 'moss': (180, 180, 0), 'leaf': (0, 200, 0), 'flower': (255, 0, 200), 'wood': (120, 60, 20), 'gold': (255, 200, 0),
           'slate': (60, 60, 160), 'glass': (255, 255, 0), 'darkglass': (0, 40, 120), 'interior': (40, 0, 0), 'water': (0, 200, 255)}
    out = np.zeros_like(rgb); out[:] = (90, 90, 90)
    for i, n in enumerate(NAMES): out[(idx == i) & fg] = pal[n]
    out[~fg] = (255, 255, 255)
    cv2.imwrite(V.ME + 'dbg/classes.png', cv2.cvtColor(np.hstack([out, rgb])[::1, ::1], cv2.COLOR_RGB2BGR))
