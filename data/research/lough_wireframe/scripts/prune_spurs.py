"""Remove short side branches (spurs) shorter than N px, keeping real line ends. usage: prune_spurs.py <workdir> <in.npy> <out.npy> N"""
import sys, numpy as np
from scipy import ndimage as ndi
S=sys.argv[1]; sk=np.load(S+'/'+sys.argv[2]); N=int(sys.argv[4]); K=np.ones((3,3),int)
def ends_of(a):
    nb=ndi.convolve(a.astype(int),K,mode='constant')-a
    return a&(nb<=1)
p=sk.copy()
for _ in range(N): p[ends_of(p)]=False
cur=p.copy()
for _ in range(N):
    e=ends_of(cur); cur|=ndi.binary_dilation(e,structure=np.ones((3,3)))&sk&~cur
np.save(S+'/'+sys.argv[3],cur); print('px',int(sk.sum()),'->',int(cur.sum()))
