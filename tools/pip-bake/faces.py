# Expression textures: cut each face from the expression sheet, register it to the head turnaround's front view, colour-match, feather.
import numpy as np, cv2, sys, os, json, base64
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, seg
W = V.W
RECT = (95, 272, 367, 452)     # u0, v0, u1, v1 on the head sheet's front view
ORDER = [['neutral', 'happy', 'determined', 'hurt'], ['surprised', 'sleepy', 'worried', 'smug']]
def main():
    hrgb, hfg, _ = V.sheet('head'); ergb, efg, _ = V.sheet('expr')
    lab, comps = seg.components(efg, 20000); assert len(comps) == 8, len(comps)
    rows = sorted(comps, key=lambda c: c[1]); cells = {}
    for r in range(2):
        for c, bb in enumerate(sorted(rows[r * 4:(r + 1) * 4])): cells[ORDER[r][c]] = bb
    print({k: v[:4] for k, v in cells.items()})
    # head-sheet front head bbox (scarf removed) vs the neutral cell: initial scale/offset, then ECC refine on the face
    hb = (30, 90, 430, 480); nb = cells['neutral']; s = (nb[2] - nb[0]) / (hb[2] - hb[0])
    M = np.array([[s, 0, nb[0] - hb[0] * s], [0, s, nb[1] - hb[1] * s]], np.float32)
    tg = cv2.cvtColor(hrgb, cv2.COLOR_RGB2GRAY).astype(np.float32); ig = cv2.cvtColor(ergb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    T0 = (RECT[0] - 15, RECT[1] - 15, RECT[2] + 15, RECT[3] + 12); tmpl = tg[T0[1]:T0[3], T0[0]:T0[2]]
    M0 = M.copy(); M0[:, 2] += M[:, :2] @ np.array([T0[0], T0[1]], np.float32)     # template-crop coords -> expression sheet coords
    M1 = M0
    for mt, nm in ((cv2.MOTION_TRANSLATION, 'translation'), (cv2.MOTION_AFFINE, 'affine')):
        try:
            cc, Mx = cv2.findTransformECC(tmpl, ig, M1.copy(), mt, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-6), None, 5)
            sx = np.linalg.norm(Mx[:, 0]) / s; sy = np.linalg.norm(Mx[:, 1]) / s
            print('ECC', nm, 'corr', round(cc, 4), 'scale vs bbox', round(float(sx), 3), round(float(sy), 3), 'shift', (Mx[:, 2] - M0[:, 2]).round(1))
            if .93 < sx < 1.07 and .93 < sy < 1.07: M1 = Mx
        except cv2.error as e: print('ECC failed', nm, str(e)[:80])
    hw, hh = RECT[2] - RECT[0], RECT[3] - RECT[1]
    def cut(name):
        bb = cells[name]; Mi = M1.copy(); Mi[:, 2] += (bb[0] - nb[0], bb[1] - nb[1])
        Mi[:, 2] += Mi[:, :2] @ np.array([RECT[0] - T0[0], RECT[1] - T0[1]], np.float32)
        return cv2.warpAffine(ergb, Mi, (hw, hh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    base = hrgb[RECT[1]:RECT[3], RECT[0]:RECT[2]].astype(np.float32); neu = cut('neutral').astype(np.float32)
    # colour match on fur (skip eyes and lines): per-channel gain
    fur = (neu.min(2) > 60) & (base.min(2) > 60) & (np.abs(neu - base).max(2) < 60)
    gain = np.median(base[fur] / np.maximum(neu[fur], 1), 0); print('colour gain', gain.round(3), 'fur px', int(fur.sum()))
    yy, xx = np.mgrid[0:hh, 0:hw]; d = np.minimum(np.minimum(xx, hw - 1 - xx), np.minimum(yy, hh - 1 - yy)).astype(np.float32)
    alpha = np.clip(d / 16., 0, 1); alpha = alpha * alpha * (3 - 2 * alpha)
    out = {}; imgs = {}
    # ...and a smooth brightness map per expression (each face on the sheet was shaded a little differently), so the overlays
    # inherit the turnaround's facet shading and the rectangle doesn't show
    isfur = lambda c: (c[..., 0] > 185) & (c[..., 0] - c[..., 2] > 45) & (c[..., 1] > 95)
    def match(img):
        fm = ndi.binary_erosion(isfur(base) & isfur(img) & (np.abs(img - base).max(2) < 45), iterations=4)
        m = fm.astype(np.float32)[..., None]; sg = 16
        num = cv2.GaussianBlur(base * m, (0, 0), sg); den = cv2.GaussianBlur(img * m, (0, 0), sg); wt = cv2.GaussianBlur(m, (0, 0), sg)
        if wt.ndim == 2: wt = wt[..., None]
        gl = num.sum(2, keepdims=True) / np.maximum(den.sum(2, keepdims=True), 1e-3)     # brightness ratio
        gc = (num + 2 * wt) / (den + 2 * wt)                                             # per-channel ratio: the sheet's fur is a little yellower
        gl = np.where(wt > .05, np.clip(gl, .72, 1.35), 1.0); gc = np.where(wt > .05, np.clip(gc, .1, 1.6), 1.0)
        fl = cv2.GaussianBlur(isfur(img).astype(np.float32), (0, 0), 1.2)[..., None]     # fur takes the full colour match; eyes, lines and mouth only the brightness
        return np.clip(img * (gc * fl + gl * (1 - fl)), 0, 255)
    for name in sum(ORDER, []): imgs[name] = match(np.clip(cut(name).astype(np.float32) * gain, 0, 255))
    # blink = neutral with the sleepy face's closed eyes
    eyeband = np.clip((54 - np.abs(yy - (368 - RECT[1]))) / 5., 0, 1)
    ex = np.minimum(np.abs(xx - (152 - RECT[0])), np.abs(xx - (310 - RECT[0]))); eyeband = (eyeband * np.clip((66 - ex) / 6., 0, 1))[..., None]   # just the two eyes
    tj = json.load(open(W + 'tex.json')); strip = []
    for name in ['neutral', 'happy', 'determined', 'hurt', 'surprised', 'worried', 'smug', 'blink']:
        a = alpha
        if name == 'neutral': a = alpha * 0          # the resting face is the one baked from the turnaround (its eyes match the body sheet); nothing is laid over it
        if name == 'blink': a = alpha * eyeband[..., 0]; imgs[name] = imgs['sleepy']     # only the closed eyes go over the baked face
        rgba = np.dstack([imgs[name], a * 255]).astype(np.uint8)
        ok, buf = cv2.imencode('.webp', cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_WEBP_QUALITY, 92])
        tj['pipface_' + name] = 'data:image/webp;base64,' + base64.b64encode(buf.tobytes()).decode(); strip.append(imgs[name].astype(np.uint8))
        print(name, len(buf), 'bytes')
    for k in [k for k in tj if k.startswith('pipface_') and k[8:] not in imgs]: del tj[k]
    json.dump(tj, open(W + 'tex.json', 'w'))
    cv2.imwrite(W + 'out2/faces_strip.png', cv2.cvtColor(np.vstack([np.hstack([base.astype(np.uint8)] + strip[:4]), np.hstack([np.abs(base - imgs['neutral']).astype(np.uint8)] + strip[4:])]), cv2.COLOR_RGB2BGR))
    X, Y, Z = V.HEAD_OFF
    rect = [round((RECT[0] - V.H_FRONT_CX) / V.SH + X, 4), round((V.H_V0 - RECT[3]) / V.SH, 4), round(hw / V.SH, 4), round(hh / V.SH, 4)]
    print('face rect (head mesh local x0,y0,w,h):', rect)
if __name__ == '__main__': main()
