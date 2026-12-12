"""Experiment 0123 step 1 (CPU): build opaque manifest, run full-species BirdNET
masking (up to 300 s), cache per-window pure-Corvus AND crow-free background
embeddings, 0109 crowd-count scores, 0105 calling intensity, and 0103 caw features.

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0123-fixed-cam-posture-and-transitions/extract.py \
        --source-dir <path-to-raptor-cams-pull>
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import sys
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib import util
from pathlib import Path

import joblib
import librosa
import numpy as np

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_0123")
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0123-fixed-cam-posture"
COUNT_HEAD_PATH = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"
MAX_AUDIO_S = 300.0
MUSIC_CUT = 0.10

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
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

_ANALYZER = None
_DEVNULL = None
_COUNT_HEAD = None
_INTENSITY_CLS = None


def _opaque(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:10]


def _is_corvus(common: str, sci: str) -> bool:
    c = (common or "").strip().lower()
    s = (sci or "").strip().lower()
    return c in CORVUS_COMMONS or s.startswith("corvus ")


def build_manifest(source_dir: Path) -> list[dict]:
    """Build opaque manifest from corpus-tooling batch directory, blind to audio."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clips = [json.loads(l) for l in (source_dir / "clips.jsonl").read_text().splitlines() if l.strip()]
    cands = {
        c["id"]: c
        for c in (json.loads(l) for l in (source_dir / "candidates.jsonl").read_text().splitlines() if l.strip())
    }
    music = {
        m["id"]: float(m.get("fraction", 1.0))
        for m in (json.loads(l) for l in (source_dir / "music.jsonl").read_text().splitlines() if l.strip())
    }

    m04 = json.loads((DATA_DIR / "experiments" / "0104-perched-posture" / "manifest.json").read_text())
    ids04 = {m.get("id") for m in m04 if m.get("id")}
    ch04_names = {(m.get("channel") or "").strip().lower() for m in m04 if m.get("channel")}

    manifest = []
    for c in clips:
        cid = c["id"]
        if c.get("status") != "held":
            continue
        if cid in ids04:
            continue
        mf = music.get(cid, 1.0)
        if mf > MUSIC_CUT:
            continue
        cand = cands.get(cid, {})
        ch_id = (c.get("channel_id") or cand.get("channel_id") or "").strip()
        ch_name = (cand.get("channel") or ch_id or cid).strip()
        ch_overlap = ch_name.lower() in ch04_names
        manifest.append({
            "key": _opaque(f"0123:{cid}"),
            "channel": _opaque(f"ch:{ch_id or ch_name.lower()}"),
            "channel_overlap_0104": bool(ch_overlap),
            "predator_hint": c.get("predator") or cand.get("predator") or "",
            "posture_hint": c.get("posture_hint") or cand.get("posture_hint") or "",
            "duration_s": float(c.get("duration_s") or cand.get("duration_s") or 0.0),
            "music_fraction": round(mf, 4),
            "title": (cand.get("title") or "").strip(),
            "description": (cand.get("description") or "")[:600].strip(),
            "audio": str(c["audio"]),
            "video": str(c["video"]),
        })
    manifest.sort(key=lambda x: x["key"])
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def _init_worker():
    global _ANALYZER, _DEVNULL, _COUNT_HEAD, _INTENSITY_CLS
    _DEVNULL = open(os.devnull, "w")
    from birdnetlib.analyzer import Analyzer

    with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
        _ANALYZER = Analyzer()
    if COUNT_HEAD_PATH.exists():
        _COUNT_HEAD = joblib.load(COUNT_HEAD_PATH)
    spec = util.spec_from_file_location(
        "exp105",
        REPO / "experiments" / "0105-does-calling-change-when-the-recordist-says-so" / "run.py",
    )
    mod = util.module_from_spec(spec)
    sys.modules["exp105"] = mod
    spec.loader.exec_module(mod)
    _INTENSITY_CLS = mod.CallingIntensity


def _extract_one(task: tuple[str, str]) -> dict:
    key, audio_path = task
    from birdnetlib import Recording

    try:
        y, sr = librosa.load(audio_path, sr=22050, mono=True, duration=MAX_AUDIO_S)
    except Exception as ex:  # noqa: BLE001
        return {"key": key, "ok": False, "error": f"load failed: {ex}"[:200]}
    duration_s = round(len(y) / sr, 2)
    if duration_s < 3.0:
        return {"key": key, "ok": False, "error": "too short"}

    tmp_wav = None
    scan_path = audio_path
    try:
        full_dur = librosa.get_duration(path=audio_path)
        if full_dur > MAX_AUDIO_S + 3.0:
            import soundfile as sf
            import tempfile

            fd, tmp_wav = tempfile.mkstemp(suffix=".wav", dir="/tmp")
            os.close(fd)
            sf.write(tmp_wav, y, sr)
            scan_path = tmp_wav
    except Exception:
        pass

    try:
        with contextlib.redirect_stdout(_DEVNULL), contextlib.redirect_stderr(_DEVNULL):
            rec = Recording(_ANALYZER, scan_path, min_conf=0.05)
            rec.analyze()
            rec.extract_embeddings()
    except Exception as ex:  # noqa: BLE001
        return {"key": key, "ok": False, "error": str(ex)[:200]}
    finally:
        if tmp_wav and os.path.exists(tmp_wav):
            try:
                os.unlink(tmp_wav)
            except OSError:
                pass

    segs = rec.embeddings or []
    if not segs:
        return {"key": key, "ok": False, "error": "no embeddings"}

    win_amecro = defaultdict(float)
    win_corvus = defaultdict(float)
    win_raptor = defaultdict(float)
    win_non_amecro = defaultdict(int)
    win_non_corvus = defaultdict(int)
    corvus_species = Counter()
    bystanders = Counter()
    raptors = set()
    max_raptor = 0.0

    for det in rec.detections or []:
        win = (round(float(det["start_time"]), 2), round(float(det["end_time"]), 2))
        common, sci = det.get("common_name", ""), det.get("scientific_name", "")
        conf = float(det["confidence"])
        is_am = exp103._is_american_crow(common, sci)
        is_cv = _is_corvus(common, sci)
        if is_am:
            win_amecro[win] = max(win_amecro[win], conf)
        else:
            win_non_amecro[win] += 1
        if is_cv:
            win_corvus[win] = max(win_corvus[win], conf)
            if conf >= 0.25:
                corvus_species[common] += 1
        else:
            win_non_corvus[win] += 1
            bystanders[common] += 1
            if exp102._is_raptor(common, sci):
                win_raptor[win] = max(win_raptor[win], conf)
                max_raptor = max(max_raptor, conf)
                raptors.add(common)

    try:
        intensity = _INTENSITY_CLS(Path(audio_path))
    except Exception:
        intensity = None

    pure_am_w, pure_am_e = [], []
    pure_cv_w, pure_cv_e = [], []
    all_cv_e = []
    bg_w, bg_e = [], []
    sil_bg_e = []
    win_meta = []
    win_embs = []

    for s in segs:
        emb = np.asarray(s["embeddings"], dtype=np.float32)
        if not np.isfinite(emb).all():
            continue
        st_s = round(float(s["start_time"]), 2)
        en_s = round(float(s["end_time"]), 2)
        win = (st_s, en_s)
        am_c = win_amecro.get(win, 0.0)
        cv_c = win_corvus.get(win, 0.0)
        rap_c = win_raptor.get(win, 0.0)
        non_cv_cnt = win_non_corvus.get(win, 0)

        is_pure_am = (am_c >= 0.25) and (win_non_amecro.get(win, 0) == 0)
        is_pure_cv = (cv_c >= 0.25) and (non_cv_cnt == 0)
        is_bg = (cv_c < 0.05) and (rap_c < 0.05)
        is_sil_bg = is_bg and (non_cv_cnt == 0)

        if cv_c >= 0.25:
            all_cv_e.append(emb)
        if is_pure_am:
            pure_am_w.append(win)
            pure_am_e.append(emb)
        if is_pure_cv:
            pure_cv_w.append(win)
            pure_cv_e.append(emb)
            caw_r = round(intensity.caw_rate(st_s, en_s), 4) if intensity is not None else 0.0
            duty_w = round(intensity.duty_cycle(st_s, en_s), 4) if intensity is not None else 0.0
            win_meta.append({
                "start_s": st_s,
                "end_s": en_s,
                "is_pure_amecro": is_pure_am,
                "is_pure_corvus": True,
                "amecro_conf": round(am_c, 4),
                "corvus_conf": round(cv_c, 4),
                "caw_rate": caw_r,
                "duty_cycle": duty_w,
            })
            win_embs.append(emb)
        if is_bg:
            bg_w.append(win)
            bg_e.append(emb)
        if is_sil_bg:
            sil_bg_e.append(emb)

    p_several_list = []
    if win_embs and _COUNT_HEAD is not None:
        mat = np.stack(win_embs)
        probs = _COUNT_HEAD.predict_proba(mat)[:, 1].astype(float)
        for wm, p in zip(win_meta, probs):
            wm["p_several"] = round(float(p), 4)
            p_several_list.append(float(p))

    caws = exp103.segment_caws_in_windows(y, sr, pure_cv_w, max_caws=40) if pure_cv_w else []
    caw_feats = [
        exp103.extract_caw_44d(
            y[max(0, int(round(c["onset"] * sr))) : min(len(y), int(round(c["offset"] * sr)))],
            sr,
        )
        for c in caws
    ]

    zero1024 = np.zeros(1024, dtype=np.float32)
    return {
        "key": key,
        "ok": True,
        "duration_s": duration_s,
        "n_segs": len(segs),
        "n_corvus_w": len(all_cv_e),
        "n_pure_amecro_w": len(pure_am_w),
        "n_pure_corvus_w": len(pure_cv_w),
        "n_bg_w": len(bg_w),
        "n_sil_bg_w": len(sil_bg_e),
        "pure_corvus_frac": round(len(pure_cv_w) / max(len(segs), 1), 4),
        "duty_cycle": round(float(intensity.duty_cycle(0.0, duration_s)), 4) if intensity is not None else 0.0,
        "mean_p_several": round(float(np.mean(p_several_list)), 4) if p_several_list else None,
        "max_raptor_conf": round(max_raptor, 4),
        "raptor_species": sorted(raptors),
        "corvus_species": dict(corvus_species),
        "bystander_species": dict(bystanders.most_common(10)),
        "n_caws": len(caw_feats),
        "windows": win_meta,
        "bg_windows": [{"start_s": a, "end_s": b} for a, b in bg_w],
        "emb_pure_corvus_mean": np.mean(pure_cv_e, axis=0).astype(np.float32) if pure_cv_e else zero1024,
        "emb_pure_amecro_mean": np.mean(pure_am_e, axis=0).astype(np.float32) if pure_am_e else zero1024,
        "emb_bg_mean": np.mean(bg_e, axis=0).astype(np.float32) if bg_e else zero1024,
        "emb_sil_bg_mean": np.mean(sil_bg_e, axis=0).astype(np.float32) if sil_bg_e else zero1024,
        "win_embs": np.stack(win_embs).astype(np.float16) if win_embs else np.zeros((0, 1024), dtype=np.float16),
        "caw_feats": np.stack(caw_feats).astype(np.float32) if caw_feats else np.zeros((0, 44), dtype=np.float32),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    run = Run("0123 fixed-cam BirdNET extraction", ["manifest", "extract", "save"])
    with run.stage("manifest") as st:
        manifest = build_manifest(args.source_dir)
        st.update(len(manifest), len(manifest))

    tasks = [(m["key"], m["audio"]) for m in manifest]
    results = {}
    with run.stage("extract") as st:
        st.update(0, len(tasks))
        with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker) as pool:
            futs = {pool.submit(_extract_one, t): t[0] for t in tasks}
            done = 0
            for fut in as_completed(futs):
                res = fut.result()
                results[res["key"]] = res
                done += 1
                st.update(done, len(tasks))

    with run.stage("save") as st:
        keys = [m["key"] for m in manifest]
        records_out = []
        emb_cv, emb_am, emb_bg, emb_sil = [], [], [], []
        has_cv, has_am, has_bg, has_sil = [], [], [], []
        all_win_embs, win_offsets = [], [0]
        all_caw_x, all_caw_rec = [], []

        for idx, k in enumerate(keys):
            r = results[k]
            if not r.get("ok"):
                records_out.append({"key": k, "ok": False, "error": r.get("error", "unknown")})
                z = np.zeros(1024, dtype=np.float32)
                emb_cv.append(z); emb_am.append(z); emb_bg.append(z); emb_sil.append(z)
                has_cv.append(False); has_am.append(False); has_bg.append(False); has_sil.append(False)
                win_offsets.append(win_offsets[-1])
                continue
            ecv = r.pop("emb_pure_corvus_mean")
            eam = r.pop("emb_pure_amecro_mean")
            ebg = r.pop("emb_bg_mean")
            esil = r.pop("emb_sil_bg_mean")
            wembs = r.pop("win_embs")
            cfeats = r.pop("caw_feats")

            emb_cv.append(ecv); emb_am.append(eam); emb_bg.append(ebg); emb_sil.append(esil)
            has_cv.append(r["n_pure_corvus_w"] > 0)
            has_am.append(r["n_pure_amecro_w"] > 0)
            has_bg.append(r["n_bg_w"] > 0)
            has_sil.append(r["n_sil_bg_w"] > 0)
            if len(wembs):
                all_win_embs.append(wembs)
            win_offsets.append(win_offsets[-1] + len(wembs))
            if len(cfeats):
                all_caw_x.append(cfeats)
                all_caw_rec.append(np.full(len(cfeats), idx, dtype=np.int32))
            records_out.append(r)

        (OUT_DIR / "records.json").write_text(json.dumps(records_out, indent=2) + "\n")
        np.savez_compressed(
            OUT_DIR / "features.npz",
            keys=np.array(keys),
            emb_pure_corvus_mean=np.stack(emb_cv),
            emb_pure_amecro_mean=np.stack(emb_am),
            emb_bg_mean=np.stack(emb_bg),
            emb_sil_bg_mean=np.stack(emb_sil),
            has_pure_corvus=np.array(has_cv, dtype=bool),
            has_pure_amecro=np.array(has_am, dtype=bool),
            has_bg=np.array(has_bg, dtype=bool),
            has_sil_bg=np.array(has_sil, dtype=bool),
            win_embs=np.vstack(all_win_embs) if all_win_embs else np.zeros((0, 1024), dtype=np.float16),
            win_offsets=np.array(win_offsets, dtype=np.int32),
            caw_x=np.vstack(all_caw_x) if all_caw_x else np.zeros((0, 44), dtype=np.float32),
            caw_rec=np.concatenate(all_caw_rec) if all_caw_rec else np.zeros(0, dtype=np.int32),
        )
        st.update(1, 1)

    n_ok = sum(1 for r in records_out if r.get("ok"))
    n_usable = sum(1 for r in records_out if r.get("ok") and r.get("n_pure_corvus_w", 0) > 0)
    n_strict = sum(
        1 for r in records_out
        if r.get("ok") and r.get("n_pure_corvus_w", 0) > 0 and r.get("max_raptor_conf", 1.0) < 0.05
    )
    n_am = sum(1 for r in records_out if r.get("ok") and r.get("n_pure_amecro_w", 0) > 0)
    n_bg = sum(1 for r in records_out if r.get("ok") and r.get("n_pure_corvus_w", 0) > 0 and r.get("n_bg_w", 0) > 0)
    run.note(f"manifest={len(manifest)} ok={n_ok} usable_corvus={n_usable} pure_amecro={n_am} strict={n_strict} with_bg={n_bg}")
    print(f"DONE: manifest={len(manifest)} ok={n_ok} usable_corvus={n_usable} pure_amecro={n_am} strict={n_strict} with_bg={n_bg}")


if __name__ == "__main__":
    main()
