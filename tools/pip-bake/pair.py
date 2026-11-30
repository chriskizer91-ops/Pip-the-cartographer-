# side-by-side of one view: model (left, from cmp2's last full-res shots) vs reference, same scale. usage: pair.py viewIndex out.png [y0 y1 units]
import sys, numpy as np
from PIL import Image
i=int(sys.argv[1]); out=sys.argv[2]; ya=float(sys.argv[3]) if len(sys.argv)>3 else -0.05; yb=float(sys.argv[4]) if len(sys.argv)>4 else 2.75
YAWS=[0,0.55,1.5708,2.5,3.1416]; REFX=[208,548,880,1218,1569]
im=Image.open(f'/home/claude/work/out2/c2_{YAWS[i]:.2f}.png').convert('RGB'); ppu=im.height/(2*18*0.10510424)
ref=Image.open('/home/claude/work/refs/batch2/body_turnaround_b.png').convert('RGB'); k=ppu/223
hw=0.85
m=im.crop((int(im.width/2-hw*ppu), int(im.height/2-(yb-1.45)*ppu), int(im.width/2+hw*ppu), int(im.height/2-(ya-1.45)*ppu)))
r=ref.crop((int(REFX[i]-hw*223), int(752-yb*223), int(REFX[i]+hw*223), int(752-ya*223))).resize(m.size, Image.NEAREST)
S=Image.new('RGB',(m.width*2+6,m.height),(255,255,255)); S.paste(m,(0,0)); S.paste(r,(m.width+6,0)); S.save(out); print(S.size)
