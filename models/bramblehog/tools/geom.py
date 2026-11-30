# Camera table for the sheet's views and the projection used by placing, painting and checking.
import numpy as np, json
from scipy import ndimage as ndi
import views as V, render as R
F32 = np.float32
FITS = json.load(open(V.ME + 'out/fits.json')); INFO = json.load(open(V.ME + 'out/outlines.json'))
BALL_C = np.array(FITS['ball_c'], F32); BALL_R = FITS['ball_r']
def rot(yaw): return R.rot_y(-yaw)
def mk(name, yaw, cx, cv, ref=(0, 0, 0), k=1., sx=1., m=1, prio=1., src=None):
    return dict(name=name, yaw=float(yaw), cx=float(cx), cv=float(cv), ref=np.array(ref, F32), k=float(k), sx=float(sx), m=m, prio=prio, src=src or name)
f = FITS['fits']
BODY_VIEWS = [mk('front', 0, V.FCX, V.GY), mk('side', np.pi / 2, V.SCZ, V.GY), mk('sideM', np.pi / 2, V.SCZ, V.GY, m=-1, prio=.9, src='side'),
              mk('q1', f['q1'][0], f['q1'][1], V.GY, prio=.8), mk('q1M', f['q1'][0], f['q1'][1], V.GY, m=-1, prio=.7, src='q1'),
              mk('q3', f['q3'][0], f['q3'][1], V.GY, prio=.8), mk('q3M', f['q3'][0], f['q3'][1], V.GY, m=-1, prio=.7, src='q3'),
              mk('back', f['back'][0], f['back'][1], V.GY, sx=f['back'][3])]
# the ball: its own drawing faces +z; the back drawing's coat stands in for the far side, the 3/4-back drawing's for the flanks
_bc = INFO['ball']['c']; _kb = (INFO['back']['umax'] - INFO['back']['umin']) / 2 / (INFO['ball']['umax'] - INFO['ball']['umin']) * 2
_kq = (INFO['q3']['umax'] - INFO['q3']['umin']) / (INFO['ball']['umax'] - INFO['ball']['umin'])
BALL_VIEWS = [mk('ball', 0, _bc[0], _bc[1], BALL_C), mk('ballB', np.pi, INFO['back']['c'][0], INFO['back']['c'][1], BALL_C, k=_kb, prio=.8, src='back'),
              mk('ballQ', np.pi / 2, INFO['q3']['c'][0], INFO['q3']['c'][1], BALL_C, k=_kq, prio=.6, src='q3'),
              mk('ballQM', np.pi / 2, INFO['q3']['c'][0], INFO['q3']['c'][1], BALL_C, k=_kq, m=-1, prio=.6, src='q3')]
ALLV = {v['name']: v for v in BODY_VIEWS + BALL_VIEWS}
def project(p, vw):
    q = ((p - vw['ref']) * np.array([vw['m'], 1, 1], F32)) @ rot(vw['yaw']).T; s = V.S * vw['k']
    return vw['cx'] + q[..., 0] * s * vw['sx'], vw['cv'] - q[..., 1] * s, q[..., 2]
def unproject(u, v, depth, vw):
    s = V.S * vw['k']; q = np.stack([(u - vw['cx']) / (s * vw['sx']), (vw['cv'] - v) / s, depth], -1).astype(F32)
    return (q @ rot(vw['yaw'])) * np.array([vw['m'], 1, 1], F32) + vw['ref']
def vdir(vw):
    """unit vector from the model towards this view's camera"""
    d = rot(vw['yaw']).T @ np.array([0, 0, 1.], F32); return (d * np.array([vw['m'], 1, 1], F32)).astype(F32)
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def vnormals(v, f): return R.vnormals(v, f)
