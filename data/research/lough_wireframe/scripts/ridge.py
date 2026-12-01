import sys, numpy as np, cv2
from skimage.filters import sato
from skimage.morphology import skeletonize, remove_small_objects
S=sys.argv[1]
im=cv2.imread('/mnt/user-data/attachments/1977d7df-afcd-57d1-a37b-22918d60f6e0/623cb2af-image.webp',cv2.IMREAD_UNCHANGED)
if im.shape[2]==4:
    a=im[...,3:]/255.0; im=(im[...,:3]*a+255*(1-a)).astype(np.uint8)
print(im.shape)
cv2.imwrite(S+'/orig.png',im)
# darkness relative to a large-scale background: removes washes
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
bg=cv2.GaussianBlur(g,(0,0),18)
dark=np.clip(bg-g,0,None)
# colour line cue: chroma against local chroma (red/orange/yellow boundary inks)
chroma=np.hypot(lab[...,1]-128,lab[...,2]-128)
cbg=cv2.GaussianBlur(chroma,(0,0),18)
cue=dark+0.6*np.clip(chroma-cbg,0,None)
r=sato(cue,sigmas=[1.5,2.0,2.5],black_ridges=False)
np.save(S+'/ridge.npy',r.astype(np.float32))
v=(r/np.percentile(r,99.7)).clip(0,1)
cv2.imwrite(S+'/ridge.png',(255-v*255).astype(np.uint8))
print('ridge pctl',[float(np.percentile(r,p)) for p in (50,90,95,99,99.7)])
