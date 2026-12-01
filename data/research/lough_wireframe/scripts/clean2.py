import sys, numpy as np, cv2
from skimage.filters import apply_hysteresis_threshold
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
S=sys.argv[1]; HI,LO=float(sys.argv[2]),float(sys.argv[3]); MINLEN=int(sys.argv[4]); SPUR=int(sys.argv[5]); HOLE=int(sys.argv[6]); BRIDGE=int(sys.argv[7])
K=np.ones((3,3),int)
r=np.load(S+'/ridge.npy')
m=apply_hysteresis_threshold(r,LO,HI)
m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
# fill small enclosed shapes (house squares, garden marks, number loops) so they thin to nothing
holes=ndi.binary_fill_holes(m)&~m
lab,n=ndi.label(holes); sz=ndi.sum(holes,lab,range(1,n+1))
small=np.isin(lab,[i+1 for i,s in enumerate(sz) if s<HOLE])
m=m|small
sk=skeletonize(m)
def ends_of(a):
    nb=ndi.convolve(a.astype(int),K,mode='constant')-a
    return a&(nb<=1)
def prune_spurs(sk,n):
    p=sk.copy()
    for _ in range(n): p[ends_of(p)]=False
    cur=p.copy()
    for _ in range(n):
        e=ends_of(cur); cur|=ndi.binary_dilation(e,structure=np.ones((3,3)))&sk&~cur
    return cur
for _ in range(2): sk=prune_spurs(sk,SPUR)
lab,n=ndi.label(sk,structure=np.ones((3,3))); sizes=ndi.sum(sk,lab,range(1,n+1))
sk=np.isin(lab,[i+1 for i,s in enumerate(sizes) if s>=MINLEN])
# bridge: join each end point to the nearest other skeleton pixel within BRIDGE px
lab,n=ndi.label(sk,structure=np.ones((3,3)))
ey,ex=np.where(ends_of(sk)); out=sk.astype(np.uint8)*255
py,px=np.where(sk)
from scipy.spatial import cKDTree
tree=cKDTree(np.c_[py,px]); joined=0
for y,x in zip(ey,ex):
    idx=tree.query_ball_point([y,x],BRIDGE)
    best=None
    for i in idx:
        yy,xx=py[i],px[i]
        if lab[yy,xx]==lab[y,x] and np.hypot(yy-y,xx-x)<BRIDGE*0.9 and (abs(yy-y)+abs(xx-x))<6: continue
        d=np.hypot(yy-y,xx-x)
        # skip points on the same line close by (the line's own body)
        if lab[yy,xx]==lab[y,x] and d<BRIDGE: continue
        if best is None or d<best[0]: best=(d,yy,xx)
    if best and best[0]>1.5:
        cv2.line(out,(int(x),int(y)),(int(best[2]),int(best[1])),255,1); joined+=1
sk=skeletonize(out>0)
lab,n=ndi.label(sk,structure=np.ones((3,3))); sizes=ndi.sum(sk,lab,range(1,n+1))
sk=np.isin(lab,[i+1 for i,s in enumerate(sizes) if s>=MINLEN])
print('bridged',joined,'skeleton px',int(sk.sum()),'components',int((sizes>=MINLEN).sum()))
np.save(S+'/skel2.npy',sk)
orig=cv2.imread(S+'/orig.png'); d=cv2.dilate(sk.astype(np.uint8),np.ones((3,3),np.uint8))>0
ov=orig.copy(); ov[d]=(0,0,255); cv2.imwrite(S+'/over2.png',ov)
w=np.full(orig.shape[:2],255,np.uint8); w[d]=0
cv2.imwrite(S+'/wire2_small.png',cv2.resize(w,(1800,1086),interpolation=cv2.INTER_AREA))
