# Read the game's Pip mesh (src/tex.json 'pipmesh', the format readPipMesh() in src/app.js decodes) -> parts with positions in Pip's frame
import json, base64, struct, numpy as np
def load():
    T = json.load(open('/home/claude/work/src/tex.json')); s = T['pipmesh']; a = base64.b64decode(s[s.index(',') + 1:])
    rig = json.loads(T['piprig']); PV = rig['pivots']; n = struct.unpack_from('<I', a, 4)[0]; o = 8; out = {}
    for _ in range(n):
        name = a[o:o + 8].rstrip(b'\0').decode(); o += 8; nv, nt = struct.unpack_from('<II', a, o); o += 8
        pos = np.frombuffer(a, '<i2', nv * 3, o).reshape(-1, 3) / 8192.; o += nv * 6; o += nv * 4
        idx = np.frombuffer(a, '<u2', nt * 3, o).reshape(-1, 3); o += nt * 6
        out[name] = (pos + np.array(PV.get(name, [0, 0, 0])), idx.astype(np.int64))
    return out, PV
if __name__ == '__main__':
    P, PV = load()
    for k, (v, f) in P.items(): print(k, len(f), np.round(v.min(0), 3), np.round(v.max(0), 3))
