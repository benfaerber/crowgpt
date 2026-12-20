"""0628: Carrion and Hooded Crows across the European hybrid zone.

Model-free acoustic comparison (zero BirdNET species-label circularity) across
all geo-located European Carrion and Hooded Crow recordists in corvid.db:
  - Q2a: Overall Carrion vs. Hooded acoustic divergence (recordist-grouped)
  - Q2b: Distance-matched hybrid-zone step test (50-350 km) + transect
  - Q2c: Within-species regional accents (UK vs. France vs. Germany; North vs. Central vs. East)
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DB = ROOT / "data" / "corvid.db"
OUT_DATA = ROOT / "data" / "experiments" / HERE.name
OUT_DATA.mkdir(parents=True, exist_ok=True)

SR = 16000
HOP = 160
MAX_DECODE_S = 45
BAND = (300, 4500)
WORKERS = min(12, os.cpu_count() or 4)
RNG_SEED = 628
BOOT_DRAWS = 5000
MAX_PER_PERSON = 3

# Approximate European Carrion/Hooded hybrid zone polyline (lat, lon) from Jutland through Elbe/Alps to NW Italy
HYBRID_LINE = np.array(
    [
        [55.5, 9.5],   # Southern Jutland / Schleswig
        [53.5, 10.2],  # Hamburg / Lower Elbe
        [52.0, 11.6],  # Magdeburg / Middle Elbe
        [50.5, 12.2],  # Saxony / West Bohemia
        [48.5, 13.0],  # Lower Bavaria / Upper Austria
        [47.0, 11.5],  # Tyrol / Brenner Alps
        [45.8, 8.8],   # Lombardy / Piedmont
        [44.4, 8.4],   # Liguria
    ],
    dtype=float,
)

FEATURES = ["pitch_cep_st", "roughness_db", "duration_ms", "fwhm_ms", "centroid_hz", "low_mid_ratio"]


def semitones(hz: float | np.ndarray) -> float | np.ndarray:
    return 12.0 * np.log2(np.asarray(hz, dtype=float) / 440.0)


def archive_label(raw_source: str) -> str:
    s = (raw_source or "").lower()
    if s == "macaulay":
        return "macaulay"
    if s in ("xeno_canto", "xeno-canto"):
        return "xeno-canto"
    return f"other_{hashlib.sha1(s.encode()).hexdigest()[:6]}"


def resolve_path(fp: str | None) -> Path | None:
    if not fp:
        return None
    p = Path(fp)
    if p.exists():
        return p
    p2 = ROOT / fp
    return p2 if p2.exists() else None


def haversine_km(lat1, lon1, lat2, lon2):
    r1, o1, r2, o2 = np.radians(lat1), np.radians(lon1), np.radians(lat2), np.radians(lon2)
    h = np.sin((r2 - r1) / 2.0) ** 2 + np.cos(r1) * np.cos(r2) * np.sin((o2 - o1) / 2.0) ** 2
    return 12742.0 * np.arcsin(np.sqrt(np.clip(h, 0.0, 1.0)))


def signed_dist_to_hybrid_km(lat: float, lon: float) -> float:
    """Approximate signed km from Elbe-Alpine hybrid line (negative = West/Carrion side, positive = East/Hooded side)."""
    # Interpolate reference longitude at this latitude (clamped to polyline lat bounds)
    lats = HYBRID_LINE[:, 0][::-1]
    lons = HYBRID_LINE[:, 1][::-1]
    ref_lon = float(np.interp(lat, lats, lons))
    # Distance to nearest segment vertex (approx perpendicular km)
    d_km = float(np.min(haversine_km(lat, lon, HYBRID_LINE[:, 0], HYBRID_LINE[:, 1])))
    sign = 1.0 if lon >= ref_lon else -1.0
    # Note: British Isles / Scotland has its own northern Hooded zone; keep distance signed by East/West for continental Europe
    return sign * d_km


def decode_audio(path: Path) -> np.ndarray | None:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-t", str(MAX_DECODE_S), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True, timeout=20)
    except Exception:
        return None
    if not proc.stdout:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    return y if len(y) >= SR else None


def measure_calls(y: np.ndarray) -> dict | None:
    sos = butter(4, BAND, btype="bandpass", fs=SR, output="sos")
    y = sosfiltfilt(sos, y).astype(np.float32)

    win = 400
    n_frames = (len(y) - win) // HOP + 1
    if n_frames < 50:
        return None
    padded = np.pad(y, (win // 2, win // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, win)[::HOP][:n_frames]
    taper = np.hanning(win).astype(np.float32)
    power = np.empty((n_frames, win // 2 + 1), dtype=np.float32)
    for i in range(0, n_frames, 2000):
        spec = np.fft.rfft(frames[i : i + 2000] * taper, axis=1)
        power[i : i + 2000] = spec.real**2 + spec.imag**2

    b_lo, b_hi = int(600 * win / SR), int(3800 * win / SR) + 1
    band_db = uniform_filter1d(10.0 * np.log10(power[:, b_lo:b_hi].sum(1) + 1e-12), 3, mode="nearest")
    live = band_db[band_db > -85]
    if len(live) < 20:
        return None
    floor = float(np.percentile(live, 20))

    free = np.ones(n_frames, dtype=bool)
    calls = []
    for pk in np.argsort(-band_db, kind="stable"):
        if band_db[pk] < floor + 12.0:
            break
        if not free[pk]:
            continue
        th = band_db[pk] - 10.0
        a = int(pk)
        while a > 0 and band_db[a - 1] >= th:
            a -= 1
        b = int(pk) + 1
        while b < n_frames and band_db[b] >= th:
            b += 1
        clash = not free[a:b].all()
        free[max(0, a - 3) : min(n_frames, b + 3)] = False
        if clash or not (8 <= b - a <= 90):
            continue
        flank = np.concatenate([band_db[max(0, a - 12) : max(0, a - 3)], band_db[min(n_frames, b + 3) : min(n_frames, b + 12)]])
        if len(flank) < 4 or np.median(flank) > band_db[pk] - 8.0:
            continue
        h_th = band_db[pk] - 6.0
        ha = int(pk)
        while ha > a and band_db[ha - 1] >= h_th:
            ha -= 1
        hb = int(pk) + 1
        while hb < b and band_db[hb] >= h_th:
            hb += 1
        calls.append((a, b, float(band_db[pk] - floor), (b - a) * 10.0, (hb - ha) * 10.0))
        if len(calls) >= 8:
            break

    if not calls:
        return None

    fw, nfft = 640, 8192
    hz = np.arange(nfft // 2 + 1) * SR / nfft
    cep_mask = (hz >= 450) & (hz <= 4000)
    cep_n = int(cep_mask.sum())
    cep_x = np.arange(cep_n)
    cep_win = np.hanning(cep_n)
    cep_pad = 16 * cep_n
    step = SR / nfft
    with np.errstate(divide="ignore"):
        periods = cep_pad * step / np.arange(cep_pad // 2 + 1)
    in_range = (periods >= 180.0) & (periods <= 980.0)

    c_mask = (hz >= 400) & (hz <= 4200)
    lo_mask = (hz >= 350) & (hz <= 1200)
    mid_mask = (hz > 1200) & (hz <= 3500)
    hz_c = hz[c_mask]

    y_pad = np.pad(y, (fw // 2, fw // 2))
    ftaper = np.hanning(fw).astype(np.float32)

    vals = defaultdict(list)
    for a, b, snr, dur_ms, fwhm_ms in calls:
        span = max(3, b - a)
        c0 = a + int(0.15 * span)
        c1 = max(c0 + 2, b - int(0.15 * span))
        fidx = np.arange(c0, min(c1, n_frames))
        if len(fidx) < 2:
            continue
        segs = np.stack([y_pad[f * HOP : f * HOP + fw] for f in fidx]) * ftaper
        mag = np.abs(np.fft.rfft(segs, nfft, axis=1))
        spec_db = 20.0 * np.log10(mag + 1e-7)

        # Cepstral spacing (180-980 Hz, immune to comb aliasing on low/rough crows)
        band = spec_db[:, cep_mask]
        coeffs = np.polyfit(cep_x, band.T, 2)
        trend = coeffs[0][None, :] * (cep_x[:, None] ** 2) + coeffs[1][None, :] * cep_x[:, None] + coeffs[2][None, :]
        ripple = np.abs(np.fft.rfft((band - trend.T) * cep_win[None, :], cep_pad, axis=1)).mean(0)
        pks, _ = find_peaks(np.where(in_range, ripple, 0.0))
        pks = pks[in_range[pks]]
        if not len(pks):
            continue
        best = pks[ripple[pks].argmax()]
        p_cep = float(periods[best])
        prom = float(ripple[best] / (np.median(ripple[in_range]) + 1e-9))
        if prom < 1.7:
            continue

        # Harmonic contrast at cepstral f0
        mean_db = spec_db.mean(0)
        h_vals, m_vals = [], []
        for k in range(1, 9):
            fh = k * p_cep
            if fh > 4000:
                break
            if fh >= 400:
                idx = int(round(fh / step))
                h_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].max()))
            fm = (k + 0.5) * p_cep
            if 400 <= fm <= 4000:
                idx = int(round(fm / step))
                m_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].min()))
        if len(h_vals) < 3 or len(m_vals) < 2:
            continue
        rough = float(np.mean(h_vals) - np.mean(m_vals))
        if rough < 1.5:
            continue

        # Spectral centroid & low/mid energy ratio
        pw = (mag**2).mean(0)
        centroid = float(np.sum(hz_c * pw[c_mask]) / (np.sum(pw[c_mask]) + 1e-12))
        lm_ratio = float(10.0 * np.log10((pw[lo_mask].sum() + 1e-12) / (pw[mid_mask].sum() + 1e-12)))

        vals["pitch_cep_hz"].append(p_cep)
        vals["pitch_cep_st"].append(float(semitones(p_cep)))
        vals["roughness_db"].append(rough)
        vals["duration_ms"].append(dur_ms)
        vals["fwhm_ms"].append(fwhm_ms)
        vals["centroid_hz"].append(centroid)
        vals["low_mid_ratio"].append(lm_ratio)
        vals["snr_db"].append(snr)

    if not vals["pitch_cep_hz"]:
        return None
    out = {"n_calls": len(vals["pitch_cep_hz"])}
    for k, arr in vals.items():
        out[k] = float(np.median(arr))
    return out


def worker(item: tuple) -> dict | None:
    rid, path_str, meta = item
    y = decode_audio(Path(path_str))
    if y is None:
        return None
    m = measure_calls(y)
    if m is None:
        return None
    m.update(meta)
    m["id"] = rid
    return m


def bootstrap_diff(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> dict:
    a, b = np.asarray(a, float), np.asarray(b, float)
    diff = float(b.mean() - a.mean())
    if len(a) < 5 or len(b) < 5:
        return {"n_a": len(a), "n_b": len(b), "diff": round(diff, 4), "ci": None, "p": None}
    ia = rng.integers(0, len(a), size=(BOOT_DRAWS, len(a)))
    ib = rng.integers(0, len(b), size=(BOOT_DRAWS, len(b)))
    boots = b[ib].mean(1) - a[ia].mean(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    pooled = np.concatenate([a, b])
    na = len(a)
    ge = 0
    for _ in range(BOOT_DRAWS):
        perm = rng.permutation(pooled)
        if abs(perm[na:].mean() - perm[:na].mean()) >= abs(diff):
            ge += 1
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": round(float(a.mean()), 4),
        "mean_b": round(float(b.mean()), 4),
        "diff": round(diff, 4),
        "ci": [round(float(lo), 4), round(float(hi), 4)],
        "p": round(float((ge + 1) / (BOOT_DRAWS + 1)), 5),
    }


def eval_classifier(people: list[dict], cols: list[str], rng: np.random.Generator, n_perm: int = 1000) -> dict:
    X = np.array([[p[c] for c in cols] for p in people], dtype=float)
    y = np.array([1 if p["species"] == "hooded-crow" else 0 for p in people], dtype=int)
    groups = np.array([p["person"] for p in people])
    if len(np.unique(y)) < 2 or len(y) < 30:
        return {"n": len(y), "auc": None}

    def cv_score(y_vec):
        cv = StratifiedGroupKFold(n_splits=5)
        probs = np.zeros(len(y_vec), dtype=float)
        for tr, te in cv.split(X, y_vec, groups):
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.2, class_weight="balanced", max_iter=500))
            clf.fit(X[tr], y_vec[tr])
            probs[te] = clf.predict_proba(X[te])[:, 1]
        return float(roc_auc_score(y_vec, probs)), float(balanced_accuracy_score(y_vec, probs >= 0.5))

    auc, bacc = cv_score(y)
    # Bootstrap people for CI (holding out-of-fold probs? better: refit or resample OOF)
    cv = StratifiedGroupKFold(n_splits=5)
    probs = np.zeros(len(y), dtype=float)
    for tr, te in cv.split(X, y, groups):
        clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.2, class_weight="balanced", max_iter=500))
        clf.fit(X[tr], y[tr])
        probs[te] = clf.predict_proba(X[te])[:, 1]
    boot_aucs = []
    for _ in range(1000):
        idx = rng.integers(0, len(y), size=len(y))
        if len(np.unique(y[idx])) == 2:
            boot_aucs.append(roc_auc_score(y[idx], probs[idx]))
    lo, hi = np.percentile(boot_aucs, [2.5, 97.5])
    # Permutation test (shuffle species across people)
    ge = 0
    for _ in range(n_perm):
        yp = rng.permutation(y)
        p_auc, _ = cv_score(yp)
        if p_auc >= auc:
            ge += 1
    return {
        "n_people": int(len(y)),
        "n_carrion": int((y == 0).sum()),
        "n_hooded": int((y == 1).sum()),
        "auc": round(auc, 4),
        "auc_ci": [round(float(lo), 4), round(float(hi), 4)],
        "balanced_acc": round(bacc, 4),
        "perm_p": round(float((ge + 1) / (n_perm + 1)), 5),
    }


def hybrid_step_test(people: list[dict], rng: np.random.Generator, d_lo: float = 50.0, d_hi: float = 350.0) -> dict:
    """Compare acoustic distance of cross-species vs same-species pairs matched on 50-350 km geographic distance."""
    # Continental Europe only (exclude British Isles so UK/Scotland island boundary doesn't mix with Elbe-Alpine)
    cont = [p for p in people if not (p["lng"] < 2.0 and p["lat"] > 49.5)]
    if len(cont) < 40:
        return {"n_people": len(cont)}
    X = np.array([[p[c] for c in FEATURES] for p in cont], dtype=float)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    lats = np.array([p["lat"] for p in cont])
    lons = np.array([p["lng"] for p in cont])
    sp = np.array([1 if p["species"] == "hooded-crow" else 0 for p in cont])
    # Pairwise geographic and acoustic distances
    n = len(cont)
    geo = haversine_km(lats[:, None], lons[:, None], lats[None, :], lons[None, :])
    ac = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).mean(axis=2))
    iu, ju = np.triu_indices(n, k=1)
    mask = (geo[iu, ju] >= d_lo) & (geo[iu, ju] <= d_hi)
    iu, ju = iu[mask], ju[mask]
    d_ac = ac[iu, ju]
    d_geo = geo[iu, ju]
    same = sp[iu] == sp[ju]
    cross = ~same
    if cross.sum() < 20 or same.sum() < 20:
        return {"n_cross": int(cross.sum()), "n_same": int(same.sum())}

    obs_cross = float(d_ac[cross].mean())
    obs_same = float(d_ac[same].mean())
    obs_diff = obs_cross - obs_same

    # Also pitch-only difference
    p_st = np.array([p["pitch_cep_st"] for p in cont])
    dp = np.abs(p_st[iu] - p_st[ju])
    obs_pitch_diff = float(dp[cross].mean() - dp[same].mean())

    # Permutation test: shuffle species labels ONLY among people within 350 km of the hybrid zone
    near_idx = np.where(np.abs([p["dist_hybrid_km"] for p in cont]) <= 350.0)[0]
    ge = 0
    n_perm = 2000
    for _ in range(n_perm):
        sp_p = sp.copy()
        sp_p[near_idx] = rng.permutation(sp[near_idx])
        c_m = sp_p[iu] != sp_p[ju]
        s_m = ~c_m
        if c_m.sum() > 0 and s_m.sum() > 0:
            if float(d_ac[c_m].mean() - d_ac[s_m].mean()) >= obs_diff:
                ge += 1
    return {
        "dist_band_km": [d_lo, d_hi],
        "n_continental_people": int(n),
        "n_cross_pairs": int(cross.sum()),
        "n_same_pairs": int(same.sum()),
        "mean_geo_cross_km": round(float(d_geo[cross].mean()), 1),
        "mean_geo_same_km": round(float(d_geo[same].mean()), 1),
        "acoustic_dist_cross": round(obs_cross, 4),
        "acoustic_dist_same": round(obs_same, 4),
        "excess_cross_minus_same": round(obs_diff, 4),
        "pitch_abs_diff_cross_st": round(float(dp[cross].mean()), 4),
        "pitch_abs_diff_same_st": round(float(dp[same].mean()), 4),
        "pitch_excess_st": round(obs_pitch_diff, 4),
        "perm_p": round(float((ge + 1) / (n_perm + 1)), 5),
    }


def main():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT id, slug, source, lat, lng, raw, recordist, file_path
        FROM recordings
        WHERE downloaded = 1 AND slug IN ('carrion-crow', 'hooded-crow')
        """
    ).fetchall()
    conn.close()

    rng = np.random.default_rng(RNG_SEED)
    by_sp_person = defaultdict(list)
    for rid, slug, src, lat, lng, raw, rec, fp in rows:
        path = resolve_path(fp)
        if path is None:
            continue
        if lng is None and raw:
            try:
                d = json.loads(raw)
                lon = d.get("lon") or d.get("lng")
                if lon not in (None, ""):
                    lng = float(lon)
                if lat is None and d.get("lat") not in (None, ""):
                    lat = float(d["lat"])
            except Exception:
                pass
        if lat is None or lng is None:
            continue
        if not (35.0 <= lat <= 72.0 and -12.0 <= lng <= 45.0):
            continue
        person = (rec or "").strip().lower() or f"anon_{rid}"
        meta = {
            "species": slug,
            "lat": float(lat),
            "lng": float(lng),
            "dist_hybrid_km": round(signed_dist_to_hybrid_km(float(lat), float(lng)), 1),
            "archive": archive_label(src),
            "person": f"{slug}:{person}",
            "raw_person": person,
        }
        by_sp_person[(slug, person)].append((rid, str(path), meta))

    selected = []
    for key in sorted(by_sp_person.keys()):
        items = sorted(by_sp_person[key], key=lambda t: t[0])
        rng.shuffle(items)
        selected.extend(items[:MAX_PER_PERSON])

    print(f"Measuring {len(selected)} European Carrion/Hooded recordings across {WORKERS} workers...", flush=True)
    measured = []
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        for res in ex.map(worker, selected, chunksize=8):
            if res is not None:
                measured.append(res)
    print(f"Usable harmonic recordings: {len(measured)} / {len(selected)}", flush=True)
    (OUT_DATA / "measured.json").write_text(json.dumps(measured, indent=2))

    # Aggregate to one row per (species, person)
    grouped = defaultdict(list)
    for r in measured:
        grouped[r["person"]].append(r)
    people = []
    for pkey, rs in grouped.items():
        row = {
            "person": rs[0]["raw_person"],
            "species": rs[0]["species"],
            "archive": rs[0]["archive"],
            "n_recs": len(rs),
            "lat": float(np.median([r["lat"] for r in rs])),
            "lng": float(np.median([r["lng"] for r in rs])),
            "dist_hybrid_km": float(np.median([r["dist_hybrid_km"] for r in rs])),
        }
        for col in FEATURES + ["pitch_cep_hz", "snr_db"]:
            row[col] = float(np.median([r[col] for r in rs]))
        people.append(row)

    carrion = [p for p in people if p["species"] == "carrion-crow"]
    hooded = [p for p in people if p["species"] == "hooded-crow"]

    # Q2a: Feature-by-feature Hooded minus Carrion + recordist-grouped classifier
    feat_diffs = {
        c: bootstrap_diff([p[c] for p in carrion], [p[c] for p in hooded], rng)
        for c in FEATURES + ["pitch_cep_hz", "snr_db"]
    }
    clf_all = eval_classifier(people, FEATURES, rng, n_perm=500)
    clf_snr = eval_classifier(people, ["snr_db"], rng, n_perm=500)
    clf_xc = eval_classifier([p for p in people if p["archive"] == "xeno-canto"], FEATURES, rng, n_perm=300)
    clf_other = eval_classifier([p for p in people if p["archive"] != "xeno-canto"], FEATURES, rng, n_perm=300)

    # Q2b: Distance-matched hybrid-zone step test + signed distance transect
    step = hybrid_step_test(people, rng, d_lo=50.0, d_hi=350.0)
    step_tight = hybrid_step_test(people, rng, d_lo=50.0, d_hi=200.0)

    cont = [p for p in people if not (p["lng"] < 2.0 and p["lat"] > 49.5)]
    bins = [(-2000, -400), (-400, -150), (-150, 0), (0, 150), (150, 400), (400, 3000)]
    transect = []
    for lo, hi in bins:
        sub = [p for p in cont if lo <= p["dist_hybrid_km"] < hi]
        sub_c = [p for p in sub if p["species"] == "carrion-crow"]
        sub_h = [p for p in sub if p["species"] == "hooded-crow"]
        transect.append(
            {
                "bin_km": f"{lo}..{hi}",
                "n_people": len(sub),
                "n_carrion": len(sub_c),
                "n_hooded": len(sub_h),
                "pitch_hz_med": round(float(np.median([p["pitch_cep_hz"] for p in sub])), 1) if sub else None,
                "pitch_st_mean": round(float(np.mean([p["pitch_cep_st"] for p in sub])), 3) if sub else None,
                "roughness_db_mean": round(float(np.mean([p["roughness_db"] for p in sub])), 3) if sub else None,
                "duration_ms_mean": round(float(np.mean([p["duration_ms"] for p in sub])), 1) if sub else None,
                "centroid_hz_mean": round(float(np.mean([p["centroid_hz"] for p in sub])), 1) if sub else None,
            }
        )

    # Q2c: Within-species European accents
    c_uk = [p for p in carrion if p["lng"] < 2.0 and p["lat"] > 49.5]
    c_fr = [p for p in carrion if p["lng"] < 6.0 and p["lat"] <= 49.5]
    c_de = [p for p in carrion if p["lng"] >= 6.0]
    h_scand = [p for p in hooded if p["lat"] >= 56.0]
    h_cent = [p for p in hooded if 45.0 <= p["lat"] < 56.0 and p["lng"] < 22.0]
    h_east = [p for p in hooded if p["lng"] >= 22.0 or p["lat"] < 45.0]

    within_species = {
        "carrion_uk_vs_germany": {
            m: bootstrap_diff([p[m] for p in c_de], [p[m] for p in c_uk], rng)
            for m in ("pitch_cep_st", "roughness_db", "duration_ms", "centroid_hz")
        },
        "carrion_france_vs_germany": {
            m: bootstrap_diff([p[m] for p in c_de], [p[m] for p in c_fr], rng)
            for m in ("pitch_cep_st", "roughness_db", "duration_ms", "centroid_hz")
        },
        "carrion_uk_vs_france": {
            m: bootstrap_diff([p[m] for p in c_fr], [p[m] for p in c_uk], rng)
            for m in ("pitch_cep_st", "roughness_db", "duration_ms", "centroid_hz")
        },
        "hooded_scandinavia_vs_central": {
            m: bootstrap_diff([p[m] for p in h_cent], [p[m] for p in h_scand], rng)
            for m in ("pitch_cep_st", "roughness_db", "duration_ms", "centroid_hz")
        },
        "hooded_east_vs_central": {
            m: bootstrap_diff([p[m] for p in h_cent], [p[m] for p in h_east], rng)
            for m in ("pitch_cep_st", "roughness_db", "duration_ms", "centroid_hz")
        },
    }

    results = {
        "counts": {
            "selected_recordings": len(selected),
            "usable_recordings": len(measured),
            "carrion_people": len(carrion),
            "hooded_people": len(hooded),
        },
        "q2a_hooded_minus_carrion": feat_diffs,
        "q2a_classifier_6feat": clf_all,
        "q2a_classifier_snr_only": clf_snr,
        "q2a_classifier_xenocanto": clf_xc,
        "q2a_classifier_other_archives": clf_other,
        "q2b_hybrid_step_50_350km": step,
        "q2b_hybrid_step_50_200km": step_tight,
        "q2b_transect": transect,
        "q2c_within_species_accents": within_species,
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
