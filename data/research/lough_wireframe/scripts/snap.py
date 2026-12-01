"""Apply hand waypoints to the automatic trace: add snapped lines, erase boxes. Writes skel4.npy."""
import sys, json, numpy as np, cv2
from skimage.graph import route_through_array
from scipy import ndimage as ndi
S=sys.argv[1]
man=json.load(open(S+'/manual.json'))
base=np.load(S+'/skel3.npy').copy()
r1=np.load(S+'/ridge.npy'); r2=np.load(S+'/ridge_thin.npy')
rr=np.maximum(r1/np.percentile(r1,99),r2/np.percentile(r2,99)).clip(0,1)
cost=1.0/(0.04+rr)
H,W=base.shape
for (x0,y0,x1,y1) in man.get('erase',[]):
    base[max(0,y0):y1,max(0,x0):x1]=False
add=np.zeros_like(base)
def route(p,q,straight=False):
    (x0,y0),(x1,y1)=p,q
    if straight:
        m=np.zeros(base.shape,np.uint8); cv2.line(m,(x0,y0),(x1,y1),1,1); return m>0
    pad=40; ax0,ax1=max(0,min(x0,x1)-pad),min(W,max(x0,x1)+pad); ay0,ay1=max(0,min(y0,y1)-pad),min(H,max(y0,y1)+pad)
    sub=cost[ay0:ay1,ax0:ax1]
    path,_=route_through_array(sub,(y0-ay0,x0-ax0),(y1-ay0,x1-ax0),fully_connected=True,geometric=True)
    m=np.zeros(base.shape,bool)
    for yy,xx in path: m[yy+ay0,xx+ax0]=True
    return m
for ln in man.get('lines',[]):
    pts=ln['p'] if isinstance(ln,dict) else ln
    st=ln.get('straight',False) if isinstance(ln,dict) else False
    for a,b in zip(pts[:-1],pts[1:]): add|=route(tuple(a),tuple(b),st)
out=base|add
np.save(S+'/skel4.npy',out); np.save(S+'/add4.npy',add)
print('base',int(base.sum()),'added',int(add.sum()),'lines',len(man.get('lines',[])),'erase',len(man.get('erase',[])))
