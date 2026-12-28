"""Reads a GLB into numpy arrays (positions, uvs, colours, joints, weights, indices, materials, pictures)."""
import json, struct, io
import numpy as np
from PIL import Image

KIND = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n]); self.bin = b[20 + n + 8:]

    def view(self, i):
        v = self.j['bufferViews'][i]; o = v.get('byteOffset', 0); return self.bin[o:o + v['byteLength']], v.get('byteStride')

    def acc(self, i, raw=False):
        a = self.j['accessors'][i]; d, stride = self.view(a['bufferView']); t = np.dtype(KIND[a['componentType']]); w = WIDE[a['type']]; o = a.get('byteOffset', 0)
        if stride and stride != t.itemsize * w:
            x = np.stack([np.frombuffer(d, t, w, o + k * stride) for k in range(a['count'])])
        else:
            x = np.frombuffer(d, t, a['count'] * w, o).reshape(-1, w)
        if a.get('normalized') and not raw:
            x = np.maximum(x.astype('f4') / {'u1': 255, 'u2': 65535, 'i1': 127, 'i2': 32767}[t.kind + str(t.itemsize)], -1)
        return x

    def image(self, i=0):
        return Image.open(io.BytesIO(self.view(self.j['images'][i]['bufferView'])[0]))

    def world(self):
        """every node's matrix in the model's own space"""
        N = self.j['nodes']; out = [None] * len(N)
        def mat(n):
            if 'matrix' in n: return np.array(n['matrix'], 'f8').reshape(4, 4).T
            m = np.eye(4); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(s)
            m[:3, 3] = n.get('translation', [0, 0, 0]); return m
        def walk(i, p): out[i] = p @ mat(N[i]); [walk(c, out[i]) for c in N[i].get('children', [])]
        for r in self.j['scenes'][self.j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
        return out

    def prims(self):
        """(material, world matrix, {attribute: array}, triangles) for each drawn piece"""
        W = self.world()
        for i, n in enumerate(self.j['nodes']):
            if 'mesh' not in n: continue
            for p in self.j['meshes'][n['mesh']]['primitives']:
                A = {k: self.acc(v, raw=k == 'JOINTS_0') for k, v in p['attributes'].items()}
                T = self.acc(p['indices']).reshape(-1, 3).astype('i8') if 'indices' in p else np.arange(len(A['POSITION'])).reshape(-1, 3)
                yield self.j['materials'][p['material']], W[i], A, T
