"""Fills in every second picture of a slow shot (RIFE 4.26). Light in, light out.
   rife/tv/bin/python between.py <frames folder>      0000.exr 0002.exr ... -> 0001.exr ...
   --flip: upside down, for a shot in which things leave the picture at the bottom (else its last rows smear)"""
import sys, os, torch, numpy as np, OpenImageIO as oi, time
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad'); sys.path.insert(0, W0 + '/rife/src')
import importlib.util, types
pk = types.ModuleType('vsrife'); pk.__path__ = [W0 + '/rife/src/vsrife']; sys.modules['vsrife'] = pk          # the net alone, without its video-player wrapper
from vsrife.IFNet_HDv3_v4_26 import IFNet
torch.set_grad_enabled(False); torch.set_num_threads(int(os.environ.get('T', 4)))
def load():
    sd = torch.load(W0 + '/rife/flownet_v4.26.pkl', map_location='cpu', weights_only=True); n = IFNet(); n.load_state_dict({k.replace('module.', ''): v for k, v in sd.items() if 'teacher' not in k and 'caltime' not in k}, strict=False); return n.eval()
def rd(f): x = np.nan_to_num(np.asarray(oi.ImageBuf(f).get_pixels(oi.FLOAT))[..., :3]).clip(0, 200); return (x / (1 + x)) ** (1 / 2.2)
def wr(f, y):
    y = np.clip(y, 0, .9985) ** 2.2; x = (y / (1 - y)).astype('f4'); sp = oi.ImageSpec(x.shape[1], x.shape[0], 3, 'half'); sp.attribute('compression', 'dwaa'); b = oi.ImageBuf(sp); b.set_pixels(oi.ROI(0, x.shape[1], 0, x.shape[0], 0, 1, 0, 3), np.ascontiguousarray(x)); b.write(f + '.part.exr'); os.replace(f + '.part.exr', f)
class Mid:
    def __init__(s): s.n = load(); s.g = None
    def __call__(s, a, b, t=.5):
        h, w = a.shape[:2]; H, W = -(-h // 64) * 64, -(-w // 64) * 64; T = lambda x: torch.nn.functional.pad(torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1))[None].astype('f4')), (0, W - w, 0, H - h), mode='replicate')
        if s.g is None or s.g.shape[2:] != (H, W): s.g = torch.cat([torch.linspace(-1, 1, W).view(1, 1, 1, W).expand(-1, -1, H, -1), torch.linspace(-1, 1, H).view(1, 1, H, 1).expand(-1, -1, -1, W)], 1); s.d = torch.tensor([(W - 1.) / 2, (H - 1.) / 2])
        A, B = T(a), T(b); return s.n(A, B, torch.full((1, 1, H, W), t), s.d, s.g, s.n.encode(A), s.n.encode(B))[0].numpy().transpose(1, 2, 0)[:h, :w]
def crisp(y, a, b):
    """the filled-in picture comes out a little soft: give it back exactly as much fine detail as its neighbours have"""
    import cv2; hp = lambda v: v - cv2.GaussianBlur(v, (0, 0), 1.); d = hp(y); k = .5 * (hp(a).std() + hp(b).std()) / max(d.std(), 1e-6); return np.clip(y + d * min(max(k - 1, 0) * 1.05, .6), 0, 1)
if __name__ == '__main__':
    d = sys.argv[1]; up = '--flip' in sys.argv; F = sorted(f for f in os.listdir(d) if f[:4].isdigit() and f.endswith('.exr') and len(f) == 8); I = [int(f[:4]) for f in F]; m = Mid(); t0 = time.time(); n = 0
    for i, j in zip(I, I[1:]):
        if j - i == 2:
            a, b = rd(f'{d}/{i:04d}.exr'), rd(f'{d}/{j:04d}.exr'); y = m(a[::-1], b[::-1])[::-1] if up else m(a, b); wr(f'{d}/{i + 1:04d}.exr', crisp(y, a, b)); n += 1
    print(n, 'pictures filled in', round(time.time() - t0, 1), 's')
