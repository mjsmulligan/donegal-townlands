"""Clip the trace to the townland and write the transparent wire frame.
usage: finish.py <workdir> <skeleton.npy> <out_prefix> [gap_px=15]
The townland is everything the outer line encloses; line stubs outside it (roads running off the map) are dropped."""
import sys, numpy as np, cv2
from scipy import ndimage as ndi
S=sys.argv[1]; sk=np.load(S+'/'+sys.argv[2]); pre=sys.argv[3]
K=int(sys.argv[4]) if len(sys.argv)>4 else 15      # channels and gaps up to about K px are ignored when finding the outside
d=cv2.dilate(sk.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(K,K)))>0
lab,n=ndi.label(~d,structure=[[0,1,0],[1,1,1],[0,1,0]])
ext=lab==lab[0,0]                                         # the page outside the townland
inside=~ext                                               # townland plus the lines
inside=ndi.binary_opening(inside,iterations=1)
inside=ndi.binary_fill_holes(inside)
# keep the biggest piece
l2,n2=ndi.label(inside); sz=ndi.sum(inside,l2,range(1,n2+1)); inside=l2==(1+int(np.argmax(sz)))
# an interior mask that excludes the thin protruding stubs: open with a large disk, then grow back a little
disk=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31))
core=cv2.morphologyEx(inside.astype(np.uint8),cv2.MORPH_OPEN,disk)>0
core=cv2.dilate(core.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(27,27)))>0
keep=sk&core
l3,n3=ndi.label(keep,structure=np.ones((3,3))); s3=ndi.sum(keep,l3,range(1,n3+1))
keep=np.isin(l3,[i+1 for i,s in enumerate(s3) if s>=40])
np.save(S+'/'+pre+'_keep.npy',keep); np.save(S+'/'+pre+'_core.npy',core)
print('trace px',int(sk.sum()),'-> kept',int(keep.sum()),'townland area px',int(core.sum()))
o=cv2.imread(S+'/orig.png'); ov=o.copy(); ov[cv2.dilate(keep.astype(np.uint8),np.ones((3,3),np.uint8))>0]=(0,0,255)
cnt=cv2.findContours(core.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
cv2.drawContours(ov,cnt,-1,(255,0,0),3)
cv2.imwrite(S+'/'+pre+'_check_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
ys,xs=np.where(keep); x0,x1,y0,y1=xs.min()-12,xs.max()+12,ys.min()-12,ys.max()+12
line=cv2.dilate(keep.astype(np.uint8)*255,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))   # about 3 px wide
line=cv2.GaussianBlur(line,(0,0),0.8)[y0:y1,x0:x1]
rgba=np.zeros(line.shape+(4,),np.uint8); rgba[...,0:3]=(40,40,40); rgba[...,3]=line
cv2.imwrite(S+'/'+pre+'.png',rgba,[cv2.IMWRITE_PNG_COMPRESSION,9]); print('wire frame',rgba.shape[1],'x',rgba.shape[0],'offset',x0,y0)
w=np.full(line.shape+(3,),255,np.uint8); w[line>128]=(30,30,30); cv2.imwrite(S+'/'+pre+'_white_small.png',cv2.resize(w,(w.shape[1]//2,w.shape[0]//2),interpolation=cv2.INTER_AREA))
