"""Experiment 0128 step 1 (CPU): extract pure-Corvus single-bird caw duration
(caw_dur_s + SNR-invariant caw_fwhm_s), prosody_15d, caw_44d, bout_syntax_28d,
BirdNET 3s & isolated-caw embeddings, 0109 P(several), SNR, and 5-class
flight-call probabilities across all 7 Corvus species in corvid.db (Domain A:
American Crow + 0102/0110; Domain B: 6 non-American Corvus species).

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0128-flying-vs-perched-caller/extract_archives.py --workers 20
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import joblib
import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt, find_peaks

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_0128")
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0128-flying-vs-perched"
DB_PATH = DATA_DIR / "corvid.db"
COUNT_HEAD_PATH = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"
CALLTYPE_HEAD_PATH = REPO / "pipelines" / "training" / "models" / "american-crow" / "calltype_clf.joblib"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(REPO / "pipelines" / "training"))
sys.path.insert(0, str(REPO / "experiments" / "0102-archive-remarks-semantics"))
sys.path.insert(0, str(REPO / "experiments" / "0103-caw-level-and-posture-controls"))
sys.path.insert(0, str(REPO / "experiments" / "0126-video-summon-call"))
from crowgpt.progress import Run  # noqa: E402
import run as exp102  # noqa: E402
import extract_caws as exp103  # noqa: E402
import audio_scan as exp126  # noqa: E402

SPECIES_SLUGS = (
    "american-crow",
    "carrion-crow",
    "hooded-crow",
    "common-raven",
    "rook",
    "eurasian-jackdaw",
    "fish-crow",
)

FLY_RE = re.compile(
    r"\b(in flight|flying|flew over|fly-?over|flyby|flight call|on the wing|soaring|overhead)\b",
    re.I,
)
PERCH_RE = re.compile(
    r"\b(perched|perching|sitting on|sitting in|on a wire|on wire|on branch|in tree|in a tree|"
    r"on roof|on fence|on ground|foraging on ground|standing on)\b",
    re.I,
)
BEG_RE = re.compile(r"\b(beg|begging|juvenile|fledg\w*|chick|nestling|immature|young)\b", re.I)
RAP_RE = re.compile(r"\b(hawk|owl|eagle|falcon|osprey|kestrel|mob|mobbing|harass|predator|raptor)\b", re.I)

MAX_AUDIO_S = 90.0
T_SINGLE = 0.5826  # 0109/0113 90% one-crow precision cut
PROSODY_IDX = [0, 1, 2, 3, 5]

_ANALYZER = None
_DEVNULL = None
_COUNT_HEAD = None
_CALLTYPE_CLF = None
_CALLTYPE_CLASSES = None


def resolve_path(raw: str | None) -> str | None:
    if not raw:
        return None
    p = Path(raw)
    if p.exists():
        return str(p)
    if "/data/" in raw:
        cand = DATA_DIR / raw.split("/data/", 1)[1]
        if cand.exists():
            return str(cand)
    return None


def compute_caw_fwhm(y22: np.ndarray, sr: int, onset: float, offset: float) -> float:
    """SNR-invariant full-width at half-maximum (50% of peak above local floor)."""
    pad = 0.08
    i0 = max(0, int(round((onset - pad) * sr)))
    i1 = min(len(y22), int(round((offset + pad) * sr)))
    seg = y22[i0:i1]
    if len(seg) < int(0.08 * sr):
        return float(offset - onset)
    b, a = butter(4, [700.0 / (sr / 2), 4500.0 / (sr / 2)], btype="band")
    yf = filtfilt(b, a, seg).astype(np.float32)
    hop = max(1, int(round(0.005 * sr)))
    env = librosa.feature.rms(y=yf, frame_length=hop * 2, hop_length=hop)[0]
    env_sr = sr / hop
    # Find peak inside core [onset, offset]
    c0 = max(0, int(round((onset - i0 / sr) * env_sr)))
    c1 = min(len(env), int(round((offset - i0 / sr) * env_sr)))
    if c1 <= c0:
        return float(offset - onset)
    pk_rel = c0 + int(np.argmax(env[c0:c1]))
    pk_val = float(env[pk_rel])
    floor = float(np.percentile(env, 10))
    half = floor + 0.50 * (pk_val - floor)
    l_idx = pk_rel
    while l_idx > 0 and env[l_idx] > half:
        l_idx -= 1
    r_idx = pk_rel
    while r_idx < len(env) - 1 and env[r_idx] > half:
        r_idx += 1
    return round(float((r_idx - l_idx) / env_sr), 4)


def build_archive_manifest() -> list[dict]:
    """Select deduplicated, observer-grouped flying vs. perched recordings across
    7 Corvus species in corvid.db, incorporating 0102/0110 American Crow labels."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

    # Load 0102 and 0110 coded American Crow flight_contact & food_foraging IDs
    am_coded: dict[int, tuple[str, str]] = {}  # rec_id -> (label, origin)
    p102_rec = DATA_DIR / "experiments" / "0102-archive-remarks" / "records.json"
    p102_lab = REPO / "experiments" / "0102-archive-remarks-semantics" / "labels.json"
    if p102_rec.exists() and p102_lab.exists():
        lab102 = {(r["source"], str(r["source_ref"])): r["context"]
                  for r in json.loads(p102_lab.read_text()) if r.get("witnessed")}
        for r in json.loads(p102_rec.read_text()):
            if r.get("slug") != "american-crow" or not r.get("witnessed"):
                continue
            ctx = lab102.get((r["source"], str(r["source_ref"])))
            if ctx == "flight_contact":
                am_coded[int(r["id"])] = ("flying", "0102_flight")
            elif ctx == "food_foraging":
                am_coded[int(r["id"])] = ("perched", "0102_food")
    p110_lab = REPO / "experiments" / "0110-which-contexts-are-readable-outside-the-archives" / "labels.json"
    if p110_lab.exists():
        for r in json.loads(p110_lab.read_text())["labels"]:
            ctx = r.get("context")
            rid = int(r["recording_id"])
            if rid in am_coded:
                continue
            if ctx == "flight_contact":
                am_coded[rid] = ("flying", "0110_flight")
            elif ctx == "food_foraging":
                am_coded[rid] = ("perched", "0110_food")

    placeholders = ",".join("?" for _ in SPECIES_SLUGS)
    rows = con.execute(
        f"""
        SELECT id, source, slug, call_type, core_type, raw, file_path,
               content_sha256, group_key, recordist, duration_seconds
        FROM recordings
        WHERE downloaded = 1 AND analyzed_at IS NOT NULL
          AND slug IN ({placeholders})
        ORDER BY id
        """,
        SPECIES_SLUGS,
    ).fetchall()
    con.close()

    seen_sha = set()
    by_sp_cls: dict[tuple[str, str], list[dict]] = defaultdict(list)

    for rid, src, slug, ct, core, raw, fpath, sha, gkey, rec_name, dur in rows:
        path = resolve_path(fpath)
        if path is None:
            continue
        if sha:
            if sha in seen_sha:
                continue
            seen_sha.add(sha)

        txt = f"{ct or ''} {core or ''}"
        if raw:
            try:
                j = json.loads(raw)
                for k in ("rmk", "remarks", "behaviors", "behavior", "notes", "description", "type", "comments", "tags"):
                    v = j.get(k)
                    if isinstance(v, str):
                        txt += " " + v
                    elif isinstance(v, list):
                        txt += " " + " ".join(str(x) for x in v)
            except Exception:
                pass

        label = None
        origin = None
        explicit_perched = False

        if not (BEG_RE.search(txt) or RAP_RE.search(txt)):
            is_f = bool(FLY_RE.search(txt)) or (core == "flight call")
            is_p = bool(PERCH_RE.search(txt))
            if is_f and not is_p:
                label = "flying"
                origin = "db_explicit_flight"
            elif is_p and not is_f:
                label = "perched"
                origin = "db_explicit_perched"
                explicit_perched = True

        # Supplement American Crow with 0102/0110 coded flight_contact & food_foraging (if not conflicting)
        if slug == "american-crow" and rid in am_coded:
            c_lab, c_orig = am_coded[rid]
            if label is None:
                label = c_lab
                origin = c_orig
            elif label != c_lab:
                continue  # conflicting text vs code -> drop cleanly

        if label is None:
            continue

        obs = (gkey or rec_name or f"rec:{rid}").strip().lower()
        by_sp_cls[(slug, label)].append({
            "id": int(rid),
            "key": f"db:{rid}",
            "slug": slug,
            "domain": "A_american_crow" if slug == "american-crow" else "B_other_corvus",
            "label": label,
            "origin": origin,
            "explicit_perched": explicit_perched,
            "observer": obs,
            "path": path,
        })

    # Apply deterministic observer caps and per-species caps so no single recordist dominates
    manifest = []
    for slug in SPECIES_SLUGS:
        cap_obs = 3 if slug == "american-crow" else 2
        max_fly = 120 if slug == "american-crow" else 60
        max_per = 120 if slug == "american-crow" else 80
        for label, max_n in [("flying", max_fly), ("perched", max_per)]:
            pool = by_sp_cls[(slug, label)]
            # Prioritize explicit perched first for American Crow, then deterministic id order
            pool.sort(key=lambda x: (not x["explicit_perched"], x["id"]))
            # Round-robin across observers so diverse recordists come first
            by_obs = defaultdict(list)
            for item in pool:
                by_obs[item["observer"]].append(item)
            picked = []
            for r_idx in range(cap_obs):
                for obs in sorted(by_obs):
                    if r_idx < len(by_obs[obs]):
                        picked.append(by_obs[obs][r_idx])
                        if len(picked) >= max_n:
                            break
                if len(picked) >= max_n:
                    break
            manifest.extend(picked)
    manifest.sort(key=lambda x: x["id"])
    return manifest


def _init_worker():
    global _ANALYZER, _DEVNULL, _COUNT_HEAD, _CALLTYPE_CLF, _CALLTYPE_CLASSES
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


def _process_one(item: dict) -> dict:
    from birdnetlib import Recording

    key = item["key"]
    path = item["path"]
    slug = item["slug"]

    fd, tmp_wav = tempfile.mkstemp(suffix=".wav", dir="/tmp")
    os.close(fd)
    try:
        subprocess_cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", path,
            "-ac", "1", "-ar", "48000",
            "-t", str(MAX_AUDIO_S),
            tmp_wav,
        ]
        import subprocess
        subprocess.check_call(subprocess_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        y48, sr48 = sf.read(tmp_wav, dtype="float32")
        if y48.ndim > 1:
            y48 = y48.mean(axis=1)
        dur = len(y48) / float(sr48)
        if dur < 1.5:
            return {"key": key, "ok": False, "error": "too short"}
        with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
            rec = Recording(_ANALYZER, tmp_wav, min_conf=0.05)
            rec.analyze()
            rec.extract_embeddings()
    except Exception as ex:
        return {"key": key, "ok": False, "error": str(ex)[:160]}
    finally:
        if os.path.exists(tmp_wav):
            try:
                os.unlink(tmp_wav)
            except OSError:
                pass

    segs = rec.embeddings or []
    if not segs:
        return {"key": key, "ok": False, "error": "no embeddings"}

    win_corvus = defaultdict(float)
    win_amecro = defaultdict(float)
    win_non_corvus = defaultdict(int)
    win_raptor = defaultdict(float)
    max_raptor = 0.0

    for det in rec.detections or []:
        win = (round(float(det["start_time"]), 2), round(float(det["end_time"]), 2))
        common = det.get("common_name", "")
        sci = det.get("scientific_name", "")
        conf = float(det["confidence"])
        if exp126._is_corvus(common, sci):
            win_corvus[win] = max(win_corvus[win], conf)
            if exp103._is_american_crow(common, sci):
                win_amecro[win] = max(win_amecro[win], conf)
        else:
            win_non_corvus[win] += 1
            if exp102._is_raptor(common, sci):
                win_raptor[win] = max(win_raptor[win], conf)
                max_raptor = max(max_raptor, conf)

    if max_raptor >= 0.10:
        return {"key": key, "ok": False, "error": "raptor detected"}

    y22 = librosa.resample(y48, orig_sr=sr48, target_sr=22050).astype(np.float32)
    sr22 = 22050

    pure_wins = []
    any_wins = []
    for s in segs:
        emb = np.asarray(s["embeddings"], dtype=np.float32)
        if not np.isfinite(emb).all():
            continue
        st_s, en_s = round(float(s["start_time"]), 2), round(float(s["end_time"]), 2)
        win = (st_s, en_s)
        cv_c = win_amecro.get(win, 0.0) if slug == "american-crow" else win_corvus.get(win, 0.0)
        if cv_c < 0.25:
            continue
        p_sev = float(_COUNT_HEAD.predict_proba(emb.reshape(1, -1))[0, 1]) if _COUNT_HEAD is not None else 0.5
        ct_probs = {}
        if _CALLTYPE_CLF is not None:
            pr = _CALLTYPE_CLF.predict_proba(emb.reshape(1, -1))[0]
            ct_probs = {c: round(float(v), 4) for c, v in zip(_CALLTYPE_CLASSES, pr)}
        crow_db, noise_db, snr_db = exp126._window_audio_stats(y22, sr22, st_s, en_s)
        wrec = {
            "start_s": st_s,
            "end_s": en_s,
            "conf": round(cv_c, 4),
            "pure": bool(win_non_corvus.get(win, 0) == 0),
            "p_several": round(p_sev, 4),
            "crow_rms_db": crow_db,
            "snr_db": snr_db,
            "call_type_probs": ct_probs,
            "emb": emb,
        }
        any_wins.append(wrec)
        if wrec["pure"]:
            pure_wins.append(wrec)

    use_wins = pure_wins if pure_wins else any_wins
    if not use_wins:
        return {"key": key, "ok": False, "error": "no corvus windows"}

    # Prefer single-bird windows (P_several < T_SINGLE); fallback to all pure windows
    sb_wins = [w for w in use_wins if w["p_several"] < T_SINGLE]
    caw_wins = sb_wins if sb_wins else use_wins
    spans = [(w["start_s"], w["end_s"]) for w in caw_wins]
    caws = exp103.segment_caws_in_windows(y22, sr22, spans, max_caws=40)
    if not caws:
        # Retry on all use_wins if sb_wins had no segmented caw
        caws = exp103.segment_caws_in_windows(y22, sr22, [(w["start_s"], w["end_s"]) for w in use_wins], max_caws=40)
    if not caws:
        return {"key": key, "ok": False, "error": "no segmented caws"}

    caw_44_list = []
    fwhm_list = []
    bout_in = []
    for c in caws:
        i0 = max(0, int(round(c["onset"] * sr22)))
        i1 = min(len(y22), int(round(c["offset"] * sr22)))
        feat = exp103.extract_caw_44d(y22[i0:i1], sr22)
        fwhm = compute_caw_fwhm(y22, sr22, c["onset"], c["offset"])
        caw_44_list.append(feat)
        fwhm_list.append(fwhm)
        bout_in.append({"onset": c["onset"], "offset": c["offset"], "dur": c["dur"], "prosody": feat[PROSODY_IDX].tolist()})

    caw_44_mean = np.mean(caw_44_list, axis=0).astype(np.float32)
    bout_28d = exp126._compute_bout_28d(bout_in)
    bn_mean = np.mean([w["emb"] for w in caw_wins], axis=0).astype(np.float32)

    # Isolated centered highest-SNR caw BirdNET embedding
    best_c = max(caws, key=lambda c: c["snr"])
    # Embed via exp126 helper using local _ANALYZER
    exp126._ANALYZER = _ANALYZER
    exp126._DEVNULL = _DEVNULL
    iso_emb = exp126._embed_isolated_caw(y48, sr48, best_c["onset"], best_c["offset"])

    caw_durs = [float(c["dur"]) for c in caws]
    p_flight_mean = float(np.mean([w["call_type_probs"].get("flight call", 0.0) for w in use_wins]))
    p_alarm_mean = float(np.mean([w["call_type_probs"].get("alarm call", 0.0) for w in use_wins]))
    p_beg_mean = float(np.mean([w["call_type_probs"].get("begging", 0.0) for w in use_wins]))

    return {
        "key": key,
        "ok": True,
        "id": item["id"],
        "slug": slug,
        "domain": item["domain"],
        "label": item["label"],
        "origin": item["origin"],
        "explicit_perched": item["explicit_perched"],
        "observer": item["observer"],
        "duration_s": round(dur, 2),
        "n_windows": len(use_wins),
        "n_pure_windows": len(pure_wins),
        "n_single_bird_windows": len(sb_wins),
        "used_single_bird": bool(sb_wins),
        "n_caws": len(caws),
        "caw_dur_mean_s": round(float(np.mean(caw_durs)), 4),
        "caw_dur_med_s": round(float(np.median(caw_durs)), 4),
        "caw_fwhm_mean_s": round(float(np.mean(fwhm_list)), 4),
        "caw_fwhm_med_s": round(float(np.median(fwhm_list)), 4),
        "p_several_mean": round(float(np.mean([w["p_several"] for w in caw_wins])), 4),
        "snr_db_mean": round(float(np.mean([w["snr_db"] for w in caw_wins])), 2),
        "crow_rms_db_mean": round(float(np.mean([w["crow_rms_db"] for w in caw_wins])), 2),
        "p_flight_call": round(p_flight_mean, 4),
        "p_alarm_call": round(p_alarm_mean, 4),
        "p_begging": round(p_beg_mean, 4),
        "has_iso_caw_emb": bool(iso_emb is not None),
        "_caw_44d": caw_44_mean,
        "_bout_28d": bout_28d,
        "_bn_mean": bn_mean,
        "_iso_emb": iso_emb if iso_emb is not None else np.zeros(1024, dtype=np.float32),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=20)
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    run = Run("0128 — archive flying vs perched extraction", stages=["manifest", "extract", "save"])

    with run.stage("manifest") as st:
        manifest = build_archive_manifest()
        (OUT_DIR / "archive_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        st.update(len(manifest), total=len(manifest), extra="selected across 7 species")
        print(f"Selected {len(manifest)} archive recordings across 7 Corvus species")
        by_sc = Counter((m["slug"], m["label"]) for m in manifest)
        for sp in SPECIES_SLUGS:
            print(f"  {sp:18s}: flying={by_sc[(sp,'flying')]:3d}, perched={by_sc[(sp,'perched')]:3d}")

    records = []
    errs = Counter()
    npz_data = {}

    with run.stage("extract") as st:
        st.update(0, total=len(manifest), extra="starting")
        done = 0
        ok = 0
        with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker) as ex:
            futs = [ex.submit(_process_one, m) for m in manifest]
            for fut in as_completed(futs):
                r = fut.result()
                done += 1
                if r.get("ok"):
                    ok += 1
                    k = r["key"]
                    npz_data[f"{k}:caw_44d"] = r.pop("_caw_44d")
                    npz_data[f"{k}:bout_28d"] = r.pop("_bout_28d")
                    npz_data[f"{k}:bn_mean"] = r.pop("_bn_mean")
                    npz_data[f"{k}:iso_emb"] = r.pop("_iso_emb")
                    records.append(r)
                else:
                    errs[r.get("error", "err")] += 1
                if done % 25 == 0 or done == len(manifest):
                    st.update(done, total=len(manifest), extra=f"{ok} ok")

    records.sort(key=lambda x: x["id"])
    with run.stage("save") as st:
        (OUT_DIR / "archive_records.json").write_text(json.dumps(records, indent=2) + "\n")
        np.savez_compressed(OUT_DIR / "archive_features.npz", **npz_data)
        summary = {
            "total_queued": len(manifest),
            "ok": len(records),
            "errors": dict(errs),
            "by_species_label": {f"{sp}:{lb}": sum(1 for r in records if r["slug"] == sp and r["label"] == lb)
                                 for sp in SPECIES_SLUGS for lb in ("flying", "perched")},
        }
        (OUT_DIR / "archive_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        st.update(1, total=1, extra=f"{len(records)} saved")
        print(json.dumps(summary, indent=2))
    run.note(f"Extracted {len(records)}/{len(manifest)} archive recordings across 7 Corvus species")


if __name__ == "__main__":
    main()
