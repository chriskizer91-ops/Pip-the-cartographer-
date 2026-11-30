import sys; sys.path.insert(0,'/home/claude/work/tools')
import numpy as np, cv2, render as R
d=np.load('/home/claude/work/out2/head_dense.npz'); v=d['v']; f=d['f']; n=R.vnormals(v,f)
col=d['col'] if 'col' in d else None
ims=[]
for yaw in [0,.6,np.pi/2,2.5,np.pi]:
    im,_=R.splat(v,R.shade(n,yaw) if col is None else col,yaw,ppu=300,size=(430,430),center=(0,.6),k=3); ims.append(im)
im,_=R.splat(v,R.shade(n,0) if col is None else col,0,ppu=300,size=(430,430),center=(0,0),pitch=np.pi/2*.999,k=3); ims.append(im)
cv2.imwrite('/home/claude/work/out2/head_dense_views.png',cv2.cvtColor(np.hstack(ims),cv2.COLOR_RGB2BGR))
