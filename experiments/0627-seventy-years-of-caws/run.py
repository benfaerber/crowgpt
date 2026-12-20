"""0627: Seventy years of American Crow calls (1948-2026).

Tests (1) whether American Crow pitch, roughness, or duration drifted across
decades once band-limited to a common 350-4,200 Hz archival passband and
controlled for tape noise, SNR, season, and archive; and (2) whether the
West-vs-East pitch accent was already present in historical recordings.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DB = ROOT / "data" / "corvid.db"
OUT_DATA = ROOT / "data" / "experiments" / HERE.name
OUT_DATA.mkdir(parents=True, exist_ok=True)

SR = 16000
HOP = 160  # 10 ms
MAX_DECODE_S = 60
BAND_ARCHIVAL = (350, 4200)
WORKERS = min(12, os.cpu_count() or 4)
RNG_SEED = 627
BOOT_DRAWS = 5000


def semitones(hz: float | np.ndarray) -> float | np.ndarray:
    return 12.0 * np.log2(np.asarray(hz, dtype=float) / 440.0)


def archive_label(raw_source: str) -> str:
    """Keep only cleared public archive names; anonymize others deterministically."""
    s = (raw_source or "").lower()
    if s == "macaulay":
        return "macaulay"
    if s in ("xeno_canto", "xeno-canto"):
        return "xeno-canto"
    h = hashlib.sha1(s.encode()).hexdigest()[:6]
    return f"other_{h}"


def resolve_path(fp: str | None) -> Path | None:
    if not fp:
        return None
    p = Path(fp)
    if p.exists():
        return p
    p2 = ROOT / fp
    if p2.exists():
        return p2
    return None


def decode_audio(path: Path, max_s: int = MAX_DECODE_S) -> np.ndarray | None:
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-t",
        str(max_s),
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-f",
        "f32le",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True, timeout=20)
    except Exception:
        return None
    if not proc.stdout:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    if len(y) < SR:
        return None
    return y


def archival_filter(y: np.ndarray) -> np.ndarray:
    sos = butter(4, BAND_ARCHIVAL, btype="bandpass", fs=SR, output="sos")
    return sosfiltfilt(sos, y).astype(np.float32)


def measure_waveform(y: np.ndarray, apply_passband: bool = True) -> dict | None:
    """Detect isolated calls and measure cepstral pitch, comb pitch, roughness, duration, SNR."""
    if apply_passband:
        y = archival_filter(y)
    win = 400  # 25 ms
    n_frames = (len(y) - win) // HOP + 1
    if n_frames < 50:
        return None
    padded = np.pad(y, (win // 2, win // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, win)[::HOP][:n_frames]
    taper = np.hanning(win).astype(np.float32)
    # Power spectrum in chunks
    n_bins = win // 2 + 1
    power = np.empty((n_frames, n_bins), dtype=np.float32)
    for i in range(0, n_frames, 2000):
        spec = np.fft.rfft(frames[i : i + 2000] * taper, axis=1)
        power[i : i + 2000] = (spec.real**2 + spec.imag**2)

    b_lo = int(700 * win / SR)
    b_hi = int(3800 * win / SR) + 1
    band_db = uniform_filter1d(10.0 * np.log10(power[:, b_lo:b_hi].sum(1) + 1e-12), 3, mode="nearest")
    live = band_db[band_db > -85]
    if len(live) < 20:
        return None
    floor = float(np.percentile(live, 20))

    # Find up to 12 clearest isolated calls (80..800 ms)
    free = np.ones(n_frames, dtype=bool)
    calls = []
    order = np.argsort(-band_db, kind="stable")
    for pk in order:
        if band_db[pk] < floor + 12.0:
            break
        if not free[pk]:
            continue
        thresh = band_db[pk] - 10.0
        a = int(pk)
        while a > 0 and band_db[a - 1] >= thresh:
            a -= 1
        b = int(pk) + 1
        while b < n_frames and band_db[b] >= thresh:
            b += 1
        clash = not free[a:b].all()
        free[max(0, a - 3) : min(n_frames, b + 3)] = False
        dur_frames = b - a
        if clash or not (8 <= dur_frames <= 80):
            continue
        # Flank isolation check
        flank_l = band_db[max(0, a - 12) : max(0, a - 3)]
        flank_r = band_db[min(n_frames, b + 3) : min(n_frames, b + 12)]
        flanks = np.concatenate([flank_l, flank_r])
        if len(flanks) < 4:
            continue
        if np.median(flanks) > band_db[pk] - 8.0:
            continue
        # FWHM (-6 dB)
        h_th = band_db[pk] - 6.0
        ha = int(pk)
        while ha > a and band_db[ha - 1] >= h_th:
            ha -= 1
        hb = int(pk) + 1
        while hb < b and band_db[hb] >= h_th:
            hb += 1
        calls.append((a, b, int(pk), float(band_db[pk] - floor), (b - a) * 10.0, (hb - ha) * 10.0))
        if len(calls) >= 8:
            break

    if not calls:
        return None

    # Fine log-spectrum for cepstral pitch (0346 method) and harmonic contrast
    fw = 640  # 40 ms
    nfft = 8192
    hz = np.arange(nfft // 2 + 1) * SR / nfft
    cep_mask = (hz >= 500) & (hz <= 3800)
    cep_n = int(cep_mask.sum())
    cep_x = np.arange(cep_n)
    cep_win = np.hanning(cep_n)
    cep_pad = 16 * cep_n
    step = SR / nfft
    with np.errstate(divide="ignore"):
        periods = cep_pad * step / np.arange(cep_pad // 2 + 1)
    in_range = (periods >= 220.0) & (periods <= 980.0)

    # Comb grid (320..980 Hz in 0.25 semitone steps)
    comb_f0 = 440.0 * 2.0 ** (np.arange(-6.0, 14.0, 0.25) / 12.0)

    y_pad = np.pad(y, (fw // 2, fw // 2))
    ftaper = np.hanning(fw).astype(np.float32)

    pitches_cep, pitches_comb, roughs, durs, fwhms, snrs, clarity = [], [], [], [], [], [], []
    for a, b, pk, snr, dur_ms, fwhm_ms in calls:
        # Core frames around peak (inner 60% of call)
        span = max(3, b - a)
        c0 = a + int(0.15 * span)
        c1 = max(c0 + 2, b - int(0.15 * span))
        fidx = np.arange(c0, min(c1, n_frames))
        if len(fidx) < 2:
            continue
        segs = np.stack([y_pad[f * HOP : f * HOP + fw] for f in fidx]) * ftaper
        spec_db = 20.0 * np.log10(np.abs(np.fft.rfft(segs, nfft, axis=1)) + 1e-7)

        # 1. Cepstral spacing (0346 SpacingBySpectrumPeriod)
        band = spec_db[:, cep_mask]
        # Quadratic detrend per frame
        coeffs = np.polyfit(cep_x, band.T, 2)  # (3, n_f)
        trend = coeffs[0][None, :] * (cep_x[:, None] ** 2) + coeffs[1][None, :] * cep_x[:, None] + coeffs[2][None, :]
        detrended = band - trend.T
        ripple = np.abs(np.fft.rfft(detrended * cep_win[None, :], cep_pad, axis=1)).mean(0)
        pks, _ = find_peaks(np.where(in_range, ripple, 0.0))
        pks = pks[in_range[pks]]
        if len(pks):
            best = pks[ripple[pks].argmax()]
            p_cep = float(periods[best])
            prom = float(ripple[best] / (np.median(ripple[in_range]) + 1e-9))
        else:
            p_cep, prom = np.nan, np.nan

        # 2. Comb harmonic contrast & comb pitch on mean spectrum
        mean_db = spec_db.mean(0)
        best_c, best_f = -1e9, np.nan
        for f0 in comb_f0:
            harm_vals, mid_vals = [], []
            for k in range(1, 7):
                fh = k * f0
                if fh > 3900:
                    break
                if fh >= 450:
                    idx = int(round(fh / step))
                    harm_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].max()))
                fm = (k + 0.5) * f0
                if 450 <= fm <= 3900:
                    idx = int(round(fm / step))
                    mid_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].min()))
            if len(harm_vals) >= 3 and len(mid_vals) >= 2:
                contrast = float(np.mean(harm_vals) - np.mean(mid_vals))
                if contrast > best_c:
                    best_c, best_f = contrast, float(f0)

        # Require harmonic call (not pure click/noise)
        if np.isfinite(p_cep) and np.isfinite(best_f) and best_c > 2.0 and prom > 1.8:
            pitches_cep.append(p_cep)
            pitches_comb.append(best_f)
            roughs.append(best_c)
            durs.append(dur_ms)
            fwhms.append(fwhm_ms)
            snrs.append(snr)
            clarity.append(prom)

    if not pitches_cep:
        return None

    # Quiet bed extraction for noise-injection control (lowest 15% frames)
    quiet_frames = np.where(band_db <= floor + 3.0)[0]
    quiet_rms = float(np.sqrt(np.mean(y**2) + 1e-12))

    return {
        "n_calls": len(pitches_cep),
        "pitch_cep_hz": float(np.median(pitches_cep)),
        "pitch_cep_st": float(semitones(np.median(pitches_cep))),
        "pitch_comb_hz": float(np.median(pitches_comb)),
        "pitch_comb_st": float(semitones(np.median(pitches_comb))),
        "roughness_db": float(np.median(roughs)),
        "duration_ms": float(np.median(durs)),
        "fwhm_ms": float(np.median(fwhms)),
        "snr_db": float(np.median(snrs)),
        "clarity": float(np.median(clarity)),
        "quiet_frames": int(len(quiet_frames)),
        "rms": quiet_rms,
    }


def worker_measure(item: tuple) -> dict | None:
    rid, path_str, meta = item
    y = decode_audio(Path(path_str))
    if y is None:
        return None
    m = measure_waveform(y, apply_passband=True)
    if m is None:
        return None
    m.update(meta)
    m["id"] = rid
    return m


def extract_quiet_bed(path: Path, length_s: float = 4.0) -> np.ndarray | None:
    y = decode_audio(path, max_s=30)
    if y is None:
        return None
    y = archival_filter(y)
    win = 400
    n_frames = (len(y) - win) // HOP + 1
    if n_frames < 100:
        return None
    padded = np.pad(y, (win // 2, win // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, win)[::HOP][:n_frames]
    e = np.mean(frames**2, axis=1)
    th = np.percentile(e, 25)
    quiet = np.where(e <= th)[0]
    if len(quiet) < 30:
        return None
    chunks = [y[f * HOP : f * HOP + HOP] for f in quiet]
    bed = np.concatenate(chunks)
    need = int(length_s * SR)
    if len(bed) < need:
        bed = np.tile(bed, int(np.ceil(need / len(bed))))
    return bed[:need].astype(np.float32)


def run_noise_control(hist_paths: list[Path], mod_paths: list[Path], target_snr_drop_db: float = 8.0) -> dict:
    """Inject real 1948-1989 quiet background noise into modern East recordings and re-measure."""
    beds = []
    for p in hist_paths[:40]:
        b = extract_quiet_bed(p)
        if b is not None and np.std(b) > 1e-6:
            beds.append(b)
    if not beds:
        return {"n": 0}
    rng = np.random.default_rng(RNG_SEED)
    deltas = defaultdict(list)
    for idx, p in enumerate(mod_paths[:100]):
        y = decode_audio(p, max_s=30)
        if y is None:
            continue
        base = measure_waveform(y, apply_passband=True)
        if base is None:
            continue
        bed = beds[idx % len(beds)]
        yf = archival_filter(y)
        tiled = np.tile(bed, int(np.ceil(len(yf) / len(bed))))[: len(yf)]
        # Scale noise so SNR drops roughly by target_snr_drop_db (approximating historical tape hiss)
        sig_p95 = float(np.percentile(np.abs(yf), 95)) + 1e-7
        bed_rms = float(np.sqrt(np.mean(tiled**2))) + 1e-9
        # Desired noise RMS = sig_p95 / 10^((base_snr - drop)/20)
        desired_snr = max(14.0, base["snr_db"] - target_snr_drop_db)
        noise_scale = (sig_p95 / (10.0 ** (desired_snr / 20.0))) / bed_rms
        mixed = yf + tiled * noise_scale * rng.uniform(0.85, 1.15)
        after = measure_waveform(mixed, apply_passband=False)
        if after is None:
            continue
        for k in ("pitch_cep_st", "pitch_comb_st", "roughness_db", "duration_ms", "fwhm_ms", "snr_db"):
            deltas[k].append(after[k] - base[k])
    out = {"n": len(deltas["pitch_cep_st"]), "n_beds": len(beds)}
    for k, vals in deltas.items():
        arr = np.asarray(vals, float)
        out[k] = {
            "mean_shift": round(float(arr.mean()), 4),
            "median_shift": round(float(np.median(arr)), 4),
            "se": round(float(arr.std(ddof=1) / np.sqrt(len(arr))), 4) if len(arr) > 1 else 0.0,
        }
    return out


def person_bootstrap_diff(a_vals: np.ndarray, b_vals: np.ndarray, rng: np.random.Generator) -> dict:
    """B minus A (e.g. modern minus historical, or West minus East), bootstrap CI + permutation p."""
    a = np.asarray(a_vals, float)
    b = np.asarray(b_vals, float)
    diff = float(b.mean() - a.mean())
    if len(a) < 3 or len(b) < 3:
        return {"n_a": len(a), "n_b": len(b), "diff": round(diff, 4), "ci": None, "p": None}
    ia = rng.integers(0, len(a), size=(BOOT_DRAWS, len(a)))
    ib = rng.integers(0, len(b), size=(BOOT_DRAWS, len(b)))
    boots = b[ib].mean(1) - a[ia].mean(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    # Two-sided permutation test
    pooled = np.concatenate([a, b])
    na = len(a)
    ge = 0
    for _ in range(BOOT_DRAWS):
        perm = rng.permutation(pooled)
        d = perm[na:].mean() - perm[:na].mean()
        if abs(d) >= abs(diff):
            ge += 1
    p = (ge + 1) / (BOOT_DRAWS + 1)
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": round(float(a.mean()), 4),
        "mean_b": round(float(b.mean()), 4),
        "diff": round(diff, 4),
        "ci": [round(float(lo), 4), round(float(hi), 4)],
        "p": round(float(p), 5),
    }


def person_slope_per_decade(years: np.ndarray, vals: np.ndarray, rng: np.random.Generator) -> dict:
    """OLS slope per 10 years with person-level bootstrap CI & permutation p."""
    x = np.asarray(years, float) / 10.0
    y = np.asarray(vals, float)
    if len(x) < 10 or np.std(x) < 1e-6:
        return {"n": len(x), "slope_per_decade": None}
    xc = x - x.mean()
    slope = float(np.dot(xc, y - y.mean()) / np.dot(xc, xc))
    idx = rng.integers(0, len(x), size=(BOOT_DRAWS, len(x)))
    xb = x[idx]
    yb = y[idx]
    xbc = xb - xb.mean(1, keepdims=True)
    ybc = yb - yb.mean(1, keepdims=True)
    denom = (xbc**2).sum(1)
    valid = denom > 1e-9
    slopes = (xbc[valid] * ybc[valid]).sum(1) / denom[valid]
    lo, hi = np.percentile(slopes, [2.5, 97.5])
    ge = 0
    for _ in range(BOOT_DRAWS):
        yp = rng.permutation(y)
        s = float(np.dot(xc, yp - yp.mean()) / np.dot(xc, xc))
        if abs(s) >= abs(slope):
            ge += 1
    p = (ge + 1) / (BOOT_DRAWS + 1)
    return {
        "n": int(len(x)),
        "slope_per_decade": round(slope, 4),
        "ci": [round(float(lo), 4), round(float(hi), 4)],
        "p": round(float(p), 5),
    }


def main():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT id, source, date, lat, lng, raw, recordist, file_path
        FROM recordings
        WHERE downloaded = 1
          AND (slug = 'american-crow' OR species LIKE '%American Crow%' OR species = 'Corvus brachyrhynchos')
        """
    ).fetchall()
    conn.close()

    rng = np.random.default_rng(RNG_SEED)
    by_bucket = defaultdict(list)
    for rid, src, dt, lat, lng, raw, rec, fp in rows:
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
        if not dt or len(dt) < 4 or not dt[:4].isdigit():
            continue
        yr = int(dt[:4])
        if not (1948 <= yr <= 2026):
            continue
        month = int(dt[5:7]) if len(dt) >= 7 and dt[5:7].isdigit() else None
        if lat is None or lng is None:
            continue
        if lng < -104.0:
            region = "West"
        elif lng > -98.0:
            region = "East"
        else:
            continue  # Exclude Great Plains gap for clean West vs East

        if yr <= 1999:
            era = "1948-1999"
        elif yr <= 2015:
            era = "2000-2015"
        elif yr <= 2020:
            era = "2016-2020"
        else:
            era = "2021-2026"

        person = (rec or "").strip().lower() or f"anon_{rid}"
        meta = {
            "year": yr,
            "month": month,
            "winter": month in (12, 1, 2) if month else False,
            "lat": float(lat),
            "lng": float(lng),
            "region": region,
            "era": era,
            "archive": archive_label(src),
            "person": person,
        }
        by_bucket[(era, region)].append((rid, str(path), meta))

    # Keep ALL 1948-2015 recordings; sample up to 450 per modern (era, region) capped at 2/person
    selected = []
    for (era, region), items in sorted(by_bucket.items()):
        items.sort(key=lambda t: t[0])
        if era in ("1948-1999", "2000-2015"):
            selected.extend(items)
        else:
            by_person = defaultdict(list)
            for it in items:
                by_person[it[2]["person"]].append(it)
            people = sorted(by_person.keys())
            rng.shuffle(people)
            picked = []
            for p in people:
                recs = by_person[p]
                rng.shuffle(recs)
                picked.extend(recs[:2])
                if len(picked) >= 450:
                    break
            selected.extend(picked)

    print(f"Measuring {len(selected)} recordings across {WORKERS} workers...", flush=True)
    measured = []
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        for res in ex.map(worker_measure, selected, chunksize=8):
            if res is not None:
                measured.append(res)

    print(f"Usable harmonic measurements: {len(measured)} / {len(selected)}", flush=True)
    (OUT_DATA / "measured.json").write_text(json.dumps(measured, indent=2))

    # Aggregate to person-level averages within (era, region)
    def agg_people(recs: list[dict], group_keys=("person",)) -> list[dict]:
        groups = defaultdict(list)
        for r in recs:
            key = tuple(r[k] for k in group_keys)
            groups[key].append(r)
        out = []
        for key, rs in groups.items():
            row = {k: v for k, v in zip(group_keys, key)}
            row["n_recs"] = len(rs)
            row["year"] = float(np.mean([r["year"] for r in rs]))
            for m in ("pitch_cep_st", "pitch_cep_hz", "pitch_comb_st", "roughness_db", "duration_ms", "fwhm_ms", "snr_db"):
                row[m] = float(np.median([r[m] for r in rs]))
            out.append(row)
        return out

    # Summary by (era, region)
    era_summary = {}
    for era in ("1948-1999", "2000-2015", "2016-2020", "2021-2026"):
        for reg in ("East", "West"):
            sub = [r for r in measured if r["era"] == era and r["region"] == reg]
            ppl = agg_people(sub, ("person",))
            era_summary[f"{era}_{reg}"] = {
                "recordings": len(sub),
                "people": len(ppl),
                "pitch_cep_hz_med": round(float(np.median([p["pitch_cep_hz"] for p in ppl])), 1) if ppl else None,
                "pitch_cep_st_mean": round(float(np.mean([p["pitch_cep_st"] for p in ppl])), 3) if ppl else None,
                "pitch_comb_st_mean": round(float(np.mean([p["pitch_comb_st"] for p in ppl])), 3) if ppl else None,
                "roughness_db_mean": round(float(np.mean([p["roughness_db"] for p in ppl])), 3) if ppl else None,
                "duration_ms_mean": round(float(np.mean([p["duration_ms"] for p in ppl])), 1) if ppl else None,
                "fwhm_ms_mean": round(float(np.mean([p["fwhm_ms"] for p in ppl])), 1) if ppl else None,
                "snr_db_mean": round(float(np.mean([p["snr_db"] for p in ppl])), 2) if ppl else None,
            }

    # Q1a: Temporal drift in East (1948-1999 vs 2016-2026, plus continuous slope 1948-2026)
    east_all = [r for r in measured if r["region"] == "East"]
    east_old = agg_people([r for r in east_all if r["year"] <= 1999], ("person",))
    east_mod = agg_people([r for r in east_all if r["year"] >= 2016], ("person",))
    east_ppl = agg_people(east_all, ("person", "era"))

    q1a_all = {}
    q1a_slope = {}
    for metric in ("pitch_cep_st", "pitch_comb_st", "roughness_db", "duration_ms", "fwhm_ms", "snr_db"):
        q1a_all[metric] = person_bootstrap_diff(
            [p[metric] for p in east_old],
            [p[metric] for p in east_mod],
            rng,
        )
        q1a_slope[metric] = person_slope_per_decade(
            [p["year"] for p in east_ppl],
            [p[metric] for p in east_ppl],
            rng,
        )

    # Within Macaulay Library alone (East)
    east_ml = [r for r in east_all if r["archive"] == "macaulay"]
    ml_old = agg_people([r for r in east_ml if r["year"] <= 1999], ("person",))
    ml_mod = agg_people([r for r in east_ml if r["year"] >= 2016], ("person",))
    q1a_macaulay = {}
    for metric in ("pitch_cep_st", "pitch_comb_st", "roughness_db", "duration_ms", "fwhm_ms", "snr_db"):
        q1a_macaulay[metric] = person_bootstrap_diff(
            [p[metric] for p in ml_old],
            [p[metric] for p in ml_mod],
            rng,
        )

    # Non-winter East only (controls 0325 winter-short-caw effect)
    east_nw = [r for r in east_all if not r["winter"]]
    nw_old = agg_people([r for r in east_nw if r["year"] <= 1999], ("person",))
    nw_mod = agg_people([r for r in east_nw if r["year"] >= 2016], ("person",))
    q1a_nonwinter = {
        m: person_bootstrap_diff([p[m] for p in nw_old], [p[m] for p in nw_mod], rng)
        for m in ("pitch_cep_st", "roughness_db", "duration_ms", "fwhm_ms")
    }

    # SNR-matched subset (require 16 <= snr_db <= 30 dB)
    east_snr = [r for r in east_all if 16.0 <= r["snr_db"] <= 30.0]
    snr_old = agg_people([r for r in east_snr if r["year"] <= 1999], ("person",))
    snr_mod = agg_people([r for r in east_snr if r["year"] >= 2016], ("person",))
    q1a_snr_matched = {
        m: person_bootstrap_diff([p[m] for p in snr_old], [p[m] for p in snr_mod], rng)
        for m in ("pitch_cep_st", "roughness_db", "duration_ms", "fwhm_ms", "snr_db")
    }

    # Q1b: Historical stability of the West-vs-East pitch accent (West minus East)
    q1b_west_east = {}
    for label, yr_lo, yr_hi in [
        ("1948-2004", 1948, 2004),
        ("1948-2015", 1948, 2015),
        ("2005-2015", 2005, 2015),
        ("2016-2026", 2016, 2026),
    ]:
        e_p = agg_people([r for r in measured if r["region"] == "East" and yr_lo <= r["year"] <= yr_hi], ("person",))
        w_p = agg_people([r for r in measured if r["region"] == "West" and yr_lo <= r["year"] <= yr_hi], ("person",))
        q1b_west_east[label] = {
            m: person_bootstrap_diff([p[m] for p in e_p], [p[m] for p in w_p], rng)
            for m in ("pitch_cep_st", "pitch_comb_st", "roughness_db")
        }

    # Archival tape-noise injection stress test
    hist_paths = [Path(t[1]) for t in selected if t[2]["year"] <= 1989 and t[2]["region"] == "East"]
    mod_paths = [Path(t[1]) for t in selected if t[2]["year"] >= 2021 and t[2]["region"] == "East"]
    print(f"Running historical noise injection control ({len(hist_paths)} beds, {min(100, len(mod_paths))} modern clips)...", flush=True)
    noise_ctrl = run_noise_control(hist_paths, mod_paths)

    results = {
        "counts": {"selected": len(selected), "usable": len(measured)},
        "era_summary": era_summary,
        "q1a_east_modern_minus_pre2000": q1a_all,
        "q1a_east_slope_per_decade": q1a_slope,
        "q1a_macaulay_east_only": q1a_macaulay,
        "q1a_east_nonwinter": q1a_nonwinter,
        "q1a_east_snr_matched": q1a_snr_matched,
        "q1b_west_minus_east_by_era": q1b_west_east,
        "noise_injection_control": noise_ctrl,
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
