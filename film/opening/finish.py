"""Puts the film together: every picture graded, lifted to full size, words on it, the song under it.
   finish.py [--from s --to s] [--draft]            film/out/Pip the Cartographer - opening 1080.mp4 and 720
   A picture that is not drawn yet is replaced by its nearest finished neighbour (draft) or stops the work."""
import os, sys, subprocess, numpy as np, cv2, argparse, functools; from multiprocessing import Pool
import post, words, cutlist; cv2.setNumThreads(1); W0 = words.W0; FR = os.environ.get('PIPFRAMES', W0 + '/film/frames/'); W, H = 1920, 804; TB = cutlist.table()
hump = lambda u, up, dn: 0. if u < -up * 3 else float(np.exp(-(u / up) ** 2) if u < 0 else np.exp(-u / dn))
#        second   how strong (light, push)     the big blows of the song: the light goes just before, comes back with the hit
BLOWS = [(13.50, .55, .020), (33.06, .16, .008), (40.57, .16, .008), (67.60, .40, .018), (81.12, .14, .006), (94.64, .22, .010), (121.67, .75, .026), (128.44, .20, .008), (135.20, .16, .006), (138.58, .42, .014)]
def gain(T):
    g = 1.
    for h, a, _ in BLOWS:
        u = T - h
        if a >= .22: g *= 1 - .55 * min(a * 1.6, 1) * (0 if u >= 0 else float(np.clip((u + .34) / .30, 0, 1)))       # the breath before
        g *= 1 + a * .55 * (hump(u, .012, .30) if u >= 0 else 0)
    g *= words.ss(0., 1.1, T) * words.ss(150.8, 149.95, T); return g
def push(T): return 1 + sum(p * hump(T - h, .02, .35) for h, _, p in BLOWS if T >= h)
def exr(q, k, draft):
    d = FR + q['name'] + '/'; f = f'{d}{k:04d}.exr'
    if os.path.exists(f): return f
    if not draft: raise SystemExit(f'{q["name"]} picture {k} is missing')
    F = [int(x[:4]) for x in (os.listdir(d) if os.path.isdir(d) else []) if x[:4].isdigit() and len(x) == 8]; return f'{d}{min(F, key=lambda v: abs(v - k)):04d}.exr' if F else None
def smooth(y):
    """stair-steps on hard edges: average a little ALONG the edge, never across it"""
    h, w = y.shape[:2]; l = cv2.GaussianBlur(y @ np.array([.3, .59, .11], 'f4'), (0, 0), .8); gx, gy = cv2.Sobel(l, 5, 1, 0) / 8, cv2.Sobel(l, 5, 0, 1) / 8
    B = lambda v: cv2.GaussianBlur(v, (0, 0), 2.2); xx, yy, xy = B(gx * gx), B(gy * gy), B(gx * gy); r = np.sqrt((xx - yy) ** 2 + 4 * xy * xy); an = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2; co = (r / (xx + yy + 1e-7)) ** 2
    k = np.clip((np.sqrt(xx + yy) - .012) / .03, 0, 1) * np.clip((co - .35) / .4, 0, 1); cx, cy = np.cos(an).astype('f4'), np.sin(an).astype('f4'); X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4')); o = y * .22; tot = .22
    for t, g in ((1., .19), (2., .13), (3., .07)):
        for q in (-t, t): o += g * cv2.remap(y, X + cx * q, Y + cy * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        tot += 2 * g
    return y + (o / tot - y) * k[..., None].astype('f4')
def picture(f, draft=False):
    q = next(x for x in TB if x['f0'] <= f < x['f1']); k = f - q['f0']; T = f / 24; e = exr(q, k, draft)
    if e is None: return np.zeros((H, W, 3), 'f4')
    x = post.read(e); h, w = x.shape[:2]
    if w != W: y = smooth((x / (1 + x)).astype('f4') ** .5); y = cv2.resize(y, (W, H), interpolation=cv2.INTER_CUBIC); b = cv2.GaussianBlur(y, (0, 0), 1.3); y = np.clip(y + .55 * (y - b), 0, .998); y = y * y; x = y / (1 - y)
    o = dict(cutlist.look(q['name'], k / 24)); o['exposure'] = o.get('exposure', 1.) * gain(T); o.setdefault('seed', f); y = post.grade(x, **o); z = push(T)
    if z > 1.0005: y = cv2.warpAffine(y, np.array([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]], 'f4'), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return np.clip(words.put(y, T), 0, 1)
def one(a): f, draft = a; y = picture(f, draft); o = np.zeros((1080, W, 3), 'u1'); r = np.random.default_rng(f).random(y.shape[:2] + (1,)).astype('f4') - .5; o[138:138 + H] = np.clip(y * 255 + .5 + r * .8, 0, 255); return o.tobytes()
def main():
    p = argparse.ArgumentParser(); p.add_argument('--from', type=float, default=0., dest='a'); p.add_argument('--to', type=float, default=cutlist.END, dest='b'); p.add_argument('--draft', action='store_true'); p.add_argument('--name', default='Pip the Cartographer - opening'); a = p.parse_args(); od = W0 + '/film/out'; os.makedirs(od, exist_ok=True); F = [(f, a.draft) for f in range(round(a.a * 24), min(round(a.b * 24), TB[-1]['f1']))]; m = f'{od}/{a.name}{" draft" if a.draft else ""}{f" {a.a:g}-{a.b:g}" if a.a or a.b < cutlist.END else ""}'
    au = ['-ss', str(a.a), '-t', str(len(F) / 24), '-i', W0 + '/song/song.mp3']; meta = ['-metadata', 'title=Pip the Cartographer', '-metadata', 'artist=noiz', '-metadata', 'comment=NOIZY STUDIO PRODUCTIONS']; col = ['-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    f1 = m + ' 1080.mp4'; g = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '24', '-i', '-', *au, '-map', '0:v', '-map', '1:a:0', *col, '-c:v', 'libx264', '-preset', 'medium' if a.draft else 'slow', '-crf', '21' if a.draft else '17', '-tune', 'film', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', *meta, f1], stdin=subprocess.PIPE)
    with Pool(4) as P:
        for i, b in enumerate(P.imap(one, F, 4)): g.stdin.write(b); i % 240 or print(i, '/', len(F), flush=True)
    g.stdin.close(); assert g.wait() == 0
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f1, '-vf', 'scale=1280:720:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-profile:v', 'high', '-level', '4.0', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', *meta, m + ' 720.mp4'], check=True); print('see', f1)
if __name__ == '__main__': main()
