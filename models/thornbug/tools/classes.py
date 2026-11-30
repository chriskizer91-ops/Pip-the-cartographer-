# colour classes on the thornbug sheet: which pixels are shell, spike, seam, head, eye, mandible, leg, belly
import numpy as np, cv2
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def classes(rgb, fg):
    H, S, Vv = hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    out = {}
    out['spike'] = fg & (H >= 8) & (H < 42) & (S > .62) & (Vv > .55)
    out['eye'] = fg & (H >= 42) & (H < 62) & (S > .6) & (Vv > .7)
    out['shell'] = fg & (H >= 72) & (H < 130) & (Vv > .45) & (S > .45)
    out['dark'] = fg & (H >= 70) & (H < 160) & (Vv <= .45)          # seam, head, shell shadow
    out['belly'] = fg & (H >= 48) & (H < 75) & (S > .4) & (Vv > .25) & ~out['eye']
    out['leg'] = fg & (H < 40) & (S > .35) & (Vv < .62) & ~out['spike']
    out['tan'] = fg & (H < 50) & (S <= .45) & (Vv > .55)          # mandibles (and background-ish shadow)
    return out
if __name__ == '__main__':
    import sys; sys.path.insert(0, '.'); import seg
    p = sys.argv[1]; rgb = seg.load(p); fg, _ = seg.mask(rgb); C = classes(rgb, fg)
    pal = {'spike': (255, 120, 0), 'eye': (255, 255, 0), 'shell': (120, 255, 60), 'dark': (0, 90, 0), 'belly': (160, 160, 40), 'leg': (120, 50, 20), 'tan': (255, 220, 180)}
    vis = np.zeros_like(rgb); vis[fg] = (255, 0, 255)
    for k, c in pal.items(): vis[C[k]] = c
    cv2.imwrite(sys.argv[2], cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
