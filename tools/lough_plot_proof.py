#!/usr/bin/env python3
"""Make a proof copy of the user's outline sketch of the 1825 Lough map, with an id printed in every closed shape,
so the user can say which plot on his sheet each shape is.

    python tools/lough_plot_proof.py druminnin

Needs numpy and opencv-python (a one-off tool, like tools/lough_overlay.py).

Input   data/source/estate_records/arran_donegal/sketches/lough_1825_<name>_outline_user_sketch.png (as supplied)
Output  data/research/associations/lough_1825_<name>_plot_proof.png   the sketch with an id in each shape
        data/research/associations/lough_1825_<name>_plot_regions.csv region_id, plot_no (blank for the user to fill),
                                                                       where it is, how big, whether it looks like a road

The ids are numbered from the west of the sketch to the east, then top to bottom, so they are stable for a given
sketch. They are working ids for matching only. They are not holding numbers and not the NLI's plot numbers.
"""
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIN_AREA = 250          # pixels in the sketch; smaller specks are gaps in a line, not plots
ROAD_RATIO = 7.0        # a shape this much longer than it is wide is flagged as a probable road or lane


def main(name):
    import cv2
    import numpy as np

    sketch = ROOT / 'data' / 'source' / 'estate_records' / 'arran_donegal' / 'sketches' / f'lough_1825_{name}_outline_user_sketch.png'
    img = cv2.imread(str(sketch), cv2.IMREAD_UNCHANGED)
    alpha = img[..., 3] if img.shape[2] == 4 else np.full(img.shape[:2], 255, np.uint8)
    ink = (((img[..., :3].astype(int).sum(axis=2) < 330) & (alpha > 128)).astype(np.uint8))
    ink = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))   # close hairline gaps
    n, lab, stats, _ = cv2.connectedComponentsWithStats((1 - ink).astype(np.uint8), connectivity=4)
    outside = lab[0, 0]                                                             # the page around the townland

    regions = []
    for k in range(1, n):
        if k == outside or stats[k, cv2.CC_STAT_AREA] < MIN_AREA:
            continue
        mask = (lab == k).astype(np.uint8)
        dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        cy, cx = np.unravel_index(dist.argmax(), dist.shape)                       # a point well inside the shape
        cnt = max(cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea)
        (_, _), (w, h), _ = cv2.minAreaRect(cnt)
        ratio = max(w, h) / max(1.0, min(w, h))
        regions.append({'k': k, 'x': int(cx), 'y': int(cy), 'area': int(stats[k, cv2.CC_STAT_AREA]),
                        'half': float(dist[cy, cx]), 'road': ratio >= ROAD_RATIO})
    regions.sort(key=lambda r: (r['x'] // 60, r['y']))                              # west to east in bands, then north to south
    for i, r in enumerate(regions, 1):
        r['id'] = i

    scale = 2
    base = np.full((img.shape[0] * scale, img.shape[1] * scale, 3), 255, np.uint8)
    base[cv2.resize(ink, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST) > 0] = (110, 110, 110)
    for r in regions:
        text = str(r['id'])
        size = max(0.5, min(1.4, r['half'] * scale / 22))
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, 2)
        org = (r['x'] * scale - tw // 2, r['y'] * scale + th // 2)
        colour = (200, 90, 0) if r['road'] else (0, 0, 200)                         # roads blue (BGR), plots red
        cv2.putText(base, text, org, cv2.FONT_HERSHEY_SIMPLEX, size, colour, 2, cv2.LINE_AA)
    ys, xs = np.where(ink > 0)
    pad = 30
    crop = base[max(0, ys.min() * scale - pad):ys.max() * scale + pad, max(0, xs.min() * scale - pad):xs.max() * scale + pad]
    out = ROOT / 'data' / 'research' / 'associations'
    out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out / f'lough_1825_{name}_plot_proof.png'), crop)
    with open(out / f'lough_1825_{name}_plot_regions.csv', 'w', newline='', encoding='utf-8') as h:
        w = csv.writer(h)
        w.writerow(['region_id', 'plot_no', 'x_px', 'y_px', 'area_px', 'looks_like_road'])
        for r in regions:
            w.writerow([r['id'], '', r['x'], r['y'], r['area'], 'yes' if r['road'] else ''])
    print(len(regions), 'shapes,', sum(r['road'] for r in regions), 'flagged as roads')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'druminnin')
