import sys, numpy as np, cv2
S=sys.argv[1]; skf=sys.argv[2]; x0,y0,x1,y1=map(int,sys.argv[3:7]); out=sys.argv[7]
sk=np.load(S+'/'+skf) if skf.endswith('.npy') else None
o=cv2.imread(S+'/orig.png'); t=o[y0:y1,x0:x1].copy()
if sk is not None:
    ys,xs=np.where(sk[y0:y1,x0:x1]); t[ys,xs]=(0,0,255)
for gx in range((x0//100+1)*100,x1,100):
    cv2.line(t,(gx-x0,0),(gx-x0,t.shape[0]),(255,160,0),1); cv2.putText(t,str(gx),(gx-x0+3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(200,90,0),1,cv2.LINE_AA)
for gy in range((y0//100+1)*100,y1,100):
    cv2.line(t,(0,gy-y0),(t.shape[1],gy-y0),(255,160,0),1); cv2.putText(t,str(gy),(3,gy-y0-3),cv2.FONT_HERSHEY_SIMPLEX,0.45,(200,90,0),1,cv2.LINE_AA)
cv2.imwrite(S+'/'+out,t)
