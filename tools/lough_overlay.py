#!/usr/bin/env python3
"""Fit the user's outline sketch of the 1825 Lough map to the modern townland boundary and write the overlay
the story shows on the 1825 map beat.

    python tools/lough_overlay.py druminnin

Needs numpy, scipy and opencv-python (a one-off tool: the build reads only the files it writes).

Input   data/source/estate_records/arran_donegal/sketches/lough_1825_<name>_wireframe.png (a transparent wire frame traced from the map)
        data/processed/places/townland_boundaries.geojson (the townland's Tailte Eireann outline)
Also    data/source/estate_records/arran_donegal/sketches/lough_1825_<name>_plot_seeds.csv (a point inside each printed plot number,
        in wire frame pixels; read by eye from the map)
Output  townlands/<name>/overlay/plots.json (each plot's outline as [lat, lng] points, from the closed shapes of the wire frame)
        townlands/<name>/overlay/lough-1825-overlay.png  (north up, transparent, the ink recoloured)
        townlands/<name>/overlay/overlay.json            (bounds, the fit and how well it fits, the credit)

The wire frame is a line trace of James Lough's map (NLI MS L 441/14), so it carries no NLI image.
The fit is a rotation, one scale and a shift (no stretching), chosen so the wire frame's outer edge lies on the
modern outline. The edge is smoothed first (road stubs and inlets removed) and the worst 20% of points are
ignored while fitting, from every starting rotation, keeping the best. It is approximate: the 1825 surveyor and the modern one drew the edge differently.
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

    sketch = ROOT / 'data' / 'source' / 'estate_records' / 'arran_donegal' / 'sketches' / f'lough_1825_{name}_wireframe.png'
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
    x0p, y0p = max(xs.min() - 20, 0), max(ys.min() - 20, 0)
    x1p, y1p = xs.max() + 20, ys.max() + 20
    ink = ink[y0p:y1p, x0p:x1p]
    H, W = ink.shape

    # the sketch's outer edge: fill the shape, drop road stubs by opening, take the outline
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    cs, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(ink)
    cv2.drawContours(fill, [max(cs, key=cv2.contourArea)], -1, 255, -1)
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    cs, _ = cv2.findContours(fill, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    edge = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    S = np.c_[edge[:, 0], -edge[:, 1]][::10]                      # image y runs down; metres run up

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

    def area(P):
        return abs(0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))

    s0 = math.sqrt(area(M) / area(S))
    best = None
    for deg in range(-180, 180, 15):                              # every start rotation; keep the best trimmed fit
        s_, th_ = s0, math.radians(deg)
        t_ = M.mean(0) - s_ * rot(th_) @ S.mean(0)
        for _ in range(60):
            d, idx = tree.query(s_ * S @ rot(th_).T + t_)
            keep = d <= np.percentile(d, 80)
            Q, Sk = Md[idx][keep], S[keep]
            mu_s, mu_q = Sk.mean(0), Q.mean(0)
            A, B = Sk - mu_s, Q - mu_q
            U, sig, Vt = np.linalg.svd(B.T @ A)
            if np.linalg.det(U @ Vt) < 0:
                U[:, -1] *= -1
            R = U @ Vt
            s_ = sig.sum() / (A ** 2).sum()
            th_ = math.atan2(R[1, 0], R[0, 0])
            t_ = mu_q - s_ * (R @ mu_s)
        d = tree.query(s_ * S @ rot(th_).T + t_)[0]
        score = np.sort(d)[:int(0.8 * len(d))].mean()
        if best is None or score < best[0]:
            best = (score, s_, th_, t_)
    _, s, th, t = best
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
    # each printed plot's outline: the closed shape of the wire frame that holds its seed point
    seeds = sketch.with_name(f'lough_1825_{name}_plot_seeds.csv')
    plots = {}
    if seeds.exists():
        import csv
        lines = cv2.dilate(ink, np.ones((3, 3), np.uint8)) > 0
        nlab, lab = cv2.connectedComponents((~lines).astype(np.uint8), connectivity=4)
        outside = lab[0, 0]
        for row in csv.DictReader(open(seeds, encoding='utf-8')):
            sx, sy = int(row['x']) - x0p, int(row['y']) - y0p
            lb = lab[sy, sx]
            if lb == 0 or lb == outside:
                print('plot', row['plot'], 'seed is on a line or outside; skipped')
                continue
            cs2, _ = cv2.findContours((lab == lb).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            c = cv2.approxPolyDP(max(cs2, key=cv2.contourArea), 2.0, True)[:, 0, :].astype(float)
            m = s * np.c_[c[:, 0], -c[:, 1]] @ R.T + t
            plots[row['plot']] = [[round(float(y / LAT_M), 6), round(float(x / kx), 6)] for x, y in m]
    dest = ROOT / 'townlands' / name / 'overlay'
    dest.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest / 'lough-1825-overlay.png'), out, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    info = {
        'file': 'lough-1825-overlay.png',
        'year': '1825',
        'bounds': {'south': round(y0 / LAT_M, 6), 'north': round(y1 / LAT_M, 6),
                   'west': round(x0 / kx, 6), 'east': round(x1 / kx, 6)},
        'fit': {'method': 'rotation, one scale and a shift of the wire frame outer edge onto the modern outline (worst 20% of points ignored)',
                'metres_per_pixel': round(s, 4), 'rotation_degrees': round(math.degrees(th), 2),
                'mean_distance_m': round(float(dist.mean()), 1), 'p90_distance_m': round(float(np.percentile(dist, 90)), 1),
                'max_distance_m': round(float(dist.max()), 1)},
        'sketch': sketch.name,
        'credit': "Wire frame traced from James Lough's 1825 map of Drimmeenan (NLI MS L 441/14) by the researcher and fitted to the townland boundary",
    }
    (dest / 'plots.json').write_text(json.dumps({'source': 'closed shapes of the wire frame, one per printed plot number', 'plots': plots}, separators=(',', ':')) + '\n', encoding='utf-8')
    (dest / 'overlay.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info['fit']), dest / 'lough-1825-overlay.png', (dest / 'lough-1825-overlay.png').stat().st_size, 'bytes')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'druminnin')
