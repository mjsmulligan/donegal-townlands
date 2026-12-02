"""Review crop: photo, trace in red, plot seeds as blue numbers. usage: seedview.py <workdir> <skel.npy> <plot_seeds.csv> x0 y0 x1 y1 out.png [scale]"""
import sys, csv, numpy as np, cv2
S,sk,sd=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4:8]); out=sys.argv[8]; sc=float(sys.argv[9]) if len(sys.argv)>9 else 1.0
k=np.load(f'{S}/{sk}'); o=cv2.imread(f'{S}/orig.png'); t=o[y0:y1,x0:x1].copy(); ys,xs=np.where(k[y0:y1,x0:x1]); t[ys,xs]=(0,0,255)
t=cv2.resize(t,None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC)
for r in csv.DictReader(open(sd)):
    x,y=int(r['x']),int(r['y'])
    if x0<=x<x1 and y0<=y<y1:
        p=(int((x-x0)*sc),int((y-y0)*sc)); cv2.circle(t,p,5,(255,0,0),-1); cv2.putText(t,'#'+r['plot'],(p[0]+7,p[1]+5),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,0,0),2,cv2.LINE_AA)
for gx in range((x0//100+1)*100,x1,100):
    X=int((gx-x0)*sc); cv2.line(t,(X,0),(X,t.shape[0]),(255,200,0),1); cv2.putText(t,str(gx),(X+3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(200,90,0),1)
for gy in range((y0//100+1)*100,y1,100):
    Y=int((gy-y0)*sc); cv2.line(t,(0,Y),(t.shape[1],Y),(255,200,0),1); cv2.putText(t,str(gy),(3,Y-3),cv2.FONT_HERSHEY_SIMPLEX,0.45,(200,90,0),1)
cv2.imwrite(f'{S}/{out}',t)
