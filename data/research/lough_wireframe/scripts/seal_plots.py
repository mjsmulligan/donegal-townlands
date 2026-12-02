"""Find plots that share a closed shape (or leak to the outside) and seal the narrowest neck between them.
usage: seal_plots.py <workdir> <keep.npy> <plot_seeds.csv> <plot_seals.json>
Reads the finished trace, works out which plot seeds share one shape, finds the narrowest neck on the widest path
between two of them and adds a straight seal across it to plot_seals.json (full-photo coordinates). Seals longer than
MAXLEN are only reported, for a hand fix. apply_plot_seals.py draws the seals on the skeleton."""
import sys, csv, json, numpy as np, cv2
from scipy import ndimage as ndi
from skimage.graph import route_through_array
S,keep,seeds,sealf=sys.argv[1:5]; MAXLEN=45
k=np.load(f'{S}/{keep}'); d=cv2.dilate(k.astype(np.uint8),np.ones((3,3),np.uint8))>0
lab,n=ndi.label(~d); out=lab[0,0]
pts={int(r['plot']):(int(r['x']),int(r['y'])) for r in csv.DictReader(open(seeds))}
seals=json.load(open(sealf)) if __import__('os').path.exists(sealf) else []
def lab_at(x,y):
    l=lab[y,x]
    if l==0:
        w=lab[y-8:y+9,x-8:x+9]; v=w[w>0]; l=int(np.bincount(v).argmax()) if len(v) else 0
    return int(l)
groups={}
for p,(x,y) in pts.items(): groups.setdefault(lab_at(x,y),[]).append(p)
todo=[]
for l,ps in groups.items():
    if l==out:
        todo+=[(p,None) for p in ps]
    elif len(ps)>1:
        todo.append((ps[0],ps[1]))            # one pair per shape per pass; later passes take the rest
ty,tx=np.where(k); tree_pts=np.c_[tx,ty]
from scipy.spatial import cKDTree
tree=cKDTree(tree_pts)
added=0; report=[]
for a,b in todo:
    A=pts[a]; B=pts[b] if b else (10,10)
    l=out if b is None else lab_at(*A)
    free=(lab==l); dt=ndi.distance_transform_edt(free)
    def snap(P,r=45):                                    # move a seed to the deepest point of its own shape nearby
        x,y=P; w=dt[max(y-r,0):y+r+1,max(x-r,0):x+r+1]; yy,xx=np.unravel_index(w.argmax(),w.shape); return (max(x-r,0)+int(xx),max(y-r,0)+int(yy))
    A=snap(A)
    if b: B=snap(B)
    cost=np.where(free,1.0/(dt**2+0.5),1e6)
    path,_=route_through_array(cost,(A[1],A[0]),(B[1],B[0]),fully_connected=True,geometric=True)
    path=np.array(path); w=dt[path[:,0],path[:,1]]; m=min(12,len(path)//4); i=m+int(w[m:len(path)-m].argmin()) if b else int(w.argmin()); cy,cx=path[i]
    j0,j1=max(i-12,0),min(i+12,len(path)-1); tg=(path[j1]-path[j0])[::-1].astype(float); tg/=np.hypot(*tg)+1e-9   # (dx,dy)
    R=w[i]*2+10; idx=tree.query_ball_point([cx,cy],R)
    cand=tree_pts[idx]; rel=cand-np.array([cx,cy]); side=np.sign(tg[0]*rel[:,1]-tg[1]*rel[:,0])
    best=None
    for s in (1,-1):
        P=cand[side==s]
        if len(P)==0: continue
        p=P[np.argmin(np.hypot(*(P-[cx,cy]).T))]; Q=cand[side==-s]
        if len(Q)==0: continue
        q=Q[np.argmin(np.hypot(*(Q-p).T))]; L=float(np.hypot(*(q-p)))
        if best is None or L<best[0]: best=(L,p,q)
    tag=f'{a}|{b if b else "outside"}'
    if best is None or best[0]>MAXLEN:
        report.append(f'{tag}: neck at ({cx},{cy}) width {2*w[i]:.0f}px, no short seal'); continue
    L,p,q=best; seal=[int(p[0]),int(p[1]),int(q[0]),int(q[1])]
    if seal in seals: report.append(f'{tag}: seal {seal} already present'); continue
    seals.append(seal); added+=1; report.append(f'{tag}: neck ({cx},{cy}) seal {seal} len {L:.0f}')
json.dump(seals,open(sealf,'w'))
print('\n'.join(report)); print('added',added,'total',len(seals))
