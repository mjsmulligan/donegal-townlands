"""Draw an id on every closed shape of the wire frame, on the photo, so printed plot numbers can be matched by eye.
usage: label_shapes.py <workdir> <keep.npy> <shapes.json> <x0> <y0> <x1> <y1> <out.png> [scale]
shapes.json is written the first time (id, area, seed = the point deepest inside the shape)."""
import sys, os, json, numpy as np, cv2
from scipy import ndimage as ndi
S,keep,sj=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4:8]); out=sys.argv[8]; sc=float(sys.argv[9]) if len(sys.argv)>9 else 1.0
k=np.load(f'{S}/{keep}'); d=cv2.dilate(k.astype(np.uint8),np.ones((3,3),np.uint8))>0
lab,n=ndi.label(~d)
if not os.path.exists(sj):
    sizes=ndi.sum(np.ones_like(lab),lab,range(1,n+1)); outside=lab[0,0]; shapes=[]
    for i,sz in enumerate(sizes,1):
        if sz<1500 or i==outside: continue
        m=lab==i; dt=ndi.distance_transform_edt(m); y,x=np.unravel_index(dt.argmax(),dt.shape)
        shapes.append({'id':len(shapes)+1,'label':int(i),'area':int(sz),'seed':[int(x),int(y)]})
    json.dump(shapes,open(sj,'w'))
shapes=json.load(open(sj))
o=cv2.imread(f'{S}/orig.png'); t=o[y0:y1,x0:x1].copy(); ys,xs=np.where(k[y0:y1,x0:x1]); t[ys,xs]=(0,0,255)
t=cv2.resize(t,None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC)
for s in shapes:
    x,y=s['seed']
    if x0<=x<x1 and y0<=y<y1:
        p=(int((x-x0)*sc)-14,int((y-y0)*sc)+5); cv2.putText(t,f"#{s['id']}",p,cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),4,cv2.LINE_AA); cv2.putText(t,f"#{s['id']}",p,cv2.FONT_HERSHEY_SIMPLEX,0.6,(200,0,0),2,cv2.LINE_AA)
cv2.imwrite(f'{S}/{out}',t)
