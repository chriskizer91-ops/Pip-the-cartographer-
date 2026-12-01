import cv2, sys, numpy as np
# usage: gridcrop.py img x0 y0 x1 y1 scale out [step]
p,x0,y0,x1,y1,sc,out=sys.argv[1:8]; x0,y0,x1,y1=map(int,(x0,y0,x1,y1)); sc=float(sc); step=int(sys.argv[8]) if len(sys.argv)>8 else 50
im=cv2.imread(p)[y0:y1,x0:x1]; im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_NEAREST)
for x in range((x0//step+1)*step,x1,step):
    X=int((x-x0)*sc); cv2.line(im,(X,0),(X,im.shape[0]),(255,255,255),1); cv2.putText(im,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,.4,(0,0,0),2); cv2.putText(im,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,.4,(255,255,255),1)
for y in range((y0//step+1)*step,y1,step):
    Y=int((y-y0)*sc); cv2.line(im,(0,Y),(im.shape[1],Y),(255,255,255),1); cv2.putText(im,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,.4,(0,0,0),2); cv2.putText(im,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,.4,(255,255,255),1)
cv2.imwrite(out,im)
