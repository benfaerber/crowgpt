"""0629: Global Common Raven dialects and the California vs. Holarctic split.

Measures raven-tuned model-free acoustics (110-700 Hz cepstral pitch, roughness,
duration, spectral centroid, band ratio) AND BirdNET 1024-d fingerprints on
centered isolated calls + same-recording background controls across independent
recordists in Europe and four North American regions.
"""

from __future__ import annotations

import contextlib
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
from scipy.signal import butter, find_peaks, resample_poly, sosfiltfilt
from sklearn.decomposition import PCA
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
BN_SR = 48000
HOP = 160
MAX_DECODE_S = 45
BAND = (150, 4000)
WORKERS = min(12, os.cpu_count() or 4)
RNG_SEED = 629
BOOT_DRAWS = 4000
MAX_PEOPLE_PER_REGION = 450
MAX_EMBED_PER_REGION = 250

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


def assign_region(lat: float, lng: float) -> str | None:
    if 35.0 <= lat <= 72.0 and -12.0 <= lng <= 45.0:
        return "Europe"
    if 15.0 <= lat <= 75.0 and -170.0 <= lng <= -50.0:
        if lng <= -109.0 and lat <= 42.0:
            return "NA_Cal_SW"
        if lng <= -114.0 and lat > 42.0:
            return "NA_PNW_AK"
        if lng <= -100.0:
            return "NA_Rockies_Int"
        return "NA_East_NE"
    return None


def decode_audio(path: Path) -> np.ndarray | None:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-t", str(MAX_DECODE_S), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, check=True, timeout=20)
    except Exception:
        return None
    if not proc.stdout:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    return y if len(y) >= 2 * SR else None


def extract_and_measure(y_raw: np.ndarray, want_clips: bool = False) -> tuple[dict | None, list[np.ndarray], np.ndarray | None]:
    """Measure raven-tuned acoustics and optionally return up to 2 centered call clips + 1 background clip (16 kHz, 3 s)."""
    sos = butter(4, BAND, btype="bandpass", fs=SR, output="sos")
    y = sosfiltfilt(sos, y_raw).astype(np.float32)

    win = 400
    n_frames = (len(y) - win) // HOP + 1
    if n_frames < 50:
        return None, [], None
    padded = np.pad(y, (win // 2, win // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, win)[::HOP][:n_frames]
    taper = np.hanning(win).astype(np.float32)
    power = np.empty((n_frames, win // 2 + 1), dtype=np.float32)
    for i in range(0, n_frames, 2000):
        spec = np.fft.rfft(frames[i : i + 2000] * taper, axis=1)
        power[i : i + 2000] = spec.real**2 + spec.imag**2

    # Raven croak energy sits lower than crows (250-2,800 Hz)
    b_lo, b_hi = int(250 * win / SR), int(2800 * win / SR) + 1
    band_db = uniform_filter1d(10.0 * np.log10(power[:, b_lo:b_hi].sum(1) + 1e-12), 3, mode="nearest")
    live = band_db[band_db > -85]
    if len(live) < 20:
        return None, [], None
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
        free[max(0, a - 4) : min(n_frames, b + 4)] = False
        if clash or not (8 <= b - a <= 120):
            continue
        flank = np.concatenate([band_db[max(0, a - 14) : max(0, a - 4)], band_db[min(n_frames, b + 4) : min(n_frames, b + 14)]])
        if len(flank) < 4 or np.median(flank) > band_db[pk] - 8.0:
            continue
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
        return None, [], None

    # Fine log-spectrum for raven cepstral spacing (110..700 Hz)
    fw, nfft = 800, 8192  # 50 ms frame for crisp low-f0 harmonic resolution
    hz = np.arange(nfft // 2 + 1) * SR / nfft
    cep_mask = (hz >= 250) & (hz <= 3000)
    cep_n = int(cep_mask.sum())
    cep_x = np.arange(cep_n)
    cep_win = np.hanning(cep_n)
    cep_pad = 16 * cep_n
    step = SR / nfft
    with np.errstate(divide="ignore"):
        periods = cep_pad * step / np.arange(cep_pad // 2 + 1)
    in_range = (periods >= 110.0) & (periods <= 700.0)

    c_mask = (hz >= 200) & (hz <= 3800)
    lo_mask = (hz >= 200) & (hz <= 900)
    mid_mask = (hz > 900) & (hz <= 3000)
    hz_c = hz[c_mask]

    y_pad = np.pad(y, (fw // 2, fw // 2))
    ftaper = np.hanning(fw).astype(np.float32)

    vals = defaultdict(list)
    good_calls = []
    for a, b, pk, snr, dur_ms, fwhm_ms in calls:
        span = max(3, b - a)
        c0 = a + int(0.15 * span)
        c1 = max(c0 + 2, b - int(0.15 * span))
        fidx = np.arange(c0, min(c1, n_frames))
        if len(fidx) < 2:
            continue
        segs = np.stack([y_pad[f * HOP : f * HOP + fw] for f in fidx]) * ftaper
        mag = np.abs(np.fft.rfft(segs, nfft, axis=1))
        spec_db = 20.0 * np.log10(mag + 1e-7)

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
        if prom < 1.6:
            continue

        mean_db = spec_db.mean(0)
        h_vals, m_vals = [], []
        for k in range(1, 10):
            fh = k * p_cep
            if fh > 3200:
                break
            if fh >= 250:
                idx = int(round(fh / step))
                h_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].max()))
            fm = (k + 0.5) * p_cep
            if 250 <= fm <= 3200:
                idx = int(round(fm / step))
                m_vals.append(float(mean_db[max(0, idx - 2) : idx + 3].min()))
        if len(h_vals) < 3 or len(m_vals) < 2:
            continue
        rough = float(np.mean(h_vals) - np.mean(m_vals))
        if rough < 1.2:
            continue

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
        good_calls.append((a, b))

    if not vals["pitch_cep_hz"]:
        return None, [], None

    out = {"n_calls": len(vals["pitch_cep_hz"])}
    for k, arr in vals.items():
        out[k] = float(np.median(arr))

    call_clips = []
    bg_clip = None
    if want_clips:
        clip_len = 3 * SR
        # Build up to 2 centered call-only 3 s clips (tapered in silence, just like 0326/0349)
        for a, b in good_calls[:2]:
            s0 = max(0, (a - 5) * HOP)
            s1 = min(len(y_raw), (b + 10) * HOP)
            seg = y_raw[s0:s1].copy()
            if len(seg) < 1600:
                continue
            fade = min(400, len(seg) // 4)
            t = np.hanning(2 * fade).astype(np.float32)
            seg[:fade] *= t[:fade]
            seg[-fade:] *= t[-fade:]
            buf = np.zeros(clip_len, dtype=np.float32)
            if len(seg) > clip_len:
                seg = seg[:clip_len]
            off = (clip_len - len(seg)) // 2
            buf[off : off + len(seg)] = seg
            call_clips.append(buf)
        # Build 1 raven-free quiet background 3 s clip from lowest-energy frames
        quiet_frames = np.where(band_db <= floor + 4.0)[0]
        if len(quiet_frames) >= 40:
            chunks = [y_raw[f * HOP : f * HOP + HOP] for f in quiet_frames if (f + 1) * HOP <= len(y_raw)]
            if chunks:
                bed = np.concatenate(chunks)
                if len(bed) < clip_len:
                    bed = np.tile(bed, int(np.ceil(clip_len / len(bed))))
                bg_clip = bed[:clip_len].astype(np.float32)

    return out, call_clips, bg_clip


def worker_measure(item: tuple) -> tuple[dict | None, list[np.ndarray], np.ndarray | None]:
    rid, path_str, meta, want_clips = item
    y = decode_audio(Path(path_str))
    if y is None:
        return None, [], None
    m, clips, bg = extract_and_measure(y, want_clips=want_clips)
    if m is None:
        return None, [], None
    m.update(meta)
    m["id"] = rid
    return m, clips, bg


def embed_batch_birdnet(clips_16k: list[np.ndarray]) -> np.ndarray:
    """Run BirdNET v2.4 TFLite embeddings directly on 3 s 16 kHz clips (upsampled to 48 kHz)."""
    from birdnetlib.analyzer import Analyzer

    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
        analyzer = Analyzer()
    interp = analyzer.interpreter
    in_idx = analyzer.input_layer_index
    out_idx = analyzer.output_layer_index
    # Locate the 1024-d embedding tensor (one layer before output classifier)
    emb_idx = out_idx - 1
    emb_dim = interp.get_tensor_details()[emb_idx]["shape"][-1]
    if emb_dim != 1024:
        for td in interp.get_tensor_details():
            if len(td["shape"]) == 2 and td["shape"][-1] == 1024:
                emb_idx = td["index"]
                break

    embs = np.empty((len(clips_16k), 1024), dtype=np.float32)
    batch_size = 32
    for i in range(0, len(clips_16k), batch_size):
        batch = clips_16k[i : i + batch_size]
        arr = np.stack([resample_poly(c, 3, 1)[: 3 * BN_SR].astype(np.float32) for c in batch])
        interp.resize_tensor_input(in_idx, [len(arr), 3 * BN_SR])
        interp.allocate_tensors()
        interp.set_tensor(in_idx, arr)
        interp.invoke()
        embs[i : i + len(arr)] = interp.get_tensor(emb_idx)
    return embs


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


def eval_binary(X: np.ndarray, y: np.ndarray, groups: np.ndarray, use_pca: bool, rng: np.random.Generator, n_perm: int = 200) -> dict:
    if len(np.unique(y)) < 2 or len(y) < 30:
        return {"n": int(len(y)), "auc": None}
    n_splits = min(5, len(np.unique(groups)))
    if n_splits < 2:
        return {"n": int(len(y)), "auc": None}

    # Precompute fold splits + train-only PCA projections once (unsupervised X[tr] does not depend on shuffled y)
    cv0 = StratifiedGroupKFold(n_splits=n_splits)
    folds_real = list(cv0.split(X, y, groups))

    def fit_eval_on_folds(y_vec, fold_proj):
        probs = np.zeros(len(y_vec), dtype=float)
        for tr, te, Xtr, Xte in fold_proj:
            if len(np.unique(y_vec[tr])) < 2:
                probs[te] = 0.5
                continue
            clf = LogisticRegression(C=0.2, solver="liblinear", class_weight="balanced", max_iter=200)
            clf.fit(Xtr, y_vec[tr])
            probs[te] = clf.predict_proba(Xte)[:, 1]
        return float(roc_auc_score(y_vec, probs)), float(balanced_accuracy_score(y_vec, probs >= 0.5)), probs

    fold_proj = []
    for tr, te in folds_real:
        scaler = StandardScaler().fit(X[tr])
        Xtr, Xte = scaler.transform(X[tr]), scaler.transform(X[te])
        if use_pca:
            k = min(48, len(tr) - 2, X.shape[1])
            pca = PCA(n_components=k, random_state=RNG_SEED).fit(Xtr)
            Xtr, Xte = pca.transform(Xtr), pca.transform(Xte)
        fold_proj.append((tr, te, Xtr, Xte))

    auc, bacc, probs = fit_eval_on_folds(y, fold_proj)
    # Group-level bootstrap CI
    ug = np.unique(groups)
    g2idx = {g: np.where(groups == g)[0] for g in ug}
    boot = []
    for _ in range(1000):
        chosen = rng.choice(ug, size=len(ug), replace=True)
        idx = np.concatenate([g2idx[g] for g in chosen])
        if len(np.unique(y[idx])) == 2:
            boot.append(roc_auc_score(y[idx], probs[idx]))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    # Group-level permutation test using fixed train-only fold projections
    ge = 0
    g_labels = np.array([int(round(y[g2idx[g]].mean())) for g in ug])
    for _ in range(n_perm):
        perm_g = rng.permutation(g_labels)
        yp = np.zeros_like(y)
        for g, lbl in zip(ug, perm_g):
            yp[g2idx[g]] = lbl
        p_auc, _, _ = fit_eval_on_folds(yp, fold_proj)
        if p_auc >= auc:
            ge += 1
    return {
        "n": int(len(y)),
        "n_pos": int((y == 1).sum()),
        "n_neg": int((y == 0).sum()),
        "n_groups": int(len(ug)),
        "auc": round(auc, 4),
        "auc_ci": [round(float(lo), 4), round(float(hi), 4)],
        "balanced_acc": round(bacc, 4),
        "perm_p": round(float((ge + 1) / (n_perm + 1)), 5),
    }


def main():
    rng = np.random.default_rng(RNG_SEED)
    use_cache = "--from-cache" in os.sys.argv and (OUT_DATA / "measured.json").exists() and (OUT_DATA / "embeddings.npz").exists()
    if use_cache:
        measured = json.loads((OUT_DATA / "measured.json").read_text())
        npz = np.load(OUT_DATA / "embeddings.npz")
        id2rec = {r["id"]: r for r in measured}
        embed_records = [id2rec[int(i)] for i in npz["ids"]]
        call_embs = npz["call_embs"]
        bg_embs = npz["bg_embs"]
        selected = measured
        print(f"Loaded cache: {len(measured)} measured, {len(embed_records)} embedded.", flush=True)
    else:
        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT id, source, lat, lng, raw, recordist, file_path
            FROM recordings
            WHERE downloaded = 1
              AND (slug = 'common-raven' OR species IN ('Common Raven', 'Northern Raven', 'Corvus corax'))
            """
        ).fetchall()
        conn.close()

        by_region_person = defaultdict(lambda: defaultdict(list))
        for rid, src, lat, lng, raw, rec, fp in rows:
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
            reg = assign_region(float(lat), float(lng))
            if reg is None:
                continue
            person = (rec or "").strip().lower() or f"anon_{rid}"
            meta = {
                "region": reg,
                "lat": float(lat),
                "lng": float(lng),
                "grid_5deg": f"{int(np.floor(lat / 5.0)) * 5}_{int(np.floor(lng / 5.0)) * 5}",
                "archive": archive_label(src),
                "person": person,
            }
            by_region_person[reg][person].append((rid, str(path), meta))

        # Pick 1 recording per independent person, up to MAX_PEOPLE_PER_REGION per macro-region
        selected = []
        for reg in ("Europe", "NA_Cal_SW", "NA_PNW_AK", "NA_Rockies_Int", "NA_East_NE"):
            ppl = sorted(by_region_person[reg].keys())
            rng.shuffle(ppl)
            picked_ppl = ppl[:MAX_PEOPLE_PER_REGION]
            for idx, p in enumerate(picked_ppl):
                recs = sorted(by_region_person[reg][p], key=lambda t: t[0])
                rid, path_str, meta = recs[int(rng.integers(0, len(recs)))]
                want_clips = idx < MAX_EMBED_PER_REGION
                selected.append((rid, path_str, meta, want_clips))

        print(f"Measuring {len(selected)} independent Common Raven recordists across {WORKERS} workers...", flush=True)
        measured = []
        embed_records = []
        all_call_clips = []
        call_slices = []
        all_bg_clips = []
        bg_indices = []

        with ProcessPoolExecutor(max_workers=WORKERS) as ex:
            for res, clips, bg in ex.map(worker_measure, selected, chunksize=8):
                if res is None:
                    continue
                measured.append(res)
                if clips and bg is not None:
                    start = len(all_call_clips)
                    all_call_clips.extend(clips)
                    call_slices.append((start, len(all_call_clips)))
                    bg_indices.append(len(all_bg_clips))
                    all_bg_clips.append(bg)
                    embed_records.append(res)

        print(f"Usable raven recordings: {len(measured)} / {len(selected)} | Embedding {len(embed_records)} ({len(all_call_clips)} calls + {len(all_bg_clips)} bg)...", flush=True)
        call_embs_raw = embed_batch_birdnet(all_call_clips)
        bg_embs = embed_batch_birdnet(all_bg_clips)
        call_embs = np.stack([call_embs_raw[a:b].mean(0) for a, b in call_slices])

        (OUT_DATA / "measured.json").write_text(json.dumps(measured, indent=2))
        np.savez_compressed(
            OUT_DATA / "embeddings.npz",
            ids=np.array([r["id"] for r in embed_records]),
            call_embs=call_embs,
            bg_embs=bg_embs,
        )

    # Regional acoustic summary
    region_summary = {}
    for reg in ("Europe", "NA_Cal_SW", "NA_PNW_AK", "NA_Rockies_Int", "NA_East_NE"):
        sub = [r for r in measured if r["region"] == reg]
        region_summary[reg] = {
            "people": len(sub),
            "pitch_hz_med": round(float(np.median([r["pitch_cep_hz"] for r in sub])), 1) if sub else None,
            "pitch_st_mean": round(float(np.mean([r["pitch_cep_st"] for r in sub])), 3) if sub else None,
            "roughness_db_mean": round(float(np.mean([r["roughness_db"] for r in sub])), 3) if sub else None,
            "duration_ms_mean": round(float(np.mean([r["duration_ms"] for r in sub])), 1) if sub else None,
            "centroid_hz_mean": round(float(np.mean([r["centroid_hz"] for r in sub])), 1) if sub else None,
            "snr_db_mean": round(float(np.mean([r["snr_db"] for r in sub])), 2) if sub else None,
        }

    def run_task(mask_a, mask_b, label_a, label_b):
        # Acoustic feature diffs (B minus A) & 6-feature classifier on all measured people
        sub_a = [r for r in measured if mask_a(r)]
        sub_b = [r for r in measured if mask_b(r)]
        diffs = {
            c: bootstrap_diff([r[c] for r in sub_a], [r[c] for r in sub_b], rng)
            for c in FEATURES + ["pitch_cep_hz", "snr_db"]
        }
        both = sub_a + sub_b
        Xa = np.array([[r[c] for c in FEATURES] for r in both], dtype=float)
        ya = np.array([0] * len(sub_a) + [1] * len(sub_b), dtype=int)
        ga_person = np.array([r["person"] for r in both])
        ga_grid = np.array([r["grid_5deg"] for r in both])
        clf_ac = eval_binary(Xa, ya, ga_person, use_pca=False, rng=rng, n_perm=200)
        clf_snr = eval_binary(np.array([[r["snr_db"]] for r in both]), ya, ga_person, use_pca=False, rng=rng, n_perm=200)

        # BirdNET call vs background embeddings on embedded subset
        idx_a = [i for i, r in enumerate(embed_records) if mask_a(r)]
        idx_b = [i for i, r in enumerate(embed_records) if mask_b(r)]
        idx = idx_a + idx_b
        ye = np.array([0] * len(idx_a) + [1] * len(idx_b), dtype=int)
        ge_person = np.array([embed_records[i]["person"] for i in idx])
        ge_grid = np.array([embed_records[i]["grid_5deg"] for i in idx])
        clf_bn_call_person = eval_binary(call_embs[idx], ye, ge_person, use_pca=True, rng=rng, n_perm=200)
        clf_bn_bg_person = eval_binary(bg_embs[idx], ye, ge_person, use_pca=True, rng=rng, n_perm=200)
        clf_bn_call_grid = eval_binary(call_embs[idx], ye, ge_grid, use_pca=True, rng=rng, n_perm=200)
        clf_bn_bg_grid = eval_binary(bg_embs[idx], ye, ge_grid, use_pca=True, rng=rng, n_perm=200)
        print(f"Done task {label_b} vs {label_a}: BN_call={clf_bn_call_person.get('auc')} BN_bg={clf_bn_bg_person.get('auc')} ac={clf_ac.get('auc')}", flush=True)
        return {
            "contrast": f"{label_b} minus {label_a}",
            "feature_diffs": diffs,
            "acoustics_6feat_by_person": clf_ac,
            "snr_only_by_person": clf_snr,
            "birdnet_calls_by_person": clf_bn_call_person,
            "birdnet_bg_by_person": clf_bn_bg_person,
            "birdnet_calls_by_5deg_grid": clf_bn_call_grid,
            "birdnet_bg_by_5deg_grid": clf_bn_bg_grid,
        }

    # Q3a: North America vs Europe
    q3a = run_task(
        lambda r: r["region"] == "Europe",
        lambda r: r["region"].startswith("NA_"),
        "Europe",
        "NorthAmerica",
    )
    # Q3b: California/SW clade vs Holarctic North America (PNW/AK + Rockies + East/NE)
    q3b_cal_vs_hol = run_task(
        lambda r: r["region"] in ("NA_PNW_AK", "NA_Rockies_Int", "NA_East_NE"),
        lambda r: r["region"] == "NA_Cal_SW",
        "NA_Holarctic",
        "NA_Cal_SW",
    )
    # Q3b tight geographic neighbor check: California/SW vs PNW/Alaska (same Pacific side, across clade boundary!)
    q3b_cal_vs_pnw = run_task(
        lambda r: r["region"] == "NA_PNW_AK",
        lambda r: r["region"] == "NA_Cal_SW",
        "NA_PNW_AK",
        "NA_Cal_SW",
    )
    # Q3c: North America West (lng < -104) vs East (lng > -98), paralleling American Crow 0326/0349!
    q3c_west_vs_east = run_task(
        lambda r: r["region"].startswith("NA_") and r["lng"] > -98.0,
        lambda r: r["region"].startswith("NA_") and r["lng"] < -104.0,
        "NA_East",
        "NA_West",
    )
    # Also test Holarctic-only West (PNW/AK + Rockies, excluding Cal/SW) vs NA East!
    q3c_pnw_vs_east = run_task(
        lambda r: r["region"] == "NA_East_NE",
        lambda r: r["region"] == "NA_PNW_AK",
        "NA_East_NE",
        "NA_PNW_AK",
    )

    results = {
        "counts": {
            "selected_people": len(selected),
            "usable_people": len(measured),
            "embedded_people": len(embed_records),
        },
        "region_summary": region_summary,
        "q3a_north_america_vs_europe": q3a,
        "q3b_california_vs_holarctic_na": q3b_cal_vs_hol,
        "q3b_california_vs_pnw_ak": q3b_cal_vs_pnw,
        "q3c_na_west_vs_east": q3c_west_vs_east,
        "q3c_pnw_ak_vs_east_ne": q3c_pnw_vs_east,
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
