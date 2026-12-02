"""Draw plot_seals.json on a skeleton. usage: apply_plot_seals.py <workdir> <in.npy> <out.npy> <plot_seals.json>"""
import sys, json, numpy as np, cv2
S,i,o,sf=sys.argv[1:5]; sk=np.load(f'{S}/{i}').astype(np.uint8)
for x0,y0,x1,y1 in json.load(open(sf)): cv2.line(sk,(x0,y0),(x1,y1),1,1)
np.save(f'{S}/{o}',sk>0); print('seals drawn',len(json.load(open(sf))))
