"""Read the printed plot number inside each closed shape of the wire frame and write plots.json.
usage: ocr_plots.py <workdir> <keep.npy> <out.json>   (needs pytesseract and the tesseract program)"""
import sys, json, numpy as np, cv2, pytesseract
from scipy import ndimage as ndi
S,keep,out=sys.argv[1:4]
k=np.load(f'{S}/{keep}'); o=cv2.imread(f'{S}/orig.png')
d=cv2.dilate(k.astype(np.uint8),np.ones((3,3),np.uint8))>0
lab,n=ndi.label(~d); sizes=ndi.sum(np.ones_like(lab),lab,range(1,n+1))
outside=lab[0,0]; hsv=None; gray=cv2.cvtColor(o,cv2.COLOR_BGR2GRAY)
bh=cv2.morphologyEx(gray,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))
res=[]
for i,sz in enumerate(sizes,1):
    if sz<1500 or i==outside: continue
    ys,xs=np.where(lab==i); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    m=(lab[y0:y1,x0:x1]==i)
    m=cv2.erode(m.astype(np.uint8),np.ones((9,9),np.uint8))>0
    ink=(bh[y0:y1,x0:x1]>55)&m                 # clearly darker than the paper around it: the black figures
    ink=cv2.morphologyEx(ink.astype(np.uint8)*255,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    nb,l2,st,cen=cv2.connectedComponentsWithStats(ink)
    blobs=[j for j in range(1,nb) if 12<=st[j,3]<=70 and st[j,4]>=40]
    cands=[]
    # group nearby blobs into one number
    if blobs:
        pts=np.array([cen[j] for j in blobs]); used=set()
        for a in blobs:
            if a in used: continue
            grp=[b for b in blobs if np.hypot(*(cen[a]-cen[b]))<60]; used.update(grp)
            gx0=min(st[b,0] for b in grp); gy0=min(st[b,1] for b in grp); gx1=max(st[b,0]+st[b,2] for b in grp); gy1=max(st[b,1]+st[b,3] for b in grp)
            crop=255-ink[max(gy0-8,0):gy1+8,max(gx0-8,0):gx1+8]
            crop=cv2.copyMakeBorder(crop,15,15,15,15,cv2.BORDER_CONSTANT,value=255)
            t=pytesseract.image_to_string(crop,config='--psm 7 -c tessedit_char_whitelist=0123456789').strip()
            cands.append({'text':t,'x':int(x0+(gx0+gx1)/2),'y':int(y0+(gy0+gy1)/2),'h':int(gy1-gy0),'w':int(gx1-gx0)})
    res.append({'label':int(i),'area':int(sz),'cx':int(xs.mean()),'cy':int(ys.mean()),'nums':cands})
json.dump(res,open(out,'w'),indent=0); print(len(res),'shapes;',sum(1 for r in res if r['nums']),'with text')
