"""Review crop with a 100 px grid: trace in red, loose ends as blue circles.
usage: tile3.py <workdir> <skeleton.npy> x0 y0 x1 y1 out.png [scale]"""
import sys, numpy as np, cv2
from scipy import ndimage as ndi
S=sys.argv[1]; sk=np.load(S+'/'+sys.argv[2]); x0,y0,x1,y1=map(int,sys.argv[3:7]); out=sys.argv[7]; scale=float(sys.argv[8]) if len(sys.argv)>8 else 1.0
o=cv2.imread(S+'/orig.png'); t=o[y0:y1,x0:x1].copy()
ys,xs=np.where(sk[y0:y1,x0:x1]); t[ys,xs]=(0,0,255)
if scale!=1.0: t=cv2.resize(t,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
nb=ndi.convolve(sk.astype(int),np.ones((3,3),int),mode='constant')-sk
ey,ex=np.where(sk&(nb<=1))
for y,x in zip(ey,ex):
    if x0<=x<x1 and y0<=y<y1: cv2.circle(t,(int((x-x0)*scale),int((y-y0)*scale)),9,(255,0,0),2)
for gx in range((x0//100+1)*100,x1,100):
    X=int((gx-x0)*scale); cv2.line(t,(X,0),(X,t.shape[0]),(255,170,0),1); cv2.putText(t,str(gx),(X+3,14),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200,90,0),1,cv2.LINE_AA)
for gy in range((y0//100+1)*100,y1,100):
    Y=int((gy-y0)*scale); cv2.line(t,(0,Y),(t.shape[1],Y),(255,170,0),1); cv2.putText(t,str(gy),(3,Y-3),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200,90,0),1,cv2.LINE_AA)
cv2.imwrite(S+'/'+out,t)
