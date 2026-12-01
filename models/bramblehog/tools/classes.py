# colour classes on the bramblehog sheet
import numpy as np, cv2
from scipy import ndimage as ndi
import views as V
def classes(rgb, fg):
    H, S, Vv = V.hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    out = {}
    out['green'] = fg & (G >= R - 4) & (H >= 50) & (H < 160)                 # vines and leaves
    out['leaf'] = out['green'] & (S > .8) & (Vv > .6) & (H >= 60) & (H < 86)
    out['warm'] = fg & ~out['green'] & (R > G) & (Vv > .45)                   # face, belly, spikes, snout
    out['tan'] = out['warm'] & (S < .62) & (H >= 15) & (H < 42) & (Vv > .62)   # spike / face light tan
    out['brown'] = fg & ~out['green'] & (Vv <= .45) & (R > G)                 # fists, feet, brows, eyes
    out['pink'] = fg & (H < 16) & (S > .35) & (Vv > .8)                       # snout, blush
    return out
if __name__ == '__main__':
    rgb, fg, bg = V.sheet(); C = classes(rgb, fg)
    pal = {'green': (0, 90, 0), 'leaf': (180, 255, 0), 'warm': (200, 120, 60), 'tan': (255, 230, 190), 'brown': (90, 40, 20), 'pink': (255, 80, 160)}
    vis = np.zeros_like(rgb); vis[fg] = (255, 0, 255)
    for k, c in pal.items(): vis[C[k]] = c
    cv2.imwrite(V.ME + 'out/classes.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
