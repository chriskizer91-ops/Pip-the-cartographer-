# tiny orthographic splat renderer for dense meshes (vertices are about a pixel apart)
import numpy as np
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)
def splat(v, col, yaw=0., ppu=223., size=(700, 520), center=(0, 1.35), bg=(227, 191, 149), k=2, pitch=0.):
    """camera orbits by yaw around y (yaw 0 = front view looking down -z). returns image, depth"""
    R = rot_y(-yaw); p = v @ R.T
    if pitch:
        c, s = np.cos(pitch), np.sin(pitch); p = p @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]], np.float32).T
    H, W = size; x = (W / 2 + (p[:, 0] - center[0]) * ppu); y = (H / 2 - (p[:, 1] - center[1]) * ppu); z = p[:, 2]
    img = np.zeros((H, W, 3), np.uint8); img[:] = bg; dep = np.full((H, W), -1e9, np.float32)
    order = np.argsort(z)
    for dx in range(k):
        for dy in range(k):
            xi = (x[order] + dx).astype(int); yi = (y[order] + dy).astype(int); ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
            img[yi[ok], xi[ok]] = col[order][ok]; dep[yi[ok], xi[ok]] = z[order][ok]
    return img, dep
def shade(n, yaw=0., base=(235, 140, 60)):
    R = rot_y(-yaw); nn = n @ R.T; L = np.array([.35, .5, .8]); L /= np.linalg.norm(L)
    d = np.clip(nn @ L, 0, 1) * .75 + .3; return np.clip(np.array(base)[None] * d[:, None], 0, 255).astype(np.uint8)
