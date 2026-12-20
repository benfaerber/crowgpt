#!/usr/bin/env python3
"""Pick and cut one representative Xeno-canto clip for each region on the
Europe (Carrion & Hooded Crow, 0628) and Common Raven (0629) accent maps.

Follows the exact rules of accent_examples.py:
- Xeno-canto only, quality A or B, Creative Commons licence (BY / BY-SA / BY-NC-SA),
  plain adult calls (not juvenile/begging), credited by recordist, XC ID and licence.
- Objective selection: pick the clean isolated call bout (2 to 4 calls within ~3.5 s,
  SNR >= 18 dB) whose measured pitch (and duration for ravens) sits nearest that
  region's average.
- Cut straight from the original upload with short fade-in/out and peak normalization
  only, saved into promo/src/assets/accents/<map>-<place>.mp3.
"""

from __future__ import annotations

import json
import math
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

REPO = Path(__file__).resolve().parents[2]
DB = REPO / "data" / "corvid.db"
CLIPS_DIR = REPO / "promo" / "src" / "assets" / "accents"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
EUROPE_JSON = REPO / "promo" / "src" / "europe-map.json"
RAVEN_JSON = REPO / "promo" / "src" / "raven-map.json"

sys.path.insert(0, str(REPO / "promo" / "tools"))
from build_credits import licence_name  # noqa: E402

SR = 16000
HOP = 160
YOUNG_WORDS = ("juvenile", "nestling", "begging", "immature")
BAD_CALL_WORDS = ("begging", "song", "subsong", "wing", "rattle", "bill")


def resolve_path(fp: str | None) -> Path | None:
    if not fp:
        return None
    p = Path(fp)
    if p.exists():
        return p
    p2 = REPO / fp
    return p2 if p2.exists() else None


def clean_licence(url: str | None) -> tuple[str, str] | None:
    if not url:
        return None
    low = url.lower()
    if not any(k in low for k in ("by-nc-sa", "by-sa", "by/")):
        return None
    if "nd" in low:  # NoDerivatives cannot be trimmed
        return None
    full_url = url if url.startswith("http") else f"https:{url}" if url.startswith("//") else f"https://{url}"
    return licence_name(full_url), full_url


def decode_16k(path: Path, max_s: int = 45) -> np.ndarray | None:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-t", str(max_s), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True, timeout=15)
    except Exception:
        return None
    if not proc.stdout:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    return y if len(y) >= 2 * SR else None


def find_best_bout(
    y: np.ndarray,
    band: tuple[int, int],
    cep_band: tuple[int, int],
    f0_range: tuple[float, float],
    fold_above_hz: float | None = None,
) -> dict | None:
    """Find the cleanest 2-4 call bout (~2.0-4.2 s) in a recording and return its timing & pitch."""
    sos = butter(4, band, btype="bandpass", fs=SR, output="sos")
    yf = sosfiltfilt(sos, y).astype(np.float32)

    win = 400
    n_frames = (len(yf) - win) // HOP + 1
    if n_frames < 120:
        return None
    padded = np.pad(yf, (win // 2, win // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, win)[::HOP][:n_frames]
    taper = np.hanning(win).astype(np.float32)
    power = np.empty((n_frames, win // 2 + 1), dtype=np.float32)
    for i in range(0, n_frames, 2000):
        spec = np.fft.rfft(frames[i : i + 2000] * taper, axis=1)
        power[i : i + 2000] = spec.real**2 + spec.imag**2

    b_lo, b_hi = int(cep_band[0] * win / SR), int(cep_band[1] * win / SR) + 1
    band_db = uniform_filter1d(10.0 * np.log10(power[:, b_lo:b_hi].sum(1) + 1e-12), 3, mode="nearest")
    live = band_db[band_db > -85]
    if len(live) < 30:
        return None
    floor = float(np.percentile(live, 20))

    free = np.ones(n_frames, dtype=bool)
    calls = []
    for pk in np.argsort(-band_db, kind="stable"):
        if band_db[pk] < floor + 17.0:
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
        free[max(0, a - 4) : min(n_frames, b + 4)] = False
        if clash or not (8 <= b - a <= 110):
            continue
        calls.append((a, b, float(band_db[pk] - floor), (b - a) * 10.0))
        if len(calls) >= 24:
            break

    if len(calls) < 2:
        return None
    calls.sort(key=lambda c: c[0])

    # Fine cepstral pitch on each call
    fw, nfft = 800, 8192
    hz = np.arange(nfft // 2 + 1) * SR / nfft
    cmask = (hz >= cep_band[0]) & (hz <= cep_band[1])
    cn = int(cmask.sum())
    cx = np.arange(cn)
    cwin = np.hanning(cn)
    cpad = 16 * cn
    step = SR / nfft
    with np.errstate(divide="ignore"):
        periods = cpad * step / np.arange(cpad // 2 + 1)
    in_r = (periods >= f0_range[0]) & (periods <= f0_range[1])
    y_pad = np.pad(yf, (fw // 2, fw // 2))
    ftaper = np.hanning(fw).astype(np.float32)

    measured = []
    for a, b, snr, dur_ms in calls:
        span = max(3, b - a)
        c0, c1 = a + int(0.15 * span), max(a + 2, b - int(0.15 * span))
        fidx = np.arange(c0, min(c1, n_frames))
        if len(fidx) < 2:
            continue
        segs = np.stack([y_pad[f * HOP : f * HOP + fw] for f in fidx]) * ftaper
        spec_db = 20.0 * np.log10(np.abs(np.fft.rfft(segs, nfft, axis=1)) + 1e-7)
        band_s = spec_db[:, cmask]
        coeffs = np.polyfit(cx, band_s.T, 2)
        trend = coeffs[0][None, :] * (cx[:, None] ** 2) + coeffs[1][None, :] * cx[:, None] + coeffs[2][None, :]
        ripple = np.abs(np.fft.rfft((band_s - trend.T) * cwin[None, :], cpad, axis=1)).mean(0)
        pks, _ = find_peaks(np.where(in_r, ripple, 0.0))
        pks = pks[in_r[pks]]
        if not len(pks):
            continue
        best = pks[ripple[pks].argmax()]
        f0 = float(periods[best])
        prom = float(ripple[best] / (np.median(ripple[in_r]) + 1e-9))
        if prom < 1.8:
            continue
        if fold_above_hz and f0 >= fold_above_hz:
            f0 /= 2.0
        measured.append((a, b, snr, dur_ms, f0))

    if len(measured) < 2:
        return None

    # Prefer a clean 3-call (or 2-call) window lasting 1.2-4.2 s with clear flanks
    best_bout = None
    for n_want in (3, 2):
        for i in range(len(measured) - n_want + 1):
            grp = measured[i : i + n_want]
            a0, b1 = grp[0][0], grp[-1][1]
            span_s = (b1 - a0) * 0.01
            if not (0.7 <= span_s <= 4.0):
                continue
            # Check no clipped neighbor right on the edges
            if i > 0 and (a0 - measured[i - 1][1]) < 15:
                continue
            if i + n_want < len(measured) and (measured[i + n_want][0] - b1) < 15:
                continue
            min_snr = min(c[2] for c in grp)
            if min_snr < 18.0:
                continue
            f0s = [c[4] for c in grp]
            if max(f0s) / min(f0s) > 1.35:
                continue
            start_s = max(0.0, a0 * 0.01 - 0.25)
            end_s = min(len(y) / SR, b1 * 0.01 + 0.45)
            if end_s - start_s < 1.2:
                continue
            cand = {
                "n_calls": n_want,
                "start_s": round(start_s, 3),
                "end_s": round(end_s, 3),
                "seconds": round(end_s - start_s, 2),
                "hz": round(float(np.median(f0s))),
                "ms": round(float(np.median([c[3] for c in grp]))),
                "snr": round(min_snr, 1),
            }
            if best_bout is None or (cand["n_calls"], cand["snr"]) > (best_bout["n_calls"], best_bout["snr"]):
                best_bout = cand
        if best_bout is not None:
            break
    return best_bout


def cut_mp3(src: Path, dst: Path, start_s: float, end_s: float) -> None:
    dur = max(0.5, end_s - start_s)
    fade_out_start = max(0.05, dur - 0.12)
    # Two-pass peak normalize via ffmpeg loudnorm/volumedetect or simple astats -> volume
    # Decode segment to f32le at 44.1 kHz, normalize peak to 0.89, apply fades, encode 96k mp3
    dec = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{start_s:.3f}",
            "-t",
            f"{dur:.3f}",
            "-i",
            str(src),
            "-ac",
            "1",
            "-ar",
            "44100",
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    y = np.frombuffer(dec.stdout, dtype=np.float32).copy()
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    if peak > 1e-6:
        y *= 0.89 / peak
    fi = min(int(0.03 * 44100), len(y) // 4)
    fo = min(int(0.12 * 44100), len(y) // 3)
    if fi > 0:
        y[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    if fo > 0:
        y[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            "44100",
            "-ac",
            "1",
            "-i",
            "-",
            "-b:a",
            "96k",
            str(dst),
        ],
        input=y.tobytes(),
        check=True,
    )


def format_where(location: str | None, country: str | None) -> str:
    loc = (location or "").strip()
    ctry = (country or "").strip()
    if loc and ctry and ctry.lower() not in loc.lower():
        parts = [p.strip() for p in loc.split(",") if p.strip()]
        short_loc = parts[-1] if parts else loc
        return f"{short_loc}, {ctry}"
    return loc or ctry or "field recording"


def is_plain_adult(row: sqlite3.Row) -> bool:
    raw = json.loads(row["raw"] or "{}")
    stage = (raw.get("stage") or "").lower()
    if any(w in stage for w in YOUNG_WORDS):
        return False
    ctype = (row["call_type"] or "").lower()
    if any(w in ctype for w in BAD_CALL_WORDS):
        return False
    return True


def pick_for_ravens(conn: sqlite3.Connection) -> None:
    doc = json.loads(RAVEN_JSON.read_text())
    rows = conn.execute(
        """
        SELECT id, source_ref, recordist, license, quality, call_type, lat, lng, location, country, file_path, raw
        FROM recordings
        WHERE source = 'xeno_canto' AND downloaded = 1 AND quality IN ('A', 'B')
          AND (slug = 'common-raven' OR species IN ('Common Raven', 'Northern Raven', 'Corvus corax'))
        ORDER BY quality ASC, id ASC
        """
    ).fetchall()

    by_reg: dict[str, list[tuple[sqlite3.Row, Path, str, str]]] = {}
    for r in rows:
        fp = resolve_path(r["file_path"])
        lic = clean_licence(r["license"])
        if not fp or not lic or not (r["recordist"] or "").strip() or not is_plain_adult(r):
            continue
        raw = json.loads(r["raw"] or "{}")
        lat, lng = r["lat"], r["lng"]
        if lng is None and raw.get("lon") not in (None, ""):
            lng = float(raw["lon"])
        if lat is None and raw.get("lat") not in (None, ""):
            lat = float(raw["lat"])
        if lat is None or lng is None:
            continue
        reg = None
        if 24 <= lat <= 75 and -170 <= lng <= -50:
            if lng <= -109 and 31 <= lat <= 42:
                reg = "NA_Cal_SW"
            elif lng <= -114 and lat > 42:
                reg = "NA_PNW_AK"
            elif lng <= -100 and lat >= 35:
                reg = "NA_Rockies_Int"
            elif lng > -100 and lat >= 25:
                reg = "NA_East_NE"
        elif 35 <= lat <= 72 and -12 <= lng <= 45:
            if lat >= 55.5:
                reg = "eu_north"
            elif lng < 8.0:
                reg = "eu_west"
            else:
                reg = "eu_central_east"
        if reg:
            by_reg.setdefault(reg, []).append((r, fp, lic[0], lic[1]))

    for view in doc["views"]:
        for place in view["places"]:
            key = place["key"]
            target_hz = place["values"]["hz"]
            target_ms = place["values"]["ms"]
            cands = by_reg.get(key, [])
            best = None
            checked = 0
            for r, fp, lic_name, lic_url in cands:
                y = decode_16k(fp)
                if y is None:
                    continue
                bout = find_best_bout(y, band=(150, 4000), cep_band=(250, 3000), f0_range=(110.0, 700.0))
                if bout is None:
                    continue
                checked += 1
                dist_st = abs(12.0 * math.log2(bout["hz"] / target_hz))
                dist_ms = abs(bout["ms"] - target_ms) / 50.0
                score = dist_st + 0.5 * dist_ms - (0.15 if bout["n_calls"] == 3 else 0.0)
                if best is None or score < best[0]:
                    best = (score, r, fp, lic_name, lic_url, bout)
                if checked >= 45 and best[0] < 0.55:
                    break
            assert best is not None, f"No clean Xeno-canto raven clip found for {key}"
            _, r, fp, lic_name, lic_url, bout = best
            slug = f"raven-{key.lower()}"
            dst = CLIPS_DIR / f"{slug}.mp3"
            cut_mp3(fp, dst, bout["start_s"], bout["end_s"])
            place["clip"] = {
                "file": slug,
                "xc": str(r["source_ref"]),
                "by": r["recordist"].strip(),
                "where": format_where(r["location"], r["country"]),
                "licence": lic_name,
                "licenceUrl": lic_url,
                "hz": bout["hz"],
                "ms": bout["ms"],
                "calls": bout["n_calls"],
                "seconds": bout["seconds"],
            }
            print(f"  Raven {key:16s} -> XC{r['source_ref']} ({r['recordist'].strip()}) | {bout['hz']} Hz (target {target_hz}), {bout['ms']} ms (target {target_ms}), {bout['n_calls']} calls, SNR {bout['snr']} dB")

    RAVEN_JSON.write_text(json.dumps(doc, separators=(",", ":")))


def pick_for_europe(conn: sqlite3.Connection) -> None:
    doc = json.loads(EUROPE_JSON.read_text())
    rows = conn.execute(
        """
        SELECT id, slug, source_ref, recordist, license, quality, call_type, lat, lng, location, country, file_path, raw
        FROM recordings
        WHERE source = 'xeno_canto' AND downloaded = 1 AND quality IN ('A', 'B')
          AND slug IN ('carrion-crow', 'hooded-crow')
        ORDER BY quality ASC, id ASC
        """
    ).fetchall()

    by_reg: dict[str, list[tuple[sqlite3.Row, Path, str, str]]] = {}
    for r in rows:
        fp = resolve_path(r["file_path"])
        lic = clean_licence(r["license"])
        if not fp or not lic or not (r["recordist"] or "").strip() or not is_plain_adult(r):
            continue
        raw = json.loads(r["raw"] or "{}")
        lat, lng = r["lat"], r["lng"]
        if lng is None and raw.get("lon") not in (None, ""):
            lng = float(raw["lon"])
        if lat is None and raw.get("lat") not in (None, ""):
            lat = float(raw["lat"])
        if lat is None or lng is None or not (35 <= lat <= 72 and -12 <= lng <= 45):
            continue
        if lng < 2.0 and lat > 49.5:
            reg = "uk"
        elif lat >= 55.5 and lng >= 4.0:
            reg = "scandinavia"
        elif lng < 6.0 and lat <= 49.5:
            reg = "france_iberia"
        elif lng < 14.5 and lat >= 45.0:
            reg = "germany_alps"
        elif lng >= 16.0 and lat >= 45.0:
            reg = "east_europe"
        elif lat < 45.0 and lng >= 6.0:
            reg = "south_europe"
        else:
            continue
        by_reg.setdefault(reg, []).append((r, fp, lic[0], lic[1]))

    for place in doc["places"]:
        key = place["key"]
        target_hz = place["values"]["hz"]
        want_hooded = place["values"]["hooded"] >= 0.5
        cands = [c for c in by_reg.get(key, []) if (c[0]["slug"] == "hooded-crow") == want_hooded] or by_reg.get(key, [])
        # Spread across different recordists (avoid scanning 3000 files from one Berlin recordist)
        seen_rec = set()
        diverse = []
        for c in cands:
            rec = c[0]["recordist"].strip().lower()
            if rec not in seen_rec:
                seen_rec.add(rec)
                diverse.append(c)
        cands = diverse + cands
        best = None
        checked = 0
        for r, fp, lic_name, lic_url in cands:
            y = decode_16k(fp)
            if y is None:
                continue
            bout = find_best_bout(y, band=(300, 4500), cep_band=(450, 4000), f0_range=(180.0, 980.0), fold_above_hz=650.0)
            if bout is None:
                continue
            checked += 1
            dist_st = abs(12.0 * math.log2(bout["hz"] / target_hz))
            score = dist_st - (0.15 if bout["n_calls"] == 3 else 0.0)
            if best is None or score < best[0]:
                best = (score, r, fp, lic_name, lic_url, bout)
            if checked >= 40 and best[0] < 0.35:
                break
        assert best is not None, f"No clean Xeno-canto European crow clip found for {key}"
        _, r, fp, lic_name, lic_url, bout = best
        slug = f"europe-{key}"
        dst = CLIPS_DIR / f"{slug}.mp3"
        cut_mp3(fp, dst, bout["start_s"], bout["end_s"])
        species_name = "Hooded Crow" if r["slug"] == "hooded-crow" else "Carrion Crow"
        place["clip"] = {
            "file": slug,
            "species": species_name,
            "xc": str(r["source_ref"]),
            "by": r["recordist"].strip(),
            "where": format_where(r["location"], r["country"]),
            "licence": lic_name,
            "licenceUrl": lic_url,
            "hz": bout["hz"],
            "ms": bout["ms"],
            "calls": bout["n_calls"],
            "seconds": bout["seconds"],
        }
        print(f"  Europe {key:15s} -> XC{r['source_ref']} ({species_name}, {r['recordist'].strip()}) | {bout['hz']} Hz (target {target_hz}), {bout['n_calls']} calls, SNR {bout['snr']} dB")

    EUROPE_JSON.write_text(json.dumps(doc, separators=(",", ":")))


def main() -> None:
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    print("Picking Common Raven Xeno-canto clips...")
    pick_for_ravens(conn)
    print("Picking Europe Carrion & Hooded Crow Xeno-canto clips...")
    pick_for_europe(conn)
    conn.close()


if __name__ == "__main__":
    main()
