"""Experiment 0126 step 1 (CPU): scan clean short video clips for Corvus calls,
cache per-window BirdNET 1024-d embeddings (Corvus + crow-free background +
isolated caw-centered phase-control embedding), 0109 crowd-count scores,
5-class call-type probabilities, SNR/loudness, 0103 single-caw caw_44d/prosody_15d,
and 0115 bout_syntax_28d.

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0126-video-summon-call/audio_scan.py \
        --source-dirs <dir1> [<dir2> ...]
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib import util
from pathlib import Path

import joblib
import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_0126")
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0126-video-summon-call"
COUNT_HEAD_PATH = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"
CALLTYPE_HEAD_PATH = REPO / "pipelines" / "training" / "models" / "american-crow" / "calltype_clf.joblib"

MAX_AUDIO_S = 120.0
MIN_DURATION_S = 12.0
MIN_TAIL_S = 6.0
MUSIC_CUT = 0.10
MAX_BG_WINDOWS = 10

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(REPO / "pipelines" / "training"))
sys.path.insert(0, str(REPO / "experiments" / "0102-archive-remarks-semantics"))
sys.path.insert(0, str(REPO / "experiments" / "0103-caw-level-and-posture-controls"))
from crowgpt.progress import Run  # noqa: E402
import run as exp102  # noqa: E402
import extract_caws as exp103  # noqa: E402

CORVUS_COMMONS = {
    "american crow", "northwestern crow", "carrion crow", "hooded crow", "rook",
    "eurasian jackdaw", "fish crow", "common raven", "large-billed crow", "house crow",
    "chihuahuan raven", "australian raven", "little raven", "pied crow", "palm crow",
    "torresian crow", "forest raven", "brown-necked raven", "fan-tailed raven",
    "tamaulipas crow", "sinaloa crow", "mexican crow",
}

PROSODY_IDX = [0, 1, 2, 3, 5]  # caw_dur_s, attack_frac, peak_to_mean_rms, f0_med_hz, f0_slope_hz_s
BOUT_GAP_S = 1.50

_ANALYZER = None
_DEVNULL = None
_COUNT_HEAD = None
_CALLTYPE_CLF = None
_CALLTYPE_CLASSES = None
_INTENSITY_CLS = None


def _opaque(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:10]


def _is_corvus(common: str, sci: str) -> bool:
    c = (common or "").strip().lower()
    s = (sci or "").strip().lower()
    return c in CORVUS_COMMONS or s.startswith("corvus ")


def _probe_duration(path: str) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return float(out)
    except Exception:
        return 0.0


def _extract_uploader(post_json: Path, fallback: str) -> str:
    if not post_json.exists():
        return fallback
    try:
        j = json.loads(post_json.read_text())
        for field in ("author", "ownerUsername", "username", "channel_id", "channel"):
            val = j.get(field)
            if isinstance(val, str) and val.strip() and val.strip().lower() not in ("[deleted]", "none"):
                return val.strip().lower()
    except Exception:
        pass
    return fallback


def _extract_post_duration(post_json: Path) -> float | None:
    if not post_json.exists():
        return None
    try:
        j = json.loads(post_json.read_text())
        for key in ("media", "secure_media"):
            m = j.get(key) or {}
            if isinstance(m, dict):
                for sub in m.values():
                    if isinstance(sub, dict) and sub.get("duration"):
                        return float(sub["duration"])
        if j.get("videoDuration"):
            return float(j["videoDuration"])
    except Exception:
        pass
    return None


def discover_clips(source_dirs: list[Path]) -> list[dict]:
    """Discover clean video+audio clip pairs across provided directories."""
    clips = []
    seen_keys = set()
    for sdir in source_dirs:
        if not sdir.exists():
            continue
        for p in sorted(sdir.iterdir()):
            if not p.is_dir():
                continue
            v = p / "video.mp4"
            a = p / "audio.mp4"
            if not (v.exists() and a.exists()):
                continue
            mj = p / "music.json"
            mf = 0.0
            if mj.exists():
                try:
                    mf = float(json.loads(mj.read_text()).get("fraction", 1.0))
                except Exception:
                    mf = 1.0
                if mf > MUSIC_CUT:
                    continue
            pj = p / "post.json"
            dur_hint = _extract_post_duration(pj)
            if dur_hint is not None and dur_hint < MIN_DURATION_S - 1.0:
                continue
            rel_id = f"{sdir.name}/{p.name}"
            key = _opaque(f"0126:{rel_id}")
            if key in seen_keys:
                continue
            seen_keys.add(key)
            uploader = _opaque(f"up:{_extract_uploader(pj, rel_id)}")
            clips.append({
                "key": key,
                "uploader": uploader,
                "music_fraction": round(mf, 4),
                "dur_hint": dur_hint,
                "audio": str(a),
                "video": str(v),
            })
    clips.sort(key=lambda x: x["key"])
    return clips


def _window_audio_stats(y22: np.ndarray, sr: int, st: float, en: float) -> tuple[float, float, float]:
    """Return (crow_rms_db, noise_p10_db, snr_db) in [st, en]."""
    i0 = max(0, int(round(st * sr)))
    i1 = min(len(y22), int(round(en * sr)))
    seg = y22[i0:i1]
    if len(seg) < int(0.3 * sr):
        return -80.0, -80.0, 0.0
    b, a = butter(4, [700.0 / (sr / 2), 4500.0 / (sr / 2)], btype="band")
    yf = filtfilt(b, a, seg).astype(np.float32)
    hop = max(1, int(round(0.050 * sr)))
    rms = librosa.feature.rms(y=yf, frame_length=hop * 2, hop_length=hop)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-6))
    crow_rms_db = float(20.0 * np.log10(max(float(np.sqrt(np.mean(yf ** 2))), 1e-6)))
    noise_p10_db = float(np.percentile(rms_db, 10))
    return round(crow_rms_db, 2), round(noise_p10_db, 2), round(crow_rms_db - noise_p10_db, 2)


def _compute_bout_28d(caws: list[dict]) -> np.ndarray:
    """Compute 0115's 28-d (cadence_10d + order_18d) over a list of caws with prosody."""
    if not caws:
        return np.zeros(28, dtype=np.float32)
    ordered = sorted(caws, key=lambda c: c["onset"])
    bouts = [[ordered[0]]]
    for c in ordered[1:]:
        if c["onset"] - bouts[-1][-1]["offset"] <= BOUT_GAP_S:
            bouts[-1].append(c)
        else:
            bouts.append([c])
    lengths = np.array([len(b) for b in bouts], dtype=np.float64)
    multi = [b for b in bouts if len(b) >= 2]
    total_caws = float(lengths.sum())
    multi_caws = float(sum(len(b) for b in multi))
    icis = []
    multi_durs = []
    gaps = []
    for bi, b in enumerate(bouts):
        if len(b) >= 2:
            ons = np.array([c["onset"] for c in b], dtype=np.float64)
            icis.extend(np.diff(ons).tolist())
            multi_durs.append(float(b[-1]["offset"] - b[0]["onset"]))
        if bi + 1 < len(bouts):
            g = float(bouts[bi + 1][0]["onset"] - b[-1]["offset"])
            if 0.0 < g <= 10.0:
                gaps.append(g)
    icis_arr = np.array(icis, dtype=np.float64)
    cadence = np.array([
        float(np.mean(lengths)),
        float(np.std(lengths)),
        float(np.max(lengths)),
        float(multi_caws / max(total_caws, 1.0)),
        float(np.mean(multi_durs)) if multi_durs else 0.0,
        float(np.mean(icis_arr)) if len(icis_arr) else 0.0,
        float(np.median(icis_arr)) if len(icis_arr) else 0.0,
        float(np.percentile(icis_arr, 75) - np.percentile(icis_arr, 25)) if len(icis_arr) >= 2 else 0.0,
        float(np.std(icis_arr) / max(float(np.mean(icis_arr)), 1e-6)) if len(icis_arr) >= 2 else 0.0,
        float(np.median(gaps)) if gaps else 0.0,
    ], dtype=np.float32)

    slopes, deltas = [], []
    sd_s, sd_a, sf_s, sf_a, accels = [], [], [], [], []
    for b in multi:
        K = len(b)
        P = np.array([c["prosody"] for c in b], dtype=np.float64)
        ons = np.array([c["onset"] for c in b], dtype=np.float64)
        b_icis = np.diff(ons)
        t_norm = np.linspace(0.0, 1.0, K)
        t_c = t_norm - t_norm.mean()
        denom = float(np.sum(t_c ** 2))
        sl = ((t_c[:, None] * (P - P.mean(axis=0))).sum(axis=0) / max(denom, 1e-9)) if denom > 0 else np.zeros(5)
        slopes.append(sl)
        deltas.append([P[-1, 0] - P[0, 0], P[-1, 3] - P[0, 3], P[-1, 1] - P[0, 1]])
        dd = np.diff(P[:, 0])
        df = np.diff(P[:, 3])
        sd_s.extend(dd.tolist())
        sd_a.extend(np.abs(dd).tolist())
        sf_s.extend(df.tolist())
        sf_a.extend(np.abs(df).tolist())
        if len(b_icis) >= 2:
            accels.append(float(np.log((b_icis[-1] + 0.05) / (b_icis[0] + 0.05))))
    if slopes:
        S = np.asarray(slopes, dtype=np.float64)
        D = np.asarray(deltas, dtype=np.float64)
        order = np.array([
            *np.mean(S, axis=0).tolist(),
            *np.std(S, axis=0).tolist(),
            *np.mean(D, axis=0).tolist(),
            float(np.mean(sd_s)) if sd_s else 0.0,
            float(np.mean(sd_a)) if sd_a else 0.0,
            float(np.mean(sf_s)) if sf_s else 0.0,
            float(np.mean(sf_a)) if sf_a else 0.0,
            float(np.mean(accels)) if accels else 0.0,
        ], dtype=np.float32)
    else:
        order = np.zeros(18, dtype=np.float32)
    vec = np.concatenate([cadence, order]).astype(np.float32)
    return np.nan_to_num(vec, nan=0.0, posinf=0.0, neginf=0.0)


def _embed_isolated_caw(y48: np.ndarray, sr48: int, onset: float, offset: float) -> np.ndarray | None:
    """Center a single caw in a 3.0 s zero buffer with 10 ms fades and embed via BirdNET."""
    from birdnetlib import Recording

    i0 = max(0, int(round((onset - 0.02) * sr48)))
    i1 = min(len(y48), int(round((offset + 0.02) * sr48)))
    seg = y48[i0:i1].astype(np.float32)
    if len(seg) < int(0.06 * sr48):
        return None
    fade = min(int(0.01 * sr48), len(seg) // 4)
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        seg = seg.copy()
        seg[:fade] *= ramp
        seg[-fade:] *= ramp[::-1]
    buf = np.zeros(3 * sr48, dtype=np.float32)
    if len(seg) >= len(buf):
        buf[:] = seg[: len(buf)]
    else:
        start = (len(buf) - len(seg)) // 2
        buf[start : start + len(seg)] = seg
    fd, tmp_wav = tempfile.mkstemp(suffix=".wav", dir="/tmp")
    os.close(fd)
    try:
        sf.write(tmp_wav, buf, sr48)
        with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
            rec = Recording(_ANALYZER, tmp_wav, min_conf=0.05)
            rec.extract_embeddings()
        if rec.embeddings:
            emb = np.asarray(rec.embeddings[0]["embeddings"], dtype=np.float32)
            if np.isfinite(emb).all():
                return emb
    except Exception:
        return None
    finally:
        if os.path.exists(tmp_wav):
            try:
                os.unlink(tmp_wav)
            except OSError:
                pass
    return None


def _init_worker():
    global _ANALYZER, _DEVNULL, _COUNT_HEAD, _CALLTYPE_CLF, _CALLTYPE_CLASSES, _INTENSITY_CLS
    _DEVNULL = open(os.devnull, "w")
    from birdnetlib.analyzer import Analyzer

    with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
        _ANALYZER = Analyzer()
    if COUNT_HEAD_PATH.exists():
        _COUNT_HEAD = joblib.load(COUNT_HEAD_PATH)
    if CALLTYPE_HEAD_PATH.exists():
        bundle = joblib.load(CALLTYPE_HEAD_PATH)
        _CALLTYPE_CLF = bundle["model"]
        _CALLTYPE_CLASSES = list(bundle.get("classes") or getattr(_CALLTYPE_CLF, "classes", []))
    spec = util.spec_from_file_location(
        "exp105",
        REPO / "experiments" / "0105-does-calling-change-when-the-recordist-says-so" / "run.py",
    )
    mod = util.module_from_spec(spec)
    sys.modules["exp105"] = mod
    spec.loader.exec_module(mod)
    _INTENSITY_CLS = mod.CallingIntensity


def _scan_one(item: dict) -> dict:
    from birdnetlib import Recording

    key = item["key"]
    audio_path = item["audio"]
    video_path = item["video"]
    dur = item.get("dur_hint") or _probe_duration(video_path)
    if dur < MIN_DURATION_S:
        return {"key": key, "status": "short", "duration_s": round(dur, 2)}

    fd, tmp_wav = tempfile.mkstemp(suffix=".wav", dir="/tmp")
    os.close(fd)
    try:
        subprocess.check_call(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", audio_path,
                "-ac", "1", "-ar", "48000",
                "-t", str(MAX_AUDIO_S),
                tmp_wav,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        y48, sr48 = sf.read(tmp_wav, dtype="float32")
        if y48.ndim > 1:
            y48 = y48.mean(axis=1)
        audio_dur = len(y48) / float(sr48)
        eff_dur = min(dur, audio_dur) if dur > 0 else audio_dur
        if eff_dur < MIN_DURATION_S:
            return {"key": key, "status": "short", "duration_s": round(eff_dur, 2)}

        with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
            rec = Recording(_ANALYZER, tmp_wav, min_conf=0.05)
            rec.analyze()
            rec.extract_embeddings()
    except Exception as ex:
        return {"key": key, "status": "error", "error": str(ex)[:160]}
    finally:
        if os.path.exists(tmp_wav):
            try:
                os.unlink(tmp_wav)
            except OSError:
                pass

    segs = rec.embeddings or []
    if not segs:
        return {"key": key, "status": "no_emb", "duration_s": round(eff_dur, 2)}

    win_corvus = defaultdict(float)
    win_corvus_sp = {}
    win_amecro = defaultdict(float)
    win_raptor = defaultdict(float)
    win_non_corvus = defaultdict(int)
    corvus_species = Counter()
    max_raptor = 0.0
    raptors = set()

    for det in rec.detections or []:
        win = (round(float(det["start_time"]), 2), round(float(det["end_time"]), 2))
        common = det.get("common_name", "")
        sci = det.get("scientific_name", "")
        conf = float(det["confidence"])
        if _is_corvus(common, sci):
            if conf > win_corvus[win]:
                win_corvus[win] = conf
                win_corvus_sp[win] = common
            if conf >= 0.25:
                corvus_species[common] += 1
            if exp103._is_american_crow(common, sci):
                win_amecro[win] = max(win_amecro[win], conf)
        else:
            win_non_corvus[win] += 1
            if exp102._is_raptor(common, sci):
                win_raptor[win] = max(win_raptor[win], conf)
                max_raptor = max(max_raptor, conf)
                raptors.add(common)

    # Check if there is at least one usable Corvus window with >= MIN_TAIL_S remaining
    usable_wins = [
        (st, en)
        for (st, en), conf in win_corvus.items()
        if conf >= 0.25 and (eff_dur - en) >= MIN_TAIL_S
    ]
    if not usable_wins:
        return {
            "key": key,
            "status": "no_early_corvus",
            "duration_s": round(eff_dur, 2),
            "n_any_corvus": sum(1 for c in win_corvus.values() if c >= 0.25),
        }

    # Resample to 22050 Hz for 0103 caw segmentation and SNR stats
    y22 = librosa.resample(y48, orig_sr=sr48, target_sr=22050).astype(np.float32)
    sr22 = 22050
    try:
        intensity = _INTENSITY_CLS(Path(audio_path))
    except Exception:
        intensity = None

    corvus_windows = []
    corvus_embs = []
    bg_windows = []
    bg_embs = []

    for s in segs:
        emb = np.asarray(s["embeddings"], dtype=np.float32)
        if not np.isfinite(emb).all():
            continue
        st_s = round(float(s["start_time"]), 2)
        en_s = round(float(s["end_time"]), 2)
        win = (st_s, en_s)
        cv_c = win_corvus.get(win, 0.0)
        am_c = win_amecro.get(win, 0.0)
        rap_c = win_raptor.get(win, 0.0)
        non_cv = win_non_corvus.get(win, 0)

        if cv_c >= 0.25:
            p_sev = float(_COUNT_HEAD.predict_proba(emb.reshape(1, -1))[0, 1]) if _COUNT_HEAD is not None else 0.5
            ct_probs = {}
            if _CALLTYPE_CLF is not None:
                pr = _CALLTYPE_CLF.predict_proba(emb.reshape(1, -1))[0]
                ct_probs = {c: round(float(v), 4) for c, v in zip(_CALLTYPE_CLASSES, pr)}
            crow_db, noise_db, snr_db = _window_audio_stats(y22, sr22, st_s, en_s)
            caw_r = round(intensity.caw_rate(st_s, en_s), 4) if intensity is not None else 0.0
            duty_w = round(intensity.duty_cycle(st_s, en_s), 4) if intensity is not None else 0.0
            corvus_windows.append({
                "start_s": st_s,
                "end_s": en_s,
                "species": win_corvus_sp.get(win, ""),
                "corvus_conf": round(cv_c, 4),
                "amecro_conf": round(am_c, 4),
                "pure_corvus": bool(non_cv == 0),
                "p_several": round(p_sev, 4),
                "crow_rms_db": crow_db,
                "noise_p10_db": noise_db,
                "snr_db": snr_db,
                "caw_rate": caw_r,
                "duty_u": duty_w,
                "call_type_probs": ct_probs,
            })
            corvus_embs.append(emb)
        elif cv_c < 0.05 and rap_c < 0.05:
            bg_windows.append({"start_s": st_s, "end_s": en_s, "strict_silent": bool(non_cv == 0)})
            bg_embs.append(emb)

    if not corvus_windows:
        return {"key": key, "status": "no_early_corvus", "duration_s": round(eff_dur, 2)}

    # Cap background windows evenly
    if len(bg_windows) > MAX_BG_WINDOWS:
        idxs = np.linspace(0, len(bg_windows) - 1, MAX_BG_WINDOWS, dtype=int).tolist()
        bg_windows = [bg_windows[i] for i in idxs]
        bg_embs = [bg_embs[i] for i in idxs]

    # Segment individual caws across all Corvus windows
    all_win_spans = [(w["start_s"], w["end_s"]) for w in corvus_windows]
    caws = exp103.segment_caws_in_windows(y22, sr22, all_win_spans, max_caws=40)
    caw_records = []
    for c in caws:
        i0 = max(0, int(round(c["onset"] * sr22)))
        i1 = min(len(y22), int(round(c["offset"] * sr22)))
        feat = exp103.extract_caw_44d(y22[i0:i1], sr22)
        caw_records.append({
            "onset": c["onset"],
            "offset": c["offset"],
            "dur": c["dur"],
            "snr": round(c["snr"], 3),
            "caw_44d": feat,
            "prosody": feat[PROSODY_IDX].tolist(),
        })

    # Pre-registered focal window selection (blind to embeddings):
    # earliest low-crowd (p_several < 0.70) Corvus window leaving >= MIN_TAIL_S
    # (fallback: earliest Corvus window leaving >= MIN_TAIL_S, flagged low_crowd=False)
    tail_cands = [(i, w) for i, w in enumerate(corvus_windows) if (eff_dur - w["end_s"]) >= MIN_TAIL_S and w["end_s"] <= 90.0 - MIN_TAIL_S]
    if not tail_cands:
        tail_cands = [(i, w) for i, w in enumerate(corvus_windows) if (eff_dur - w["end_s"]) >= MIN_TAIL_S]
    low_crowd_cands = [(i, w) for i, w in tail_cands if w["p_several"] < 0.70]
    if low_crowd_cands:
        focal_idx, focal_w = low_crowd_cands[0]
        focal_low_crowd = True
    else:
        focal_idx, focal_w = tail_cands[0]
        focal_low_crowd = False

    # Find segmented caws inside or around focal window
    fw_st, fw_en = focal_w["start_s"], focal_w["end_s"]
    focal_caws = [c for c in caw_records if (c["onset"] >= fw_st - 0.1 and c["offset"] <= fw_en + 0.1)]
    local_bout_caws = [c for c in caw_records if (c["onset"] >= fw_st - 1.5 and c["offset"] <= fw_en + 1.5)]

    if focal_caws:
        best_caw = max(focal_caws, key=lambda c: c["snr"])
        t_call = round(float(focal_caws[0]["onset"]), 3)
        focal_caw_44d = np.mean([c["caw_44d"] for c in focal_caws], axis=0).astype(np.float32)
        iso_caw_emb = _embed_isolated_caw(y48, sr48, best_caw["onset"], best_caw["offset"])
    else:
        t_call = round(float(fw_st + 1.5), 3)
        focal_caw_44d = np.mean([c["caw_44d"] for c in caw_records], axis=0).astype(np.float32) if caw_records else np.zeros(44, dtype=np.float32)
        iso_caw_emb = None

    bout_28d = _compute_bout_28d(local_bout_caws if len(local_bout_caws) >= 2 else caw_records)
    top_sp = corvus_species.most_common(1)[0][0] if corvus_species else focal_w["species"]

    return {
        "key": key,
        "status": "usable",
        "uploader": item["uploader"],
        "duration_s": round(eff_dur, 2),
        "music_fraction": item["music_fraction"],
        "top_species": top_sp,
        "is_american_crow": bool(exp103._is_american_crow(top_sp, "")),
        "has_raptor": bool(max_raptor >= 0.10),
        "max_raptor_conf": round(max_raptor, 4),
        "raptors": sorted(raptors),
        "n_corvus_windows": len(corvus_windows),
        "n_pure_corvus_windows": sum(1 for w in corvus_windows if w["pure_corvus"]),
        "n_bg_windows": len(bg_windows),
        "n_caws": len(caw_records),
        "focal_idx": focal_idx,
        "focal_low_crowd": focal_low_crowd,
        "t_call": t_call,
        "focal_window": focal_w,
        "windows": corvus_windows,
        "bg_windows": bg_windows,
        "caws": [{"onset": c["onset"], "offset": c["offset"], "dur": c["dur"], "snr": c["snr"]} for c in caw_records],
        "_corvus_embs": np.asarray(corvus_embs, dtype=np.float32),
        "_bg_embs": np.asarray(bg_embs, dtype=np.float32) if bg_embs else np.zeros((0, 1024), dtype=np.float32),
        "_iso_caw_emb": iso_caw_emb if iso_caw_emb is not None else np.zeros(1024, dtype=np.float32),
        "_has_iso_caw_emb": bool(iso_caw_emb is not None),
        "_focal_caw_44d": focal_caw_44d,
        "_bout_28d": bout_28d,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dirs", nargs="+", required=True, help="Directories containing per-clip subfolders")
    ap.add_argument("--workers", type=int, default=20)
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    run = Run("0126 — video summon call audio scan", stages=["discover", "scan", "save"])

    with run.stage("discover") as st:
        clips = discover_clips([Path(d) for d in args.source_dirs])
        (OUT_DIR / "manifest.json").write_text(json.dumps(clips, indent=2) + "\n")
        st.update(len(clips), total=len(clips), extra="candidate clean clips")
        print(f"Discovered {len(clips)} clean video+audio clips across {len(args.source_dirs)} dirs")

    records = []
    status_counts = Counter()
    npz_data = {}

    with run.stage("scan") as st:
        st.update(0, total=len(clips), extra="starting")
        with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker) as ex:
            futs = [ex.submit(_scan_one, c) for c in clips]
            done = 0
            usable = 0
            for fut in as_completed(futs):
                r = fut.result()
                done += 1
                status_counts[r["status"]] += 1
                if r["status"] == "usable":
                    usable += 1
                    k = r["key"]
                    npz_data[f"{k}:win_embs"] = r.pop("_corvus_embs")
                    npz_data[f"{k}:bg_embs"] = r.pop("_bg_embs")
                    npz_data[f"{k}:iso_caw_emb"] = r.pop("_iso_caw_emb")
                    r["has_iso_caw_emb"] = r.pop("_has_iso_caw_emb")
                    npz_data[f"{k}:caw_44d"] = r.pop("_focal_caw_44d")
                    npz_data[f"{k}:bout_28d"] = r.pop("_bout_28d")
                    records.append(r)
                if done % 50 == 0 or done == len(clips):
                    st.update(done, total=len(clips), extra=f"{usable} usable")

    records.sort(key=lambda x: x["key"])
    with run.stage("save") as st:
        (OUT_DIR / "audio_records.json").write_text(json.dumps(records, indent=2) + "\n")
        np.savez_compressed(OUT_DIR / "audio_features.npz", **npz_data)
        summary = {
            "total_discovered": len(clips),
            "status_counts": dict(status_counts),
            "usable_clips": len(records),
            "usable_low_crowd": sum(1 for r in records if r["focal_low_crowd"]),
            "usable_american_crow": sum(1 for r in records if r["is_american_crow"]),
            "usable_no_raptor": sum(1 for r in records if not r["has_raptor"]),
            "usable_with_bg": sum(1 for r in records if r["n_bg_windows"] > 0),
            "unique_uploaders": len({r["uploader"] for r in records}),
            "top_species": Counter(r["top_species"] for r in records).most_common(15),
        }
        (OUT_DIR / "audio_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        st.update(1, total=1, extra=f"saved {len(records)} usable clips")
        print(json.dumps(summary, indent=2))

    run.note(f"Saved {len(records)} usable Corvus clips out of {len(clips)} scanned")


if __name__ == "__main__":
    main()
