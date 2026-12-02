# Wire frame of the 1825 Lough map (work in progress)

Goal: a clean, transparent line drawing traced from the user's photograph of NLI MS L 441/14, replacing the user's own
first sketch, which had errors. The photograph is NLI-owned and is NOT committed. These files are the tracing work only.

Pipeline (all scripts take the working folder as their first argument; the folder holds `orig.png`, the photograph
flattened on white, 3758 x 2268 px):

1. `scripts/ridge.py`   ink line response (darkness and chroma against the local background, Sato filter)
2. `scripts/clean2.py`, `prune3.py`, `faint.py`, `thin.py`   threshold, thin, prune spurs, bridge gaps, add faint lines
3. `manual.json`   hand waypoints snapped to the ridge (`lines`) and boxes to erase (`erase`); applied by `scripts/snap.py`
4. `scripts/regions.py`   labels the closed shapes, `scripts/tile2.py` makes zoomed review crops with a 100 px grid
5. `skel4_trace.png`   the trace so far (black line on white, 1 bit)

Status: see the end of this file.

## Progress log
- 2026-12-01 skel4_trace.png: automatic trace plus hand waypoints (manual.json). 51 closed shapes.
- 2026-12-02 skel5_trace.png: `scripts/extend.py` closes small gaps by extending loose ends to the next line. 83 closed shapes (the map has about 109 plots).
- 2026-12-02 more hand waypoints (mound plot 85, 76|77, top of 67, small gaps), `scripts/seal.py` seals real gaps in the outer edge (109, 31, 3, 54),
  `scripts/finish.py` clips to the townland (channels up to 23 px ignored) and writes the transparent wire frame.
  `wireframe_v1_transparent.png` is the first complete wire frame; `wf_k23_keep_trace.png` is the same as a 1 bit trace.
  Rebuild with `scripts/rebuild.sh <workdir>` then `seal.py` then `finish.py`.

## Plot closure (2026-12-02)

`plot_seeds.csv` holds one point inside each printed plot number (photo coordinates, read by eye; plot 2 has no printed number on the map, so the unnumbered box below plot 3 has no seed). `scripts/check_plots.py` reports seeds that leak to the outside or share a shape. `scripts/seal_plots.py` seals narrow gaps between two plots, `scripts/addseg.py` adds a hand-drawn separating line, both into `plot_seals.json`, and `scripts/plots_pass.sh <workdir>` redraws them on the skeleton (skel7 to skel8) and finishes the trace (`wf8`). Result: 108 of 108 seeded plots each in their own closed shape, none leaking. Several separating lines (for example 15 and 16, the lane near 69, plots 25 to 28) follow faint or ambiguous marks and are approximate.
