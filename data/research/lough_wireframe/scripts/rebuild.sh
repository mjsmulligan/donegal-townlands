#!/bin/sh
# usage: rebuild.sh <workdir>   manual.json -> skel4 -> extend -> skel5 -> prune -> skel6 -> closed shapes (reg6)
S=${1:-.}; D=$(dirname "$0")
python3 -I $D/snap.py $S && python3 -I $D/extend.py $S skel4.npy skel5.npy 60 && python3 -I $D/prune_spurs.py $S skel5.npy skel6.npy 14 && python3 -I $D/regions.py $S skel6.npy reg6 | tail -1
