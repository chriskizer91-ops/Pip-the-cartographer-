# orthographic projection of model points into a reference sheet, depth buffers, silhouettes, IoU
import numpy as np
from scipy import ndimage as ndi
F32 = np.float32
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F32)
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F32)
def project(p, vw):
    """vw: M (3x3 model -> camera: x right, y up, z toward the camera), cx, cy (pixel of the model origin), S (px per unit)"""
    q = p @ np.asarray(vw['M'], F32).T
    return vw['cx'] + q[:, 0] * vw['S'], vw['cy'] - q[:, 1] * vw['S'], q[:, 2]
def vdir(vw):
    """direction toward the camera, in model space"""
    return (np.asarray(vw['M'], F32).T @ np.array([0, 0, 1.], F32)).astype(F32)
def zbuf(u, v, depth, shape, k=2):
    H, W = shape; zb = np.full(H * W, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = np.round(u + dx - (k - 1) / 2).astype(int); vi = np.round(v + dy - (k - 1) / 2).astype(int); ok = (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * W + ui[ok], depth[ok])
    return zb.reshape(H, W)
def idmap(u, v, depth, ids, zb, shape, k=2):
    H, W = shape; out = np.full(H * W, -1, np.int32); zf = zb.ravel()
    for dx in range(k):
        for dy in range(k):
            ui = np.round(u + dx - (k - 1) / 2).astype(int); vi = np.round(v + dy - (k - 1) / 2).astype(int); ok = (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
            pix = vi[ok] * W + ui[ok]; top = depth[ok] >= zf[pix] - 1e-6; out[pix[top]] = ids[ok][top]
    return out.reshape(H, W)
def sample(img, u, v):
    H, W = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, W - 1)]
def sil(p, vw, shape, k=2):
    u, v, d = project(p, vw); zb = zbuf(u, v, d, shape, k); return ndi.binary_fill_holes(ndi.binary_closing(zb > -1e8, iterations=2))
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
