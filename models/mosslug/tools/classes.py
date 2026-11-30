# colour classes of the mosslug art: teal skin, dark teal spots, cream belly, grey-brown stone, green moss, flower petals, eye/mouth dark
import numpy as np, cv2
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def classes(rgb, fg):
    H, S, V = hsv(rgb); f = rgb.astype(np.float32); r, g, b = f[..., 0], f[..., 1], f[..., 2]
    C = {}
    C['teal'] = fg & (H > 150) & (H < 205) & (S > .28)
    C['cream'] = fg & (H > 20) & (H < 60) & (S > .1) & (S < .42) & (V > .72)
    C['moss'] = fg & (H > 50) & (H < 110) & (S > .35) & (V > .25)
    C['stone'] = fg & (S < .3) & (V > .25) & (V < .78) & ~C['cream']
    C['pink'] = fg & ((H > 320) | (H < 12)) & (S > .25) & (V > .6)
    C['purple'] = fg & (H > 240) & (H < 320) & (S > .2) & (V > .4)
    C['yellow'] = fg & (H > 35) & (H < 55) & (S > .55) & (V > .8)
    C['white'] = fg & (S < .18) & (V > .88)
    C['dark'] = fg & (V < .25)
    return C
