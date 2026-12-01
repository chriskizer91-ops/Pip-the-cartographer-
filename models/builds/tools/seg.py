# Segment reference sheets against their flat tan background.
# fg = departs from a fitted background surface by >16 luminance or >11 saturation (0..255 scale); shadows (darker, same chroma) dropped.
import numpy as np, cv2
from scipy import ndimage as ndi

def load(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)

def fit_bg(rgb):
    """quadratic surface per channel fitted to probable background pixels"""
    H, W = rgb.shape[:2]
    f = rgb.astype(np.float32)
    border = np.concatenate([f[:8].reshape(-1, 3), f[-8:].reshape(-1, 3), f[:, :8].reshape(-1, 3), f[:, -8:].reshape(-1, 3)])
    med = np.median(border, 0)
    cand = (np.abs(f - med).max(2) < 14)
    ys, xs = np.nonzero(cand)
    sel = np.random.default_rng(0).choice(len(ys), min(60000, len(ys)), replace=False)
    y = ys[sel] / H - .5; x = xs[sel] / W - .5
    A = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], 1)
    coef = np.linalg.lstsq(A, f[ys[sel], xs[sel]], rcond=None)[0]
    Y, X = np.mgrid[0:H, 0:W]; Y = Y / H - .5; X = X / W - .5
    AA = np.stack([np.ones_like(X), X, Y, X * X, Y * Y, X * Y], -1)
    return AA @ coef

def lum(c): return c[..., 0] * .299 + c[..., 1] * .587 + c[..., 2] * .114
def sat(c): mx = c.max(-1); mn = c.min(-1); return (mx - mn) / np.maximum(mx, 1) * 255

def mask(rgb, drop_shadow=True, shadow_y=None):
    bg = fit_bg(rgb); f = rgb.astype(np.float32)
    dl = lum(f) - lum(bg); ds = sat(f) - sat(bg)
    fg = (np.abs(dl) > 16) | (np.abs(ds) > 11)
    # the art has pixel grain everywhere, the background has none: local texture also marks foreground (cream fur is almost background-coloured)
    L = lum(f); m5 = ndi.uniform_filter(L, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 5) - m5 * m5, 0))
    tex = ndi.uniform_filter((sd > 1.3).astype(np.float32), 7) > .45
    tex = ndi.binary_erosion(tex, iterations=3)
    if drop_shadow:
        # a cast shadow is the background darkened: same chroma direction, lower luminance
        cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
        chroma = np.abs(cf - cb).sum(-1)
        shadow = (dl < 0) & (dl > -75) & (chroma < .035)
        fg &= ~(shadow & ~tex)
    fg |= tex
    if shadow_y is not None:
        cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
        sh = (dl < 4) & (np.abs(cf - cb).sum(-1) < .04); sh[:shadow_y] = False
        sh = ndi.binary_dilation(sh, iterations=2); sh[:shadow_y] = False; fg &= ~sh
    fg = ndi.binary_opening(fg, iterations=2)
    fg = ndi.binary_closing(fg, iterations=3)
    fg = ndi.binary_fill_holes(fg)
    return fg, bg

def components(fg, min_area=4000):
    lab, n = ndi.label(fg)
    out = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        m = lab[sl] == i + 1
        if m.sum() < min_area: continue
        out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, i + 1))
    out.sort()
    return lab, out

if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        rgb = load(p); fg, bg = mask(rgb, shadow_y=690 if 'body' in p else None); lab, comps = components(fg)
        print(p, rgb.shape, 'bg', bg[0, 0].round(), bg[-1, -1].round())
        for c in comps: print('  bbox x0,y0,x1,y1', c[:4], 'w,h', c[2] - c[0], c[3] - c[1])
        vis = rgb.copy(); vis[~fg] = (vis[~fg] * .3).astype(np.uint8)
        for c in comps: cv2.rectangle(vis, (c[0], c[1]), (c[2], c[3]), (0, 255, 0), 2)
        cv2.imwrite('/home/claude/work/models/builds/out/seg_' + p.split('/')[-1], cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
