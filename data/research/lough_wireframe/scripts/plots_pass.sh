#!/bin/sh
# usage: plots_pass.sh <workdir>  : skel7 + plot_seals.json -> skel8 -> finished trace wf8 (keep.npy) -> seal check report
S=$1; D=$(dirname "$0"); R=$D/..
python3 -I $D/apply_plot_seals.py $S skel7.npy skel8.npy $R/plot_seals.json && python3 -I $D/finish.py $S skel8.npy wf8 23 | tail -1 && python3 -I $D/check_plots.py $S wf8_keep.npy $R/plot_seeds.csv
