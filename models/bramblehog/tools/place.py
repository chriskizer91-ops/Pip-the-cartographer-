# Place every drawn thorn and leaf ONCE on the 3D model. Each view's blobs are lifted onto the dense hull (interior blobs: the surface
# under the blob's centre; rim thorns: in the outline's plane, base on the outline, tip where the drawing's tip is), then the same
# thorn/leaf seen from several views is merged (bases closer than ~0.11 units). The side view's flank items are mirrored to the
# right flank (no drawing shows it face-on). Output: out/parts.json
import numpy as np, json, sys, os
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
F32 = np.float32
B = json.load(open(V.ME + 'out/blobs.json')); Hh = np.load(V.ME + 'out/hull.npz')
SH = (887, 1774)
def prep(v, f):
    n = G.vnormals(v, f); return dict(v=v, n=n, tree=cKDTree(v))
HB = prep(Hh['body_v'], Hh['body_f']); HL = prep(Hh['ball_v'], Hh['ball_f'])
def surf_at(H, vw, u, v):
    """front-most hull point under pixel (u, v) of this view, or None"""
    pu, pv, d = G.project(H['v'], vw); sel = (np.abs(pu - u) < 1.5) & (np.abs(pv - v) < 1.5)
    if not sel.any(): return None
    i = np.nonzero(sel)[0][np.argmax(d[sel])]; return i
def rim_at(H, vw, u, v):
    """hull vertex on the outline nearest pixel (u, v): its normal is square to the view direction"""
    pu, pv, d = G.project(H['v'], vw); nd = np.abs(H['n'] @ G.vdir(vw)); sel = nd < .25
    idx = np.nonzero(sel)[0]; j = np.argmin(np.hypot(pu[idx] - u, pv[idx] - v)); return idx[j], float(d[idx[j]])
def pca(px):
    p = np.array(px, np.float64); c = p.mean(0); w, e = np.linalg.eigh(np.cov((p - c).T)); return c, np.sqrt(np.maximum(w, 1e-6)), e
def lift(H, vw, blobs, grp, s=1.):
    th, lv = [], []
    S = V.S * vw['k']; dv = G.vdir(vw)
    for b in blobs:
        if b['kind'] == 'thorn':
            if b['rim'] > .5:
                if b['tip'][1] > 386 and grp == 'body': continue       # leg and coat-hem scraps at the bottom
                if b['tip'][1] > 788 and grp == 'ball': continue
                i, dep = rim_at(H, vw, b['u'], b['v']); base = H['v'][i]
                tip = G.unproject(np.float32(b['tip'][0]), np.float32(b['tip'][1]), np.float32(dep), vw)
                ax = tip - base; L = float(np.linalg.norm(ax))
                if L * S < 9: continue                                    # a bump, not a thorn
                th.append(dict(base=base, ax=ax / L, L=L, r=float(np.clip(b['base_w'] / S / 2, .035, .075)), rim=True, view=vw['name'], n=H['n'][i]))
            else:
                i = surf_at(H, vw, b['u'], b['v'])
                if i is None: continue
                if float(H['n'][i] @ dv) < .35: continue                 # seen too edge-on to place well
                th.append(dict(base=H['v'][i], ax=H['n'][i], L=None, r=float(np.clip(np.sqrt(b['area'] / np.pi) / S * .85, .035, .07)), rim=False, view=vw['name'], n=H['n'][i]))
        else:
            c, sd, e = pca(b['px'])
            i = surf_at(H, vw, c[0], c[1]); rim = b['rim'] > .3 or i is None
            if rim:
                i, dep = rim_at(H, vw, c[0], c[1]); p = G.unproject(np.float32(c[0]), np.float32(c[1]), np.float32(dep), vw); n = dv.copy()
            else: p = H['v'][i]; n = H['n'][i]
            nd = max(.45, float(abs(n @ dv)))
            # long axis: the blob's main axis lifted into the leaf's plane
            a2 = e[:, 1]; t = G.unproject(np.float32(c[0] + a2[0] * 10), np.float32(c[1] + a2[1] * 10), np.float32(0), vw) - G.unproject(np.float32(c[0]), np.float32(c[1]), np.float32(0), vw)
            t = t - n * (t @ n); t /= np.linalg.norm(t)
            lv.append(dict(c=p, n=n, t=t, L=float(sd[1] * 3.6 / S), W=float(sd[0] * 3.6 / S / nd), rim=bool(rim), view=vw['name'], area=b['area']))
    return th, lv
def merge(items, key, tol):
    out = []
    for it in sorted(items, key=lambda x: (not x.get('rim', False), -x.get('area', 0))):
        for o in out:
            if np.linalg.norm(o[key] - it[key]) < tol: o['m'].append(it); break
        else: it = dict(it); it['m'] = [dict(it)]; out.append(it)
    return out
if __name__ == '__main__':
    TH, LV = [], []
    for nm in ('front', 'q1', 'side', 'q3', 'back'):
        t, l = lift(HB, G.ALLV[nm], B[nm], 'body'); TH += t; LV += l; print(nm, 'thorns', len(t), 'leaves', len(l))
    # mirror the side view's flank (the creature's left, +x) onto the right flank
    for it in [x for x in TH + LV if x['view'] == 'side' and not x.get('rim')]:
        m = dict(it); key = 'base' if 'base' in it else 'c'; M = np.array([-1, 1, 1], F32)
        for k in ('base', 'ax', 'n', 'c', 't'):
            if k in m: m[k] = m[k] * M
        m['view'] = 'sideM'; (TH if key == 'base' else LV).append(m)
    th = merge(TH, 'base', float(os.environ.get('TH_TOL', .11))); lv = merge(LV, 'c', .16)
    rimL = [x['L'] for x in th if x['L']]; Lmed = float(np.median(rimL)); print('rim thorn length median %.3f' % Lmed)
    thorns = []
    for o in th:
        rims = [m for m in o['m'] if m['rim']]
        base = np.mean([m['base'] for m in o['m']], 0); i = HB['tree'].query(base)[1]; base = HB['v'][i]; n = HB['n'][i]
        if rims: ax = np.mean([m['ax'] for m in rims], 0); L = float(np.mean([m['L'] for m in rims])); r = float(np.mean([m['r'] for m in rims]))
        else: ax = n; L = Lmed * .85; r = float(np.mean([m['r'] for m in o['m']]))
        ax = ax / np.linalg.norm(ax)
        if ax @ n < .35: ax = ax + n * (.35 - ax @ n); ax /= np.linalg.norm(ax)      # thorns stand out of the coat
        thorns.append(dict(grp='body', base=base.tolist(), ax=ax.tolist(), L=L, r=r, views=[m['view'] for m in o['m']]))
    # check every thorn against all five drawings: where it would face the camera, is a thorn drawn there? where it would stick out
    # of the outline, does the drawing's outline stick out there? Thorns the drawings contradict more than they support are dropped
    # (the drawings put thorns densely on every outline but sparsely on the faces they show, so a few rim-only thorns must go)
    O = np.load(V.ME + 'out/outlines.npz'); from scipy import ndimage as ndi
    keep = []
    for t_ in thorns:
        base = np.array(t_['base'], F32); ax = np.array(t_['ax'], F32); tip = base + ax * t_['L']; sup = 0.; con = 0.
        for nm in ('front', 'q1', 'side', 'q3', 'back'):
            vw = G.ALLV[nm]; dv = G.vdir(vw); nd = float(ax @ dv)
            ub, vb, _ = G.project(base[None], vw); ut, vt, _ = G.project(tip[None], vw)
            if nd > .42:
                if float(base @ dv) < 0: continue
                cs = [(b['u'], b['v']) for b in B[nm] if b['kind'] == 'thorn'] + [tuple(b['tip']) for b in B[nm] if b['kind'] == 'thorn' and b.get('tip')]
                dmin = min(np.hypot(ub[0] - a, vb[0] - b) for a, b in cs) if cs else 99
                if dmin < 22: sup += 1
                else: con += 1
            elif abs(nd) < .3:
                pr = O[nm + '_prot']; x, y = int(round(float(ut[0]))), int(round(float(vt[0])))
                win = pr[max(0, y - 7):y + 8, max(0, x - 7):x + 8]
                if win.any(): sup += 1
                elif not O[nm][min(886, max(0, y)), min(1773, max(0, x))]: con += .5
        t_['sup'] = sup; t_['con'] = con
        if sup > con or (sup == con and sup >= 2): keep.append(t_)
    print('thorn check: kept', len(keep), 'of', len(thorns)); thorns = keep
    leaves = []
    for o in lv:
        best = max(o['m'], key=lambda m: m['area'] * (1 if not m['rim'] else 1.5))
        leaves.append(dict(grp='body', c=best['c'].tolist(), n=best['n'].tolist(), t=best['t'].tolist(), L=best['L'], W=best['W'], rim=best['rim'], view=best['view'], views=[m['view'] for m in o['m']]))
    print('body: thorns', len(thorns), 'leaves', len(leaves))
    # ---- the ball: its own drawing for the near side; the back drawing's thorns and leaves for the far side
    t1, l1 = lift(HL, G.ALLV['ball'], B['ball'], 'ball')
    t2, l2 = lift(HL, G.ALLV['ballB'], [b for b in B['back'] if b['rim'] < .3], 'ball')
    th = merge(t1 + t2, 'base', .11); lv = merge(l1 + l2, 'c', .16)
    rimL = [x['L'] for x in th if x['L']]; LmB = float(np.median(rimL))
    for o in th:
        rims = [m for m in o['m'] if m['rim']]
        base = np.mean([m['base'] for m in o['m']], 0); i = HL['tree'].query(base)[1]; base = HL['v'][i]; n = HL['n'][i]
        if rims: ax = np.mean([m['ax'] for m in rims], 0); L = float(np.mean([m['L'] for m in rims])); r = float(np.mean([m['r'] for m in rims]))
        else: ax = n; L = LmB * .85; r = float(np.mean([m['r'] for m in o['m']]))
        ax = ax / np.linalg.norm(ax)
        if ax @ n < .35: ax = ax + n * (.35 - ax @ n); ax /= np.linalg.norm(ax)
        thorns.append(dict(grp='ball', base=base.tolist(), ax=ax.tolist(), L=L, r=r, views=[m['view'] for m in o['m']]))
    for o in lv:
        best = max(o['m'], key=lambda m: m['area'])
        leaves.append(dict(grp='ball', c=best['c'].tolist(), n=best['n'].tolist(), t=best['t'].tolist(), L=best['L'], W=best['W'], rim=best['rim'], view=best['view'], views=[m['view'] for m in o['m']]))
    print('ball: thorns', sum(t['grp'] == 'ball' for t in thorns), 'leaves', sum(l['grp'] == 'ball' for l in leaves), 'rim len %.3f' % LmB)
    json.dump(dict(thorns=thorns, leaves=leaves), open(V.ME + 'out/parts.json', 'w'), indent=0)
    for l in leaves: print('  leaf', l['grp'], np.round(l['c'], 2), 'L %.2f W %.2f' % (l['L'], l['W']), l['views'])
