"""Find where the outside leaks into given plot seeds and seal each gap.
usage: seal.py <workdir> <in.npy> <out.npy> x,y [x,y ...]
For each seed the cheapest open path to the outside page is found, its narrowest point (the gap) is sealed with a
straight line between the two nearest trace pixels on either side. Prints each seal so it can be reviewed."""
import sys, json, numpy as np, cv2
from scipy import ndimage as ndi
from skimage.graph import route_through_array
S=sys.argv[1]; sk=np.load(S+'/'+sys.argv[2]).copy(); dst=sys.argv[3]
seeds=[tuple(map(int,a.split(','))) for a in sys.argv[4:]]
H,W=sk.shape; seals=[]
def leaks(seed):
    d3=cv2.dilate(sk.astype(np.uint8),np.ones((3,3),np.uint8))>0
    lab,_=ndi.label(~d3,structure=[[0,1,0],[1,1,1],[0,1,0]])
    return lab[seed[1],seed[0]]==lab[0,0]
for seed in seeds:
    for it in range(12):
        if not leaks(seed): break
        d=ndi.distance_transform_edt(~sk)
        cost=1.0/(np.minimum(d,12)+0.4)**2
        path,_=route_through_array(cost,(seed[1],seed[0]),(5,5),fully_connected=True,geometric=True)
        p=np.array(path); dd=d[p[:,0],p[:,1]]
        # the gap is the narrowest point on the way out, ignoring the first 30 px and the page edge
        idx=np.argmin(dd[30:-30])+30; ny,nx=p[idx]
        # nearest trace pixels around the neck, one on each side
        ys,xs=np.where(sk[max(0,ny-40):ny+41,max(0,nx-40):nx+41]); ys=ys+max(0,ny-40); xs=xs+max(0,nx-40)
        dist=np.hypot(ys-ny,xs-nx); a=int(np.argmin(dist)); ay,ax=ys[a],xs[a]
        v=np.array([ay-ny,ax-nx],float)
        ok=np.where((np.hypot(ys-ay,xs-ax)>6))[0]
        best=None
        for j in ok:
            w=np.array([ys[j]-ny,xs[j]-nx],float)
            if np.dot(v,w)<0 and (best is None or dist[j]<dist[best]): best=j
        if best is None: best=ok[int(np.argmin(dist[ok]))]
        by,bx=ys[best],xs[best]
        cv2.line(m:=np.zeros(sk.shape,np.uint8),(int(ax),int(ay)),(int(bx),int(by)),1,1); sk|=m>0
        seals.append({'seed':seed,'neck':[int(nx),int(ny)],'line':[int(ax),int(ay),int(bx),int(by)],'gap_px':round(float(np.hypot(ax-bx,ay-by)),1)})
        print(seed,'neck',(int(nx),int(ny)),'seal',seals[-1]['line'],'len',seals[-1]['gap_px'])
    print(seed,'sealed' if not leaks(seed) else 'STILL LEAKS')
np.save(S+'/'+dst,sk); json.dump(seals,open(S+'/seals.json','w'))
