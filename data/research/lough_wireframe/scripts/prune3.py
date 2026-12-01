import sys, numpy as np, cv2
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
S=sys.argv[1]; N=int(sys.argv[2])
K=np.ones((3,3),int)
sk=np.load(S+'/skel2_strict.npy')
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
a=prune_spurs(sk,N)
lab,n=ndi.label(a,structure=np.ones((3,3))); sz=ndi.sum(a,lab,range(1,n+1))
a=np.isin(lab,[i+1 for i,s in enumerate(sz) if s>=250])
np.save(S+'/skel3.npy',a); print('px',int(sk.sum()),'->',int(a.sum()))
