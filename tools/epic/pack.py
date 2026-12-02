# Packs one epic group from its per-model folders into the game's format.
#   python3 tools/epic/pack.py <group> [--title "..."] [--art "K2 sheet"]
# Reads, for every model listed (in order) in models/<group>/models.txt (one folder name per line):
#   models/<group>/<model>/out/game.npz   names (str array), pos_<n> (N,3 f32 metres), uv_<n> (N,2 f32, 0..1 inside the tile, v up),
#                                         idx_<n> (M,3 int), optional fx_<n> (N,) uint8 per-vertex brightness for additive pieces,
#                                         optional sw_<n> (N,) uint8 sway weight (0 still .. 255 full) for the material's opt.sway
#   models/<group>/<model>/out/tile.png   RGBA, square power of two; alpha = glow mask (255 none .. 55 full); edges already dilated
#   models/<group>/<model>/meta.json      { key, label, make, acts:[...], note, dense, rig:{...}, doc:"one line for the header" }
#   models/<group>/<model>/<model>.js     the make<Thing>() function(s), using the group helpers (see tools/epic/core.js.tmpl)
# Writes models/<group>/<group>.js, <group>.tex.json (atlas webp + mesh blob + rig), out/<group>_atlas.png, and prints the sizes.
import sys, os, json, base64, struct, re, numpy as np, cv2
from PIL import Image
G = sys.argv[1]; args = sys.argv[2:]
def opt(k, d=''):
    return args[args.index(k) + 1] if k in args else d
ROOT = '/home/claude/work/'; GD = ROOT + 'models/' + G + '/'
order = [l.strip() for l in open(GD + 'models.txt') if l.strip() and not l.startswith('#')]
# --only <model>: pack just that one model into models/<group>/<model>/out/test/ (for testing alone, safe beside other helpers)
ONLY = opt('--only')
if ONLY: order = [ONLY]
OUTD = GD + ONLY + '/out/test/' if ONLY else GD
ready = [m for m in order if os.path.exists(GD + m + '/out/game.npz') and os.path.exists(GD + m + '/out/tile.png') and os.path.exists(GD + m + '/meta.json')]
skipped = [m for m in order if m not in ready]
tiles = {m: Image.open(GD + m + '/out/tile.png').convert('RGBA') for m in ready}
# --tile model=size,model=size: shrink a model's tile at pack time (UVs are 0..1 inside the tile, so nothing else changes)
for kv in [s for s in opt('--tile').split(',') if '=' in s]:
    k, v = kv.split('='); v = int(v)
    if k in tiles and tiles[k].width > v: tiles[k] = tiles[k].resize((v, v), Image.LANCZOS)
# shelf-pack the tiles, biggest first, into a width that holds the biggest tile (min 512); tiles keep 0 gap (each is already dilated)
srt = sorted(ready, key=lambda m: -tiles[m].height * 10000 - tiles[m].width)
def shelf(W):
    pl, x, y, sh = {}, 0, 0, 0
    for m in srt:
        t = tiles[m]
        if x + t.width > W: x, y, sh = 0, y + sh, 0
        pl[m] = (x, y, t.width, t.height); x += t.width; sh = max(sh, t.height)
    return pl, y + sh
# try widths from the biggest tile up to 4x it and keep the smallest atlas (ties: the squarer one)
mw = max([256] + [t.width for t in tiles.values()])
best = None
for W in sorted({mw * k for k in (1, 2, 3, 4)} | {max(512, mw)}):
    pl, H = shelf(W)
    if W > 2048 or H > 4096: continue
    key = (W * H, abs(W - H))
    if best is None or key < best[0]: best = (key, W, pl, H)
_, W, place, H = best
atlas = Image.new('RGBA', (W, H), (0, 0, 0, 255))
for m in ready: atlas.paste(tiles[m], place[m][:2])
os.makedirs(OUTD + ('' if ONLY else 'out/'), exist_ok=True); atlas.save(OUTD + ('' if ONLY else 'out/') + G + '_atlas.png')
# mesh blob: 'EPM1', u32 count, then per piece: u16 name length, name, u32 nv, u32 nt, u8 fx, int16 pos*Q, uint16 uv, uint16 idx, [u8 fx]
pieces, rig, tri_of = [], {'posq': 0, 'atlas': [W, H], 'models': {}, 'tiles': {}}, {}
ext = 0
for m in ready:
    z = np.load(GD + m + '/out/game.npz', allow_pickle=True)
    for n in [str(s) for s in z['names']]:
        ext = max(ext, float(np.abs(z['pos_' + n]).max()))
Q = int(min(400, 32767 / max(ext, 1e-6) * .999)); rig['posq'] = Q
blob = bytearray(b'EPM1') + struct.pack('<I', 0); count = 0
metas = {}
for m in ready:
    meta = json.load(open(GD + m + '/meta.json')); metas[m] = meta
    z = np.load(GD + m + '/out/game.npz', allow_pickle=True); x0, y0, w, h = place[m]; tri = 0
    for n in [str(s) for s in z['names']]:
        P = z['pos_' + n].astype(np.float64); U = z['uv_' + n].astype(np.float64); I = z['idx_' + n].astype(np.int64).reshape(-1, 3)
        fx = z['fx_' + n].astype(np.uint8) if ('fx_' + n) in z.files else None
        sw = z['sw_' + n].astype(np.uint8) if ('sw_' + n) in z.files else None
        assert len(P) < 65536, (m, n, 'too many vertices')
        gu = (x0 + np.clip(U[:, 0], 0, 1) * w) / W
        gv = 1 - (y0 + (1 - np.clip(U[:, 1], 0, 1)) * h) / H
        name = (meta['key'] + '.' + n).encode()
        blob += struct.pack('<H', len(name)) + name + struct.pack('<IIB', len(P), len(I), (1 if fx is not None else 0) | (2 if sw is not None else 0))
        blob += np.round(P * Q).clip(-32767, 32767).astype('<i2').tobytes()
        blob += np.round(np.stack([gu, gv], 1) * 65535).clip(0, 65535).astype('<u2').tobytes()
        blob += I.astype('<u2').tobytes()
        if fx is not None: blob += fx.tobytes()
        if sw is not None: blob += sw.tobytes()
        count += 1; tri += len(I)
    tri_of[m] = tri
    rig['models'][meta['key']] = meta.get('rig', {}); rig['tiles'][meta['key']] = place[m]
struct.pack_into('<I', blob, 4, count)
# atlas -> webp, lowering quality until the group fits its page budget
budget = int(opt('--kb', '450')) * 1024; rgba = cv2.cvtColor(np.asarray(atlas), cv2.COLOR_RGBA2BGRA)
for q in [90, 86, 82, 78, 74, 70, 64, 58, 50]:
    ok, webp = cv2.imencode('.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, q])
    total = len(webp) * 4 // 3 + len(blob) * 4 // 3 + len(json.dumps(rig))
    if total < budget: break
tj = {G + '_atlas': 'data:image/webp;base64,' + base64.b64encode(webp.tobytes()).decode(),
      G + '_mesh': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(blob)).decode(),
      G + '_rig': json.dumps(rig, separators=(',', ':'))}
json.dump(tj, open(OUTD + G + '.tex.json', 'w'))
# the group's .js: core helpers + every model's own code + the list
core = open(ROOT + 'tools/epic/core.js.tmpl').read()
GC = G[0].upper() + G[1:]
doc = '\n'.join('   ' + metas[m].get('doc', metas[m]['make'] + '()') for m in ready)
dense = sum(int(metas[m].get('dense', 0)) for m in ready)
core = (core.replace('__MODELDOC__', doc).replace('__TITLE__', opt('--title', G)).replace('__ART__', opt('--art', 'the epic sheets'))
        .replace('__DENSE__', f'{dense:,}').replace('__GU__', G.upper()).replace('__GC__', GC).replace('__G__', G))
body = [core]
for m in ready:
    js = open(GD + m + '/' + m + '.js').read()
    body.append(f'/* ---------------- {metas[m]["label"]} ---------------- */\n' + js.strip() + '\n')
lst = []
def budget_of(m):   # the task card's ceiling (or its aim when it has no ceiling)
    try:
        line = [l for l in open(GD + m + '/TASK.md') if l.startswith('- Triangle aim')][0]
        nums = [int(x.replace(',', '')) for x in re.findall(r'\d[\d,]*', line)]
        return max(nums)
    except Exception: return 1000
for m in ready:
    me = metas[m]
    lst.append("  { key: %s, label: %s, make: %s, get tris() { return %sTris(%sNames(%s)); }, acts: %s,%s\n    note: %s }" % (
        json.dumps(me['key']), json.dumps(me['label']), me['make'], G, G, json.dumps(me['key']), json.dumps(me.get('acts', [])),
        (' walk: true,' if me.get('walk') else '') + (' sunk: true,' if me.get('sunk') else '') + ' budget: %d,' % budget_of(m), json.dumps(me.get('note', ''))))
body.append('const %s_LIST = [\n%s\n];\n' % (G.upper(), ',\n'.join(lst)))
open(OUTD + G + '.js', 'w').write('\n'.join(body))
# clash check against the game's own code
app = open(ROOT + 'src/app.js').read(); gjs = '\n'.join(body)
mine = set(re.findall(r'^(?:function|const|let)\s+([A-Za-z_]\w*)', gjs, re.M))
theirs = set(re.findall(r'^(?:function|const|let)\s+([A-Za-z_]\w*)', app, re.M))
clash = sorted(mine & theirs)
print(f'{G}: {len(ready)} models packed, atlas {W}x{H}, webp q{q} {len(webp)//1024} KB, mesh {len(blob)//1024} KB, tex.json {os.path.getsize(OUTD + G + ".tex.json")//1024} KB, posq {Q}')
for m in ready: print(f'  {metas[m]["key"]:16s} {tri_of[m]:6d} tris  tile {place[m][2]}x{place[m][3]}  dense {int(metas[m].get("dense", 0)):,}')
if skipped: print('  not ready yet:', ', '.join(skipped))
if clash: print('  NAME CLASH with src/app.js:', clash)
