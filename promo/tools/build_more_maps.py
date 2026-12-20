#!/usr/bin/env python3
"""Generate bundled map data for the Accents page's additions:

- promo/src/timescale.json   : Era slices (1948-2015, 2016-2020, 2021-2026) on
                               the American Crow hex grid (0331 + 0627).
- promo/src/europe-map.json  : European Carrion & Hooded Crow hex map (0628)
                               with Pitch (octave-folded), Species mix, and
                               Roughness layers plus the Elbe-Alpine hybrid line.
- promo/src/raven-map.json   : Common Raven hex maps for North America and
                               Europe (0629) with Pitch, Call length, and
                               BirdNET California-clade probability layers.

Run with:
    pipelines/representation/.venv-birdnet/bin/python promo/tools/build_more_maps.py
"""

from __future__ import annotations

import json
import math
import pickle
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

REPO = Path(__file__).resolve().parents[2]
OUTLINES_DIR = REPO / "data" / "research" / "map-outlines"
ACCENTS_JSON = REPO / "promo" / "src" / "accents.json"
OUT_TIMESCALE = REPO / "promo" / "src" / "timescale.json"
OUT_EUROPE = REPO / "promo" / "src" / "europe-map.json"
OUT_RAVEN = REPO / "promo" / "src" / "raven-map.json"

sys.path.insert(0, str(REPO / "experiments" / "0331-regional-voices"))
from hexvoices import Albers  # noqa: E402

EARTH_KM = 6371.0088


class AlbersCustom:
    """Albers Equal-Area Conic projection with custom parallels and origin."""

    def __init__(self, lat1: float, lat2: float, lat0: float, lon0: float):
        p1, p2, p0 = map(math.radians, (lat1, lat2, lat0))
        self.lon0 = math.radians(lon0)
        self.n = 0.5 * (math.sin(p1) + math.sin(p2))
        self.c = math.cos(p1) ** 2 + 2 * self.n * math.sin(p1)
        self.rho0 = math.sqrt(self.c - 2 * self.n * math.sin(p0)) / self.n

    def __call__(self, lat, lng):
        lat_r = np.radians(np.asarray(lat, dtype=float))
        lng_r = np.radians(np.asarray(lng, dtype=float))
        rho = np.sqrt(np.maximum(0.0, self.c - 2 * self.n * np.sin(lat_r))) / self.n
        theta = self.n * (lng_r - self.lon0)
        x = EARTH_KM * rho * np.sin(theta)
        y = EARTH_KM * (self.rho0 - rho * np.cos(theta))
        return x, y


def rings(geometry: dict) -> list[np.ndarray]:
    shapes = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        shapes = [shapes]
    return [np.asarray(ring, dtype=float)[:, :2] for shape in shapes for ring in shape]


def thin(points: np.ndarray, tolerance: float) -> np.ndarray:
    keep = np.zeros(len(points), dtype=bool)
    keep[[0, -1]] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        line = points[b] - points[a]
        rest = points[a + 1 : b] - points[a]
        length = float(np.hypot(*line))
        away = np.hypot(*rest.T) if length == 0 else np.abs(line[0] * rest[:, 1] - line[1] * rest[:, 0]) / length
        far = int(away.argmax())
        if away[far] > tolerance:
            mid = a + 1 + far
            keep[mid] = True
            stack += [(a, mid), (mid, b)]
    return points[keep]


def project_svg_path(features: list[dict], proj, box: tuple[float, float, float, float], tol_km: float = 8.0) -> str:
    left, top, right, bottom = box
    parts = []
    for feat in features:
        for ring in rings(feat["geometry"]):
            x, y = proj(ring[:, 1], ring[:, 0])
            y = -y
            if x.max() < left or x.min() > right or y.max() < top or y.min() > bottom:
                continue
            if max(float(np.ptp(x)), float(np.ptp(y))) < 3.5 * tol_km:
                continue
            pts = thin(np.stack([x, y], 1), tol_km)
            if len(pts) >= 3:
                parts.append("M" + "L".join(f"{a:.0f},{b:.0f}" for a, b in pts) + "Z")
    return "".join(parts)


def hex_axial(x: np.ndarray, y: np.ndarray, size: float) -> np.ndarray:
    """Pointy-top axial hex coordinates (matching promo/src/accent-map.ts)."""
    q = (np.sqrt(3.0) / 3.0 * x - y / 3.0) / size
    r = (2.0 / 3.0 * y) / size
    s = -q - r
    rq, rr, rs = np.round(q), np.round(r), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr - r), np.abs(rs - s)
    bad_q = (dq > dr) & (dq > ds)
    bad_r = (~bad_q) & (dr > ds)
    rq = np.where(bad_q, -rr - rs, rq)
    rr = np.where(bad_r, -rq - rs, rr)
    return np.stack([rq.astype(int), rr.astype(int)], axis=1)


def hex_center(q: int, r: int, size: float) -> tuple[float, float]:
    x = size * math.sqrt(3.0) * (q + r / 2.0)
    y = size * 1.5 * r
    return x, y


def smooth_to_centers(
    centers_xy: np.ndarray,
    pts_xy: np.ndarray,
    vals: np.ndarray,
    reach_km: float,
    min_people: int = 3,
    local_radius_km: float = 220.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Gaussian-smoothed value at each hex center + local person count within local_radius_km."""
    d2 = ((centers_xy[:, None, :] - pts_xy[None, :, :]) ** 2).sum(axis=2)
    d = np.sqrt(d2)
    counts = (d <= local_radius_km).sum(axis=1)
    w = np.exp(-0.5 * d2 / (reach_km**2))
    w_sum = w.sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        smoothed = (w @ vals) / np.where(w_sum > 1e-12, w_sum, np.nan)
    smoothed = np.where(counts >= min_people, smoothed, np.nan)
    return smoothed, counts


def build_timescale() -> None:
    """Build era slices on the existing American Crow ACCENTS.hexagons grid."""
    accents = json.loads(ACCENTS_JSON.read_text())
    hexes = accents["hexagons"]
    hex_xy = np.array([[h["x"], h["y"]] for h in hexes], dtype=float)
    avg_hz = float(accents["average"])
    proj = Albers()

    # 1. Modern eras (2016-2020 and 2021-2026) directly from 0331 recordings.pkl (same meter & roughness scale!)
    d331 = pickle.load((REPO / "data" / "experiments" / "0331-regional-voices" / "recordings.pkl").open("rb"))
    conn = sqlite3.connect(REPO / "data" / "corvid.db")
    id_year = {}
    for rid, dt in conn.execute("SELECT id, date FROM recordings WHERE date IS NOT NULL"):
        if len(dt) >= 4 and dt[:4].isdigit():
            id_year[int(rid)] = int(dt[:4])
    conn.close()

    # Check index of pitch & harmonic_contrast in 0331 raw matrix
    from hexvoices import NAMES, PITCH  # noqa: E402

    HARMONIC = NAMES.index("harmonic_contrast")
    raw_331 = d331["raw"]  # shape (8759, 7)
    ids_331 = d331["ids"]
    person_331 = d331["person"]
    lat_331 = d331["lat"]
    lng_331 = d331["lng"]
    yrs_331 = np.array([id_year.get(int(i), 0) for i in ids_331])

    # Baseline global person means in 0331 (matching accents.json average)
    all_by_p = defaultdict(list)
    for i in range(len(ids_331)):
        all_by_p[str(person_331[i])].append(i)
    base_pitch_st = float(np.mean([np.mean(raw_331[idxs, PITCH]) for idxs in all_by_p.values()]))
    base_rough_db = float(np.mean([np.mean(raw_331[idxs, HARMONIC]) for idxs in all_by_p.values()]))

    eras_out = []

    # Historical era 1948-2015 from 0627 (1,010 recordings across 169 recordists, common archival passband + cepstral pitch)
    m627 = json.loads((REPO / "data" / "experiments" / "0627-seventy-years-of-caws" / "measured.json").read_text())
    hist_recs = [r for r in m627 if 1948 <= r["year"] <= 2015]
    hist_by_p = defaultdict(list)
    for r in hist_recs:
        hist_by_p[r["person"]].append(r)
    hist_pts, hist_pitch_st, hist_rough_db = [], [], []
    for rs in hist_by_p.values():
        lat = float(np.median([r["lat"] for r in rs]))
        lng = float(np.median([r["lng"] for r in rs]))
        x, y = proj(lat, lng)
        hist_pts.append([float(x), float(-y)])
        hist_pitch_st.append(float(np.median([r["pitch_cep_st"] for r in rs])))
        hist_rough_db.append(float(np.median([r["roughness_db"] for r in rs])))
    hist_pts = np.asarray(hist_pts, float)
    hist_pitch_st = np.asarray(hist_pitch_st, float)
    hist_rough_db = np.asarray(hist_rough_db, float)
    # Center relative to historical continental mean so colour scale matches accents.json cleanly
    h_mean_st = float(hist_pitch_st.mean())
    h_mean_r = float(hist_rough_db.mean())
    h_p_sm, h_cnt = smooth_to_centers(hex_xy, hist_pts, hist_pitch_st - h_mean_st, reach_km=360.0, min_people=2, local_radius_km=360.0)
    h_r_sm, _ = smooth_to_centers(hex_xy, hist_pts, hist_rough_db - h_mean_r, reach_km=360.0, min_people=2, local_radius_km=360.0)
    h_cells = {}
    for idx in range(len(hexes)):
        if np.isfinite(h_p_sm[idx]):
            hz_val = round(float(440.0 * 2.0 ** ((h_mean_st + h_p_sm[idx]) / 12.0)))
            h_cells[str(idx)] = {
                "hz": hz_val,
                "shift": round(float(h_p_sm[idx]), 3),
                "rasp": round(float(h_r_sm[idx]), 2),
                "people": int(h_cnt[idx]),
            }
    eras_out.append(
        {
            "key": "1948-2015",
            "label": "1948–2015",
            "recordings": len(hist_recs),
            "people": len(hist_by_p),
            "note": "Historical recordings from experiment 0627 (common 350–4,200 Hz archival passband, cepstral pitch). Colours show shift from the 1948–2015 average; hexagons with fewer than two historical recordists nearby fade out.",
            "cells": h_cells,
        }
    )

    # Modern eras (2016-2020 and 2021-2026) from 0331
    for key, label, y0, y1 in [
        ("2016-2020", "2016–2020", 2016, 2020),
        ("2021-2026", "2021–2026", 2021, 2026),
    ]:
        mask = (yrs_331 >= y0) & (yrs_331 <= y1)
        by_p = defaultdict(list)
        for i in np.where(mask)[0]:
            by_p[str(person_331[i])].append(int(i))
        pts, p_vals, r_vals = [], [], []
        for idxs in by_p.values():
            lat = float(np.median(lat_331[idxs]))
            lng = float(np.median(lng_331[idxs]))
            x, y = proj(lat, lng)
            pts.append([float(x), float(-y)])
            p_vals.append(float(np.mean(raw_331[idxs, PITCH])) - base_pitch_st)
            r_vals.append(float(np.mean(raw_331[idxs, HARMONIC])) - base_rough_db)
        pts = np.asarray(pts, float)
        p_vals = np.asarray(p_vals, float)
        r_vals = np.asarray(r_vals, float)
        p_sm, cnt = smooth_to_centers(hex_xy, pts, p_vals, reach_km=300.0, min_people=3, local_radius_km=260.0)
        r_sm, _ = smooth_to_centers(hex_xy, pts, r_vals, reach_km=300.0, min_people=3, local_radius_km=260.0)
        cells = {}
        for idx in range(len(hexes)):
            if np.isfinite(p_sm[idx]):
                hz_val = round(float(avg_hz * 2.0 ** (p_sm[idx] / 12.0)))
                cells[str(idx)] = {
                    "hz": hz_val,
                    "shift": round(float(p_sm[idx]), 3),
                    "rasp": round(float(r_sm[idx]), 2),
                    "people": int(cnt[idx]),
                }
        eras_out.append(
            {
                "key": key,
                "label": label,
                "recordings": int(mask.sum()),
                "people": len(by_p),
                "note": f"Recordings from {label} measured on the same scale as the full map. Hexagons with fewer than three recordists nearby fade out.",
                "cells": cells,
            }
        )

    OUT_TIMESCALE.write_text(json.dumps({"eras": eras_out}, separators=(",", ":")))
    print(f"Wrote {OUT_TIMESCALE} ({len(eras_out)} eras: {[ (e['key'], len(e['cells'])) for e in eras_out ]})")


def build_europe_map() -> None:
    """Build European Carrion & Hooded Crow hex map from experiment 0628."""
    proj = AlbersCustom(lat1=43.0, lat2=62.0, lat0=52.0, lon0=10.0)
    box = (-1950.0, -1850.0, 2150.0, 1750.0)
    hex_size = 90.0  # ~156 km across

    countries = json.loads((OUTLINES_DIR / "ne_50m_admin_0_countries.geojson").read_text())["features"]
    eu_feats = [f for f in countries if f["properties"].get("CONTINENT") == "Europe" or f["properties"].get("ADMIN") in ("Turkey", "Cyprus")]
    other_feats = [f for f in countries if f["properties"].get("CONTINENT") in ("Africa", "Asia") and f["properties"].get("ADMIN") not in ("Turkey", "Cyprus")]
    land_path = project_svg_path(eu_feats, proj, box, tol_km=8.0)
    far_path = project_svg_path(other_feats, proj, box, tol_km=12.0)

    # Elbe-Alpine hybrid line SVG path
    hybrid_ll = np.array(
        [[55.5, 9.5], [53.5, 10.2], [52.0, 11.6], [50.5, 12.2], [48.5, 13.0], [47.0, 11.5], [45.8, 8.8], [44.4, 8.4]],
        dtype=float,
    )
    hx, hy = proj(hybrid_ll[:, 0], hybrid_ll[:, 1])
    hy = -hy
    hybrid_path = "M" + "L".join(f"{a:.0f},{b:.0f}" for a, b in zip(hx, hy))

    # Load 0628 measured recordings and aggregate to 1,000 independent recordists
    m = json.loads((REPO / "data" / "experiments" / "0628-carrion-and-hooded-across-the-hybrid-zone" / "measured.json").read_text())
    by_p = defaultdict(list)
    for r in m:
        by_p[r["person"]].append(r)

    people = []
    for rs in by_p.values():
        lat = float(np.median([r["lat"] for r in rs]))
        lng = float(np.median([r["lng"] for r in rs]))
        x, y = proj(lat, lng)
        f0s = [r["pitch_cep_hz"] / 2.0 if r["pitch_cep_hz"] >= 650.0 else r["pitch_cep_hz"] for r in rs]
        f0_st = float(np.median([12.0 * math.log2(f / 440.0) for f in f0s]))
        people.append(
            {
                "x": float(x),
                "y": float(-y),
                "lat": lat,
                "lng": lng,
                "species": rs[0]["species"],
                "hooded": 1.0 if rs[0]["species"] == "hooded-crow" else 0.0,
                "f0_st": f0_st,
                "rough": float(np.median([r["roughness_db"] for r in rs])),
            }
        )

    pts = np.array([[p["x"], p["y"]] for p in people], float)
    f0_arr = np.array([p["f0_st"] for p in people], float)
    hood_arr = np.array([p["hooded"] for p in people], float)
    rough_arr = np.array([p["rough"] for p in people], float)
    mean_st = float(f0_arr.mean())
    avg_hz = round(float(440.0 * 2.0 ** (mean_st / 12.0)))
    mean_rough = float(rough_arr.mean())

    # Build occupied hexes inside bounding box
    qr = hex_axial(pts[:, 0], pts[:, 1], hex_size)
    cell_people = defaultdict(list)
    for idx, (q, r) in enumerate(qr):
        cx, cy = hex_center(int(q), int(r), hex_size)
        if box[0] + 60 <= cx <= box[2] - 60 and box[1] + 60 <= cy <= box[3] - 60:
            cell_people[(int(q), int(r))].append(idx)

    # Also include 1-ring neighbours that have >= 3 people within 220 km for smooth coverage
    cand = set(cell_people.keys())
    for q, r in list(cand):
        for dq, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)):
            nq, nr = q + dq, r + dr
            cx, cy = hex_center(nq, nr, hex_size)
            if box[0] + 60 <= cx <= box[2] - 60 and box[1] + 60 <= cy <= box[3] - 60:
                cand.add((nq, nr))

    cand_list = sorted(cand)
    centers = np.array([hex_center(q, r, hex_size) for q, r in cand_list], float)

    p_sm, cnt = smooth_to_centers(centers, pts, f0_arr - mean_st, reach_km=240.0, min_people=3, local_radius_km=230.0)
    h_sm, _ = smooth_to_centers(centers, pts, hood_arr, reach_km=140.0, min_people=3, local_radius_km=230.0)
    r_sm, _ = smooth_to_centers(centers, pts, rough_arr - mean_rough, reach_km=240.0, min_people=3, local_radius_km=230.0)

    def eu_place_key(lat: float, lng: float) -> str:
        if lng < 2.0 and lat > 49.5:
            return "uk"
        if lat >= 55.5 and lng >= 4.0:
            return "scandinavia"
        if lng < 6.0:
            return "france_iberia"
        if lng < 14.5 and lat >= 45.0:
            return "germany_alps"
        if lng >= 14.5 and lat >= 45.0:
            return "east_europe"
        return "south_europe"

    # Approximate inverse lat/lon from nearest person for clean place assignment & label
    hexagons = []
    for i, (q, r) in enumerate(cand_list):
        if not np.isfinite(p_sm[i]):
            continue
        cx, cy = centers[i]
        d = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
        near = int(d.argmin())
        lat_n, lng_n = people[near]["lat"], people[near]["lng"]
        pkey = eu_place_key(lat_n, lng_n)
        hz_val = round(float(avg_hz * 2.0 ** (p_sm[i] / 12.0)))
        hexagons.append(
            {
                "x": round(float(cx), 1),
                "y": round(float(cy), 1),
                "people": int(cnt[i]),
                "place": pkey,
                "where": f"{lat_n:.1f}°N, {abs(lng_n):.1f}°{'E' if lng_n >= 0 else 'W'}",
                "values": {
                    "pitch": round(float(p_sm[i]), 3),
                    "hz": hz_val,
                    "hooded": round(float(h_sm[i]), 3),
                    "rough": round(float(r_sm[i]), 2),
                },
            }
        )

    place_defs = [
        ("uk", "UK & Ireland", "UK & Ireland", 54.0, -3.5),
        ("france_iberia", "France & Iberia", "France & Iberia", 44.5, -1.0),
        ("germany_alps", "Germany & Alps", "Germany & Alps", 50.0, 9.5),
        ("scandinavia", "Scandinavia", "Scandinavia", 60.5, 15.5),
        ("east_europe", "Eastern Europe", "Eastern Europe", 52.5, 22.0),
        ("south_europe", "Italy & Balkans", "Italy & Balkans", 42.5, 16.5),
    ]
    places = []
    for key, name, short, plat, plng in place_defs:
        sub = [p for p in people if eu_place_key(p["lat"], p["lng"]) == key]
        if not sub:
            continue
        px, py = proj(plat, plng)
        m_st = float(np.mean([p["f0_st"] for p in sub]))
        places.append(
            {
                "key": key,
                "name": name,
                "short": short,
                "people": len(sub),
                "x": round(float(px), 1),
                "y": round(float(-py), 1),
                "values": {
                    "pitch": round(m_st - mean_st, 3),
                    "hz": round(float(440.0 * 2.0 ** (m_st / 12.0))),
                    "hooded": round(float(np.mean([p["hooded"] for p in sub])), 3),
                    "rough": round(float(np.mean([p["rough"] for p in sub]) - mean_rough), 2),
                },
            }
        )

    doc = {
        "id": "europe",
        "speciesLabel": "Carrion & Hooded Crow",
        "recordings": len(m),
        "people": len(people),
        "box": list(box),
        "size": hex_size,
        "averageHz": avg_hz,
        "land": land_path,
        "neighbours": far_path,
        "lakes": "",
        "overlayLine": hybrid_path,
        "overlayLabel": "Elbe–Alpine hybrid zone",
        "places": places,
        "hexagons": hexagons,
    }
    OUT_EUROPE.write_text(json.dumps(doc, separators=(",", ":")))
    print(f"Wrote {OUT_EUROPE} ({len(hexagons)} hexagons, {len(people)} people)")


def build_raven_map() -> None:
    """Build Common Raven hex maps (North America + Europe views) from experiment 0629."""
    m = json.loads((REPO / "data" / "experiments" / "0629-global-raven-dialects" / "measured.json").read_text())
    npz = np.load(REPO / "data" / "experiments" / "0629-global-raven-dialects" / "embeddings.npz")
    id2rec = {r["id"]: r for r in m}
    erecs = [id2rec[int(i)] for i in npz["ids"]]
    call_embs = npz["call_embs"]

    # Out-of-fold BirdNET probability of California/SW clade across all 718 embedded North American recordists
    na_idx = [i for i, r in enumerate(erecs) if r["region"].startswith("NA_")]
    X_na = call_embs[na_idx]
    y_na = np.array([1 if erecs[i]["region"] == "NA_Cal_SW" else 0 for i in na_idx], int)
    g_na = np.array([erecs[i]["person"] for i in na_idx])
    probs_na = np.zeros(len(na_idx), float)
    for tr, te in StratifiedGroupKFold(n_splits=5).split(X_na, y_na, g_na):
        sc = StandardScaler().fit(X_na[tr])
        pca = PCA(n_components=48, random_state=629).fit(sc.transform(X_na[tr]))
        clf = LogisticRegression(C=0.2, solver="liblinear", class_weight="balanced").fit(pca.transform(sc.transform(X_na[tr])), y_na[tr])
        probs_na[te] = clf.predict_proba(pca.transform(sc.transform(X_na[te])))[:, 1]
    id_to_cal_prob = {erecs[na_idx[k]]["id"]: float(probs_na[k]) for k in range(len(na_idx))}

    countries = json.loads((OUTLINES_DIR / "ne_50m_admin_0_countries.geojson").read_text())["features"]
    states = json.loads((OUTLINES_DIR / "ne_50m_admin_1_states_provinces.geojson").read_text())["features"]
    lakes = json.loads((OUTLINES_DIR / "ne_50m_lakes.geojson").read_text())["features"]

    # Global raven baselines (so NA vs Europe contrast is immediately visible on shared or regional scales)
    all_st = np.array([r["pitch_cep_st"] for r in m], float)
    all_dur = np.array([r["duration_ms"] for r in m], float)
    global_mean_st = float(all_st.mean())
    global_avg_hz = round(float(440.0 * 2.0 ** (global_mean_st / 12.0)))
    global_mean_dur = float(all_dur.mean())

    def build_view(view_key: str, label: str, proj, box, hex_size: float, land_f, far_f, lake_f, recs: list[dict], place_defs: list[tuple], include_model: bool) -> dict:
        pts = np.array([[float(proj(r["lat"], r["lng"])[0]), float(-proj(r["lat"], r["lng"])[1])] for r in recs], float)
        p_st = np.array([r["pitch_cep_st"] for r in recs], float)
        dur = np.array([r["duration_ms"] for r in recs], float)
        v_mean_st = float(p_st.mean())
        v_avg_hz = round(float(440.0 * 2.0 ** (v_mean_st / 12.0)))
        v_mean_dur = float(dur.mean())

        qr = hex_axial(pts[:, 0], pts[:, 1], hex_size)
        cand = set()
        for q, r in qr:
            for dq, dr in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)):
                nq, nr = int(q + dq), int(r + dr)
                cx, cy = hex_center(nq, nr, hex_size)
                if box[0] + 60 <= cx <= box[2] - 60 and box[1] + 60 <= cy <= box[3] - 60:
                    cand.add((nq, nr))
        cand_list = sorted(cand)
        centers = np.array([hex_center(q, r, hex_size) for q, r in cand_list], float)

        reach = 360.0 if view_key == "na" else 280.0
        radius = 320.0 if view_key == "na" else 260.0
        p_sm, cnt = smooth_to_centers(centers, pts, p_st - global_mean_st, reach_km=reach, min_people=3, local_radius_km=radius)
        d_sm, _ = smooth_to_centers(centers, pts, dur - global_mean_dur, reach_km=reach, min_people=3, local_radius_km=radius)

        if include_model:
            em_idx = [i for i, r in enumerate(recs) if r["id"] in id_to_cal_prob]
            em_pts = pts[em_idx]
            em_probs = np.array([id_to_cal_prob[recs[i]["id"]] for i in em_idx], float)
            m_sm, _ = smooth_to_centers(centers, em_pts, em_probs, reach_km=320.0, min_people=2, local_radius_km=340.0)
        else:
            m_sm = np.full(len(centers), np.nan)

        def assign_place(r_dict: dict) -> str:
            if view_key == "na":
                return r_dict["region"]
            lat, lng = r_dict["lat"], r_dict["lng"]
            if lat >= 55.5:
                return "eu_north"
            if lng < 8.0:
                return "eu_west"
            return "eu_central_east"

        hexagons = []
        for i, (q, r) in enumerate(cand_list):
            if not np.isfinite(p_sm[i]):
                continue
            cx, cy = centers[i]
            near = int(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy).argmin())
            rn = recs[near]
            vals = {
                "pitch": round(float(p_sm[i]), 3),
                "hz": round(float(global_avg_hz * 2.0 ** (p_sm[i] / 12.0))),
                "dur": round(float(d_sm[i]), 1),
                "ms": round(float(global_mean_dur + d_sm[i])),
            }
            if include_model and np.isfinite(m_sm[i]):
                vals["cal"] = round(float(m_sm[i]), 3)
            hexagons.append(
                {
                    "x": round(float(cx), 1),
                    "y": round(float(cy), 1),
                    "people": int(cnt[i]),
                    "place": assign_place(rn),
                    "where": f"{rn['lat']:.1f}°N, {abs(rn['lng']):.1f}°{'W' if rn['lng'] < 0 else 'E'}",
                    "values": vals,
                }
            )

        places = []
        for key, name, short, plat, plng in place_defs:
            sub = [r for r in recs if assign_place(r) == key]
            if not sub:
                continue
            px, py = proj(plat, plng)
            mst = float(np.mean([r["pitch_cep_st"] for r in sub]))
            mdur = float(np.mean([r["duration_ms"] for r in sub]))
            pvals = {
                "pitch": round(mst - global_mean_st, 3),
                "hz": round(float(440.0 * 2.0 ** (mst / 12.0))),
                "dur": round(mdur - global_mean_dur, 1),
                "ms": round(mdur),
            }
            if include_model:
                c_probs = [id_to_cal_prob[r["id"]] for r in sub if r["id"] in id_to_cal_prob]
                if c_probs:
                    pvals["cal"] = round(float(np.mean(c_probs)), 3)
            places.append(
                {
                    "key": key,
                    "name": name,
                    "short": short,
                    "people": len(sub),
                    "x": round(float(px), 1),
                    "y": round(float(-py), 1),
                    "values": pvals,
                }
            )

        return {
            "key": view_key,
            "label": label,
            "recordings": len(recs),
            "people": len(recs),
            "box": list(box),
            "size": hex_size,
            "averageHz": global_avg_hz,
            "viewAverageHz": v_avg_hz,
            "averageMs": round(global_mean_dur),
            "viewAverageMs": round(v_mean_dur),
            "land": project_svg_path(land_f, proj, box, tol_km=10.0),
            "neighbours": project_svg_path(far_f, proj, box, tol_km=12.0),
            "lakes": project_svg_path(lake_f, proj, box, tol_km=8.0) if lake_f else "",
            "places": places,
            "hexagons": hexagons,
        }

    na_proj = Albers()
    na_box = (-3450.0, -2550.0, 3230.0, 1650.0)
    na_land = [f for f in states if f["properties"].get("iso_a2") in ("US", "CA")]
    na_far = [f for f in countries if f["properties"].get("ADMIN") == "Mexico"]
    na_lakes = [f for f in lakes if f["properties"].get("scalerank", 99) <= 1]
    na_recs = [r for r in m if r["region"].startswith("NA_")]
    na_places = [
        ("NA_Cal_SW", "California & Southwest", "California & SW", 34.5, -118.0),
        ("NA_PNW_AK", "Pacific NW & Alaska", "PNW & Alaska", 50.5, -126.0),
        ("NA_Rockies_Int", "Rockies & Interior", "Rockies & Interior", 44.0, -108.0),
        ("NA_East_NE", "East & Northeast", "East & Northeast", 45.0, -72.0),
    ]

    eu_proj = AlbersCustom(lat1=43.0, lat2=62.0, lat0=52.0, lon0=10.0)
    eu_box = (-1950.0, -1850.0, 2150.0, 1750.0)
    eu_land = [f for f in countries if f["properties"].get("CONTINENT") == "Europe" or f["properties"].get("ADMIN") in ("Turkey", "Cyprus")]
    eu_far = [f for f in countries if f["properties"].get("CONTINENT") in ("Africa", "Asia") and f["properties"].get("ADMIN") not in ("Turkey", "Cyprus")]
    eu_recs = [r for r in m if r["region"] == "Europe"]
    eu_places = [
        ("eu_west", "Western Europe", "Western Europe", 46.5, -2.0),
        ("eu_north", "Northern Europe", "Northern Europe", 61.5, 16.0),
        ("eu_central_east", "Central & Eastern Europe", "Central & East", 48.0, 18.0),
    ]

    na_view = build_view("na", "North America", na_proj, na_box, 120.0, na_land, na_far, na_lakes, na_recs, na_places, include_model=True)
    eu_view = build_view("eu", "Europe", eu_proj, eu_box, 100.0, eu_land, eu_far, [], eu_recs, eu_places, include_model=False)

    doc = {
        "id": "ravens",
        "speciesLabel": "Common Raven",
        "people": len(m),
        "globalAverageHz": global_avg_hz,
        "globalAverageMs": round(global_mean_dur),
        "views": [na_view, eu_view],
    }
    OUT_RAVEN.write_text(json.dumps(doc, separators=(",", ":")))
    print(f"Wrote {OUT_RAVEN} (NA: {len(na_view['hexagons'])} hexes, EU: {len(eu_view['hexagons'])} hexes)")


def main() -> None:
    build_timescale()
    build_europe_map()
    build_raven_map()


if __name__ == "__main__":
    main()
