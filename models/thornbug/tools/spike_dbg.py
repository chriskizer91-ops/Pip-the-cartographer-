import numpy as np, cv2, json, sys
sys.argv = ['x']; import fit_spikes as FS, sculpt as SC
vis = (FS.rgb * .45).astype(np.uint8); vis[FS.art] = (255, 150, 0)
for nm, prm, mir in SC.spike_list():
    (v, f), _ = SC.spike_mesh(prm, mir)
    for k in FS.VW:
        if k == 'side' and nm.startswith('L'): continue
        m = FS.raster(v, f, k); e = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3))).astype(bool); vis[e] = (0, 200, 255)
        ys, xs = np.nonzero(m)
        if len(ys): cv2.putText(vis, nm, (int(xs.mean()) - 8, int(ys.min()) - 2), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1)
cv2.imwrite('../out/spike_fit.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
