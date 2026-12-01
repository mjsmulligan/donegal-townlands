"""Close small gaps: extend each loose end along its own direction until it touches another line.
usage: extend.py <workdir> <in.npy> <out.npy> [max_len=60]"""
import sys, numpy as np, cv2
from scipy import ndimage as ndi
S=sys.argv[1]; src=sys.argv[2]; dst=sys.argv[3]; L=int(sys.argv[4]) if len(sys.argv)>4 else 60
K=np.ones((3,3),int)
sk=np.load(S+'/'+src).copy()
def ends_of(a):
    nb=ndi.convolve(a.astype(int),K,mode='constant')-a
    return a&(nb<=1)
H,W=sk.shape
ey,ex=np.where(ends_of(sk))
lab,n=ndi.label(sk,structure=np.ones((3,3)))
out=sk.astype(np.uint8)
added=[]
for y,x in zip(ey,ex):
    # walk back along the line ~18 px to get the direction
    path=[(y,x)]; seen={(y,x)}
    cur=(y,x)
    for _ in range(18):
        nxt=None
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                p=(cur[0]+dy,cur[1]+dx)
                if p in seen or not(0<=p[0]<H and 0<=p[1]<W): continue
                if sk[p]: nxt=p; break
            if nxt: break
        if not nxt: break
        seen.add(nxt); path.append(nxt); cur=nxt
    if len(path)<10: continue
    d=np.array([y-path[-1][0],x-path[-1][1]],float); d/=np.hypot(*d)+1e-9
    own=set(path)
    # also treat the whole own line within 30 px of the end as own
    hit=None
    for t in range(4,L+1):
        yy=int(round(y+d[0]*t)); xx=int(round(x+d[1]*t))
        if not(0<=yy<H and 0<=xx<W): break
        # look at a 3x3 neighbourhood for a skeleton pixel that is not on our own tail
        win=sk[max(0,yy-1):yy+2,max(0,xx-1):xx+2]
        if win.any():
            ys,xs=np.where(win)
            cand=[(ys[i]+max(0,yy-1),xs[i]+max(0,xx-1)) for i in range(len(ys))]
            if any(c not in own and np.hypot(c[0]-y,c[1]-x)>6 for c in cand):
                if lab[cand[0]]!=lab[y,x] or t>14:
                    hit=(yy,xx); break
    if hit:
        cv2.line(out,(int(x),int(y)),(hit[1],hit[0]),1,1); added.append((int(x),int(y),hit[1],hit[0]))
res=out>0
np.save(S+'/'+dst,res)
print('ends',len(ey),'extended',len(added))
import json; json.dump(added,open(S+'/extend_added.json','w'))
