#!/usr/bin/env python3
"""Fit the user's outline sketch of the 1825 Lough map to the modern townland boundary and write the overlay
the story shows on the 1825 map beat.

    python tools/lough_overlay.py druminnin

Needs numpy, scipy and opencv-python (a one-off tool: the build reads only the files it writes).

Input   data/source/estate_records/arran_donegal/sketches/lough_1825_<name>_outline_user_sketch.png (as supplied)
        data/processed/places/townland_boundaries.geojson (the townland's Tailte Eireann outline)
Output  townlands/<name>/overlay/lough-1825-overlay.png  (north up, transparent, the ink recoloured)
        townlands/<name>/overlay/overlay.json            (bounds, the fit and how well it fits, the credit)

The sketch is the user's own drawing after James Lough's map (NLI MS L 441/14), so it carries no NLI image.
The fit is a rotation, one scale and a shift (no stretching), chosen so the sketch's outer edge lies on the
modern outline. It is approximate: the 1825 surveyor and the modern one drew the edge differently.
"""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAT_M = 110574.0                 # metres per degree of latitude at this latitude (close enough over 2 km)
RES = 0.6                        # metres per pixel of the overlay image


def main(name):
    import cv2
    import numpy as np
    from scipy.spatial import cKDTree

    sketch = ROOT / 'data' / 'source' / 'estate_records' / 'arran_donegal' / 'sketches' / f'lough_1825_{name}_outline_user_sketch.png'
    place = json.loads((ROOT / 'townlands' / name / 'place.json').read_text(encoding='utf-8'))
    gj = json.loads((ROOT / 'data' / 'processed' / 'places' / 'townland_boundaries.geojson').read_text(encoding='utf-8'))
    geom = next(f['geometry'] for f in gj['features'] if str(f['properties']['logainm_id']) == str(place['logainm_id']))
    ring = np.array(geom['coordinates'][0])
    lat0 = float(ring[:, 1].mean())
    kx = 111320.0 * math.cos(math.radians(lat0))

    img = cv2.imread(str(sketch), cv2.IMREAD_UNCHANGED)
    alpha = img[..., 3] if img.shape[2] == 4 else np.full(img.shape[:2], 255, np.uint8)
    ink = (((img[..., :3].astype(int).sum(axis=2) < 330) & (alpha > 128)).astype(np.uint8)) * 255
    ys, xs = np.where(ink > 0)
    x0p, x1p, y0p, y1p = xs.min() - 20, xs.max() + 20, ys.min() - 20, ys.max() + 20
    ink = ink[y0p:y1p, x0p:x1p]
    H, W = ink.shape

    # the sketch's outer edge
    filled = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    cs, _ = cv2.findContours(filled, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    edge = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    S = np.c_[edge[:, 0], -edge[:, 1]][::8]                       # image y runs down; metres run up

    M = np.c_[ring[:, 0] * kx, ring[:, 1] * LAT_M]

    def densify(P, step=2.0):
        out = []
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(np.hypot(*(b - a)) / step))
            out += [a + (b - a) * k / n for k in range(n)]
        return np.array(out)

    Md = densify(M)
    tree = cKDTree(Md)

    def rot(th):
        return np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])

    s = (M[:, 0].max() - M[:, 0].min()) / (S[:, 0].max() - S[:, 0].min())
    th = 0.0
    t = M.mean(0) - s * S.mean(0)
    for _ in range(200):                                          # iterate: nearest outline points, then refit
        Q = Md[tree.query(s * S @ rot(th).T + t)[1]]
        mu_s, mu_q = S.mean(0), Q.mean(0)
        A, B = S - mu_s, Q - mu_q
        U, sig, Vt = np.linalg.svd(B.T @ A)
        if np.linalg.det(U @ Vt) < 0:
            U[:, -1] *= -1
        R = U @ Vt
        s = sig.sum() / (A ** 2).sum()
        th = math.atan2(R[1, 0], R[0, 0])
        t = mu_q - s * (R @ mu_s)
    dist = tree.query(s * S @ rot(th).T + t)[0]
    R = rot(th)

    # a north-up raster of the sketch, in metres
    corners = np.array([[0, 0], [W, 0], [W, H], [0, H]], float)
    Pm = s * np.c_[corners[:, 0], -corners[:, 1]] @ R.T + t
    x0, y0 = Pm.min(0) - 10
    x1, y1 = Pm.max(0) + 10
    OW, OH = int((x1 - x0) / RES), int((y1 - y0) / RES)

    def out_to_sketch(u, v):
        q = R.T @ (np.array([x0 + u * RES, y1 - v * RES]) - t) / s
        return np.array([q[0], -q[1]])

    p0 = out_to_sketch(0, 0)
    pu, pv = out_to_sketch(1, 0) - p0, out_to_sketch(0, 1) - p0
    warp = cv2.warpAffine(ink, np.array([[pu[0], pv[0], p0[0]], [pu[1], pv[1], p0[1]]]), (OW, OH),
                          flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderValue=0)
    out = np.zeros((OH, OW, 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = 0x7a, 0xd7, 0xf3      # BGR of a pale amber (RGB F3D77A), light on the satellite map, not brown
    out[..., 3] = warp
    dest = ROOT / 'townlands' / name / 'overlay'
    dest.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest / 'lough-1825-overlay.png'), out, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    info = {
        'file': 'lough-1825-overlay.png',
        'year': '1825',
        'bounds': {'south': round(y0 / LAT_M, 6), 'north': round(y1 / LAT_M, 6),
                   'west': round(x0 / kx, 6), 'east': round(x1 / kx, 6)},
        'fit': {'method': 'rotation, one scale and a shift of the sketch outer edge onto the modern outline',
                'metres_per_sketch_pixel': round(s, 4), 'rotation_degrees': round(math.degrees(th), 2),
                'mean_distance_m': round(float(dist.mean()), 1), 'p90_distance_m': round(float(np.percentile(dist, 90)), 1),
                'max_distance_m': round(float(dist.max()), 1)},
        'sketch': sketch.name,
        'credit': "Sketch of James Lough's 1825 map of Drimmeenan (NLI MS L 441/14), drawn by the researcher and fitted to the townland boundary",
    }
    (dest / 'overlay.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info['fit']), dest / 'lough-1825-overlay.png', (dest / 'lough-1825-overlay.png').stat().st_size, 'bytes')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'druminnin')
