"""Report plot seeds that leak to the outside or share a shape. usage: check_plots.py <workdir> <keep.npy> <plot_seeds.csv>"""
import sys, csv, numpy as np, cv2
from scipy import ndimage as ndi
S,keep,seeds=sys.argv[1:4]
k=np.load(f'{S}/{keep}'); d=cv2.dilate(k.astype(np.uint8),np.ones((3,3),np.uint8))>0
lab,n=ndi.label(~d); out=lab[0,0]; by={}
for r in csv.DictReader(open(seeds)):
    x,y=int(r['x']),int(r['y']); l=lab[y,x]
    if l==0:
        w=lab[y-8:y+9,x-8:x+9]; v=w[w>0]; l=int(np.bincount(v).argmax()) if len(v) else 0
    by.setdefault(int(l),[]).append(int(r['plot']))
print('leak to outside:',by.get(int(out),[])); print('shared shapes:',[p for l,p in by.items() if len(p)>1 and l!=out])
print('plots in own shape:',sum(1 for l,p in by.items() if len(p)==1 and l!=out),'of',sum(len(p) for p in by.values()))
