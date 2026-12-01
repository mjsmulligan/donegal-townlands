import sys, json, numpy as np, cv2
from scipy import ndimage as ndi
S=sys.argv[1]; skf=sys.argv[2]; out=sys.argv[3]
sk=np.load(S+'/'+skf)
d=cv2.dilate(sk.astype(np.uint8),np.ones((3,3),np.uint8),iterations=1)>0
lab,n=ndi.label(~d,structure=[[0,1,0],[1,1,1],[0,1,0]])
H,W=lab.shape
border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))
sizes=ndi.sum(np.ones_like(lab),lab,range(1,n+1))
regs=[i for i in range(1,n+1) if i not in border and sizes[i-1]>=600]
print('regions',len(regs))
o=cv2.imread(S+'/orig.png'); ov=o.copy()
rng=np.random.default_rng(3)
info=[]
for k,i in enumerate(regs,1):
    m=lab==i
    col=rng.integers(80,255,3)
    ov[m]=(0.55*ov[m]+0.45*col).astype(np.uint8)
    cy,cx=ndi.center_of_mass(m)
    dist=ndi.distance_transform_edt(m); y,x=np.unravel_index(dist.argmax(),dist.shape)
    info.append({'id':k,'x':int(x),'y':int(y),'area':int(m.sum())})
for r in info:
    cv2.putText(ov,str(r['id']),(r['x']-14,r['y']+8),cv2.FONT_HERSHEY_SIMPLEX,0.9,(0,0,0),3,cv2.LINE_AA)
    cv2.putText(ov,str(r['id']),(r['x']-14,r['y']+8),cv2.FONT_HERSHEY_SIMPLEX,0.9,(255,255,255),1,cv2.LINE_AA)
ov[d]=(0,0,255)
cv2.imwrite(S+'/'+out+'.png',ov); json.dump(info,open(S+'/'+out+'.json','w'))
cv2.imwrite(S+'/'+out+'_small.png',cv2.resize(ov,(1800,1086),interpolation=cv2.INTER_AREA))
