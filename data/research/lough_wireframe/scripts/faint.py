import sys, numpy as np, cv2
from skimage.filters import apply_hysteresis_threshold
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
S=sys.argv[1]; DENS=float(sys.argv[2])
K=np.ones((3,3),int)
r=np.load(S+'/ridge.npy'); base=np.load(S+'/skel3.npy')
# hatch density: how much ridge texture lies in a window; bog hatching is dense, cultivated ground is not
tex=ndi.gaussian_filter((r>7).astype(np.float32),35)
np.save(S+'/tex.npy',tex)
cult=tex<DENS
m=apply_hysteresis_threshold(r,12,4.5)&cult
m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
sk=skeletonize(m)
# only keep added pieces that touch the base trace and are long enough, after trimming short spurs
def ends_of(a):
    nb=ndi.convolve(a.astype(int),K,mode='constant')-a
    return a&(nb<=1)
def prune_spurs(a,n):
    p=a.copy()
    for _ in range(n): p[ends_of(p)]=False
    cur=p.copy()
    for _ in range(n):
        e=ends_of(cur); cur|=ndi.binary_dilation(e,structure=np.ones((3,3)))&a&~cur
    return cur
sk=prune_spurs(sk,30)
bd=ndi.binary_dilation(base,iterations=4)
new=sk&~bd
lab,n=ndi.label(new,structure=np.ones((3,3)))
touch=ndi.binary_dilation(base,iterations=9)
keep=np.zeros_like(new)
for i in range(1,n+1):
    c=lab==i
    if c.sum()>=70 and (c&touch).any(): keep|=c
print('added px',int(keep.sum()),'cultivated fraction',float(cult.mean()))
np.save(S+'/faint_add.npy',keep)
# view
o=cv2.imread(S+'/orig.png'); ov=o.copy()
ov[ndi.binary_dilation(base)]=(0,0,255); ov[ndi.binary_dilation(keep)]=(0,170,0)
cv2.imwrite(S+'/faint_over.png',ov)
cv2.imwrite(S+'/faint_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
cv2.imwrite(S+'/cult.png',cv2.resize((cult*255).astype(np.uint8),(900,543)))
