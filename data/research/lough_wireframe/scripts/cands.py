import sys, json, numpy as np, cv2
from skimage.filters import apply_hysteresis_threshold
from skimage.morphology import skeletonize
from skimage.transform import probabilistic_hough_line
from scipy import ndimage as ndi
S=sys.argv[1]
strict=np.load(S+'/skel2_strict.npy')
r=np.load(S+'/ridge.npy')
m=apply_hysteresis_threshold(r,14,4)
sk=skeletonize(m)
near=ndi.distance_transform_edt(~strict)           # distance to the strict trace
segs=probabilistic_hough_line(sk,threshold=10,line_length=110,line_gap=7,rng=np.random.default_rng(1))
cands=[]
for (x0,y0),(x1,y1) in segs:
    n=int(np.hypot(x1-x0,y1-y0)); 
    if n<110: continue
    xs=np.linspace(x0,x1,n).astype(int); ys=np.linspace(y0,y1,n).astype(int)
    d=near[ys,xs]
    if (d>7).mean()<0.7: continue                  # mostly already traced
    # straightness check against the ridge: the segment must sit on a continuous ridge, not on hatching
    rv=r[ys,xs]; 
    if (rv>4).mean()<0.85: continue
    cands.append([int(x0),int(y0),int(x1),int(y1)])
# merge near-duplicates
out=[]
for c in cands:
    dup=False
    for o in out:
        if max(abs(c[0]-o[0])+abs(c[1]-o[1]),abs(c[2]-o[2])+abs(c[3]-o[3]))<25 or max(abs(c[0]-o[2])+abs(c[1]-o[3]),abs(c[2]-o[0])+abs(c[3]-o[1]))<25: dup=True;break
    if not dup: out.append(c)
print(len(segs),'hough segs ->',len(out),'candidates')
json.dump(out,open(S+'/cands.json','w'))
orig=cv2.imread(S+'/orig.png'); ov=orig.copy()
d=cv2.dilate(strict.astype(np.uint8),np.ones((3,3),np.uint8))>0; ov[d]=(0,0,255)
for i,(x0,y0,x1,y1) in enumerate(out):
    cv2.line(ov,(x0,y0),(x1,y1),(255,0,0),4)
    cv2.putText(ov,str(i),((x0+x1)//2+6,(y0+y1)//2-6),cv2.FONT_HERSHEY_SIMPLEX,1.1,(255,0,0),3,cv2.LINE_AA)
cv2.imwrite(S+'/cand_over.png',ov)
cv2.imwrite(S+'/cand_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
