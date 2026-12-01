import sys, numpy as np, cv2
from skimage.filters import sato, apply_hysteresis_threshold
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
S=sys.argv[1]; HI=float(sys.argv[2]); LO=float(sys.argv[3]); MINL=int(sys.argv[4]); DENS=float(sys.argv[5])
K=np.ones((3,3),int)
o=cv2.imread(S+'/orig.png'); g=cv2.cvtColor(o,cv2.COLOR_BGR2GRAY).astype(np.float32)
gs=cv2.GaussianBlur(g,(0,0),0.8)
cue=np.clip(cv2.GaussianBlur(g,(0,0),9)-gs,0,None)
r=sato(cue,sigmas=[1.0,1.4],black_ridges=False)
np.save(S+'/ridge_thin.npy',r.astype(np.float32))
print('thin ridge pctl',[round(float(np.percentile(r,p)),2) for p in (50,90,95,98,99)])
base=np.load(S+'/skel3.npy')
tex=ndi.gaussian_filter((r>HI*0.8).astype(np.float32),30)   # hatch density at the thin scale
cult=tex<DENS
m=apply_hysteresis_threshold(r,HI,LO)&cult
m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
sk=skeletonize(m)
def ends_of(a):
    nb=ndi.convolve(a.astype(int),K,mode='constant')-a
    return a&(nb<=1)
def prune(a,n):
    p=a.copy()
    for _ in range(n): p[ends_of(p)]=False
    cur=p.copy()
    for _ in range(n):
        e=ends_of(cur); cur|=ndi.binary_dilation(e,structure=np.ones((3,3)))&a&~cur
    return cur
sk=prune(sk,18)
new=sk&~ndi.binary_dilation(base,iterations=5)
lab,n=ndi.label(new,structure=np.ones((3,3)))
touch=ndi.binary_dilation(base,iterations=10)
keep=np.zeros_like(new)
for i in range(1,n+1):
    c=lab==i
    if c.sum()>=MINL: keep|=c
np.save(S+'/thin_add.npy',keep); print('added px',int(keep.sum()),'cult frac',round(float(cult.mean()),2))
ov=o.copy(); ov[ndi.binary_dilation(base)]=(0,0,255); ov[ndi.binary_dilation(keep)]=(0,170,0)
cv2.imwrite(S+'/thin_over.png',ov); cv2.imwrite(S+'/thin_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
