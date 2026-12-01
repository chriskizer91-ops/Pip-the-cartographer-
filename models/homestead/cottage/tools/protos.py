# Colour classes of the cottage sheet by nearest prototype colour (in Lab): each drawn pixel is labelled with the material whose
# sampled colours it is closest to. Prototypes were sampled from clean spots of the drawings.
import numpy as np, cv2
PROTO = {
 'thatch': [(237, 146, 44), (250, 196, 90), (205, 120, 35), (180, 100, 35), (245, 175, 70)],
 'stone': [(217, 162, 125), (190, 150, 140), (160, 130, 135), (120, 100, 105), (200, 175, 165), (140, 120, 120)],
 'palestone': [(235, 205, 185), (225, 190, 175), (245, 222, 205), (235, 200, 170), (215, 185, 175), (249, 184, 123), (240, 172, 115), (230, 160, 120), (154, 106, 71), (102, 73, 61)],
 'rope': [(205, 160, 95), (222, 182, 118), (170, 125, 70)],
 'wood': [(173, 96, 47), (130, 70, 35), (95, 50, 28), (200, 125, 60)],
 'teal': [(64, 116, 95), (62, 148, 140), (40, 90, 80), (90, 170, 160), (50, 125, 115)],
 'leaf': [(152, 134, 46), (150, 170, 50), (100, 130, 40), (60, 95, 40), (190, 200, 80), (120, 150, 50), (40, 70, 35)],
 'flower': [(240, 120, 130), (245, 150, 150), (210, 90, 100)],
 'paper': [(252, 220, 170), (240, 205, 160), (252, 196, 123)],
 'glass': [(251, 199, 50), (255, 240, 160), (255, 225, 110)],
 'brick': [(227, 107, 55), (190, 80, 45), (150, 60, 40)],
 'iron': [(60, 55, 60), (40, 38, 42), (85, 80, 85)],
 'gold': [(230, 170, 40), (200, 140, 30)],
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
    pal = {'thatch': (255, 190, 0), 'stone': (160, 140, 170), 'wood': (120, 60, 20), 'teal': (0, 160, 160), 'leaf': (40, 200, 40), 'flower': (255, 0, 200),
           'paper': (255, 255, 255), 'palestone': (255, 200, 255), 'rope': (255, 128, 0), 'glass': (255, 255, 0), 'brick': (255, 60, 20), 'iron': (20, 20, 20), 'gold': (200, 160, 0)}
    out = np.zeros_like(rgb); out[:] = (90, 90, 90)
    for i, n in enumerate(NAMES): out[(idx == i) & fg] = pal[n]
    out[~fg] = (230, 230, 230)
    cv2.imwrite(V.ME + 'dbg/classes.png', cv2.cvtColor(np.hstack([out, rgb]), cv2.COLOR_RGB2BGR))
