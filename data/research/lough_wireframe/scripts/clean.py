import sys, numpy as np, cv2
from skimage.filters import apply_hysteresis_threshold
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
S=sys.argv[1]; HI=float(sys.argv[2]); LO=float(sys.argv[3]); MINLEN=int(sys.argv[4]); SPUR=int(sys.argv[5])
r=np.load(S+'/ridge.npy')
m=apply_hysteresis_threshold(r,LO,HI)
m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
sk=skeletonize(m>0)
K=np.ones((3,3),int)
def prune(sk,n):
    sk=sk.copy()
    for _ in range(n):                       # remove end points n times (shortens every spur by n)
        nb=ndi.convolve(sk.astype(int),K,mode='constant')-sk
        ends=sk&(nb<=1)
        sk[ends]=False
    return sk
def regrow(orig,pruned,n):
    # grow back the ends of the long lines (not the spurs) by conditional dilation n times
    cur=pruned.copy()
    for _ in range(n):
        nb=ndi.convolve(cur.astype(int),K,mode='constant')-cur
        ends=cur&(nb<=1)
        grow=ndi.binary_dilation(ends,structure=np.ones((3,3)))&orig&~cur
        cur|=grow
    return cur
p=prune(sk,SPUR); sk2=regrow(sk,p,SPUR)
lab,n=ndi.label(sk2,structure=np.ones((3,3)))
sizes=ndi.sum(sk2,lab,range(1,n+1))
keep=np.isin(lab,[i+1 for i,s in enumerate(sizes) if s>=MINLEN])
print('components',n,'kept',int(sum(s>=MINLEN for s in sizes)),'skeleton px',int(keep.sum()))
np.save(S+'/skel.npy',keep)
orig=cv2.imread(S+'/orig.png')
ov=orig.copy(); ys,xs=np.where(cv2.dilate(keep.astype(np.uint8),np.ones((3,3),np.uint8))>0); ov[ys,xs]=(0,0,255)
cv2.imwrite(S+'/over.png',ov)
cv2.imwrite(S+'/over_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
w=np.full(orig.shape[:2],255,np.uint8); w[cv2.dilate(keep.astype(np.uint8),np.ones((3,3),np.uint8))>0]=0
cv2.imwrite(S+'/wire_small.png',cv2.resize(w,(1800,1086),interpolation=cv2.INTER_AREA))
