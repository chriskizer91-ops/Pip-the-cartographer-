"""From light to picture: glow, tone, colour, grain. Used for stills and for the film."""
import numpy as np, cv2, os
os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
def read(f):
    import OpenImageIO as oi; b = oi.ImageBuf(f); x = np.asarray(b.get_pixels(oi.FLOAT))[..., :3]; return np.nan_to_num(x, nan=0., posinf=50., neginf=0.).clip(0, 200).astype('f4')
def glow(x, k=.09, thr=1.1):
    """light spills over what is brighter than white"""
    h, w = x.shape[:2]; s = cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA); l = s.max(2, keepdims=True); s = np.minimum(s * np.clip((l - thr) / np.maximum(l, 1e-4), 0, 1), 12.); o = 0
    for q, a in ((.004, .45), (.012, .30), (.04, .25)): o = o + a * cv2.GaussianBlur(s, (0, 0), q * w)
    return x + k * 6 * cv2.resize(o.astype('f4'), (w, h), interpolation=cv2.INTER_LINEAR) * .6
def tone(x):
    """a film curve that keeps the paint's colours: works on brightness and lets only the brightest melt to white"""
    x = np.maximum(x, 0); f = lambda v: np.clip(v * (2.51 * v + .012) / (v * (2.43 * v + .62) + .15), 0, 1); per = f(x * .78); l = x.max(2, keepdims=True); k = f(l * .78) / np.maximum(l, 1e-5); keep = np.clip(x * k, 0, 1); return per * .55 + keep * .45
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
def grade(x, exposure=1., sat=1.10, lift=(.0010, .0010, .0030), warm=0., contrast=1.10, vig=.22, grain=.007, seed=0, glowk=.09, fade=1., tint=(1, 1, 1)):
    """linear light in, 0..1 picture out"""
    h, w = x.shape[:2]; x = glow(x * exposure * np.array(tint, 'f4'), glowk); Y, X = np.mgrid[0:h, 0:w].astype('f4'); r = ((X / w - .5) ** 2 * 1.0 + (Y / h - .5) ** 2 * .55) * 4; x = x * (1 - vig * np.clip(r, 0, 1.4)[..., None] ** 1.3)
    y = srgb(tone(x) + np.array(lift, 'f4')); l = (y @ np.array([.2126, .7152, .0722], 'f4'))[..., None]; y = l + (y - l) * sat; y = np.clip(y, 0, 1); y = y + (contrast - 1) * (y - .5) * 4 * y * (1 - y)
    if warm: y = y * (1 + warm * np.array([.06, .01, -.07], 'f4') * np.clip((l - .3) * 1.6, 0, 1))
    if grain: g = np.random.default_rng(seed).normal(0, 1, (h, w)).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .55 * w / 1920 + .25) * 1.8; y = y + grain * g[..., None] * (1.2 - .7 * l)
    return np.clip(y * fade, 0, 1).astype('f4')
LOOK = {}   # shot name -> grade() options; filled by cutlist.py
def look(name, t=0.):
    try: import cutlist; return cutlist.look(name, t)
    except ImportError: return {}
def still(f, out, name='', t=0.): cv2.imwrite(out, (grade(read(f), **look(name, t))[..., ::-1] * 255 + .5).astype('u1'), [1, 93])
