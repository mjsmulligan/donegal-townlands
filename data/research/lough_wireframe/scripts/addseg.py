"""Append a hand-drawn separating line to plot_seals.json. usage: addseg.py <plot_seals.json> x,y x,y [x,y ...]"""
import sys, json
f=sys.argv[1]; P=[tuple(map(int,a.split(','))) for a in sys.argv[2:]]; s=json.load(open(f))
for a,b in zip(P[:-1],P[1:]):
    seg=[a[0],a[1],b[0],b[1]]
    if seg not in s: s.append(seg)
json.dump(s,open(f,'w')); print(len(s))
