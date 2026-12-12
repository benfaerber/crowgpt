"""Experiment 0122 step 1 (CPU): full-species BirdNET masking, per-window embeddings,
0109 crowd-count scores, 0105 calling-intensity metrics, and 0103 caw features.

Reads data/experiments/0122-confirmatory-posture/manifest.json (opaque keys + local
audio paths) and writes records.json + features.npz back under data/.

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0122-confirmatory-posture-and-transitions/extract.py
"""

from __future__ import annotations

import contextlib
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

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_0122")
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0122-confirmatory-posture"
COUNT_HEAD_PATH = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"
MAX_AUDIO_S = 180.0

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(REPO / "experiments" / "0102-archive-remarks-semantics"))
sys.path.insert(0, str(REPO / "experiments" / "0103-caw-level-and-posture-controls"))
from crowgpt.progress import Run  # noqa: E402
import run as exp102  # noqa: E402
import extract_caws as exp103  # noqa: E402

CORVUS_COMMONS = {
    "american crow",
    "northwestern crow",
    "carrion crow",
    "hooded crow",
    "rook",
    "eurasian jackdaw",
    "fish crow",
    "common raven",
    "large-billed crow",
    "house crow",
    "chihuahuan raven",
    "australian raven",
    "little raven",
    "pied crow",
    "palm crow",
    "torresian crow",
    "forest raven",
    "brown-necked raven",
    "fan-tailed raven",
    "tamaulipas crow",
    "sinaloa crow",
    "mexican crow",
}

_ANALYZER = None
_DEVNULL = None
_COUNT_HEAD = None
_INTENSITY_CLS = None


def _is_corvus(common: str, sci: str) -> bool:
    c = (common or "").strip().lower()
    s = (sci or "").strip().lower()
    return c in CORVUS_COMMONS or s.startswith("corvus ")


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


class ClipExtractor:
    """One clip in: full-species BirdNET windows, per-window embeddings, 0109 crowd scores,
    0105 calling intensity, and 0103 caw features out."""

    def __init__(self, key: str, audio_path: str):
        self.key = key
        self.audio_path = audio_path

    def run(self) -> dict:
        from birdnetlib import Recording

        # Load audio trimmed to MAX_AUDIO_S to avoid BirdNET choking on very long clips
        try:
            y, sr = librosa.load(self.audio_path, sr=22050, mono=True, duration=MAX_AUDIO_S)
        except Exception as ex:  # noqa: BLE001
            return {"key": self.key, "ok": False, "error": f"load failed: {ex}"[:200]}
        duration_s = round(len(y) / sr, 2)
        if duration_s < 3.0:
            return {"key": self.key, "ok": False, "error": "too short"}

        # Run BirdNET on a temp trimmed wav if longer than MAX_AUDIO_S, else directly
        tmp_wav = None
        scan_path = self.audio_path
        try:
            full_dur = librosa.get_duration(path=self.audio_path)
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
            return {"key": self.key, "ok": False, "error": str(ex)[:200]}
        finally:
            if tmp_wav and os.path.exists(tmp_wav):
                try:
                    os.unlink(tmp_wav)
                except OSError:
                    pass

        segs = rec.embeddings or []
        if not segs:
            return {"key": self.key, "ok": False, "error": "no embeddings"}

        win_amecro = defaultdict(float)
        win_corvus = defaultdict(float)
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
                    max_raptor = max(max_raptor, conf)
                    raptors.add(common)

        # Compute 0105 calling intensity over the same audio
        try:
            intensity = _INTENSITY_CLS(Path(self.audio_path))
        except Exception:
            intensity = None

        pure_am_w, pure_am_e = [], []
        pure_cv_w, pure_cv_e = [], []
        all_cv_e = []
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
            is_pure_am = (am_c >= 0.25) and (win_non_amecro.get(win, 0) == 0)
            is_pure_cv = (cv_c >= 0.25) and (win_non_corvus.get(win, 0) == 0)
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
                win_meta.append(
                    {
                        "start_s": st_s,
                        "end_s": en_s,
                        "is_pure_amecro": is_pure_am,
                        "is_pure_corvus": True,
                        "amecro_conf": round(am_c, 4),
                        "corvus_conf": round(cv_c, 4),
                        "caw_rate": caw_r,
                        "duty_cycle": duty_w,
                    }
                )
                win_embs.append(emb)

        # Score 0109 crowd-count head on every pure-Corvus window
        p_several_list = []
        if win_embs and _COUNT_HEAD is not None:
            mat = np.stack(win_embs)
            probs = _COUNT_HEAD.predict_proba(mat)[:, 1].astype(float)
            for wm, p in zip(win_meta, probs):
                wm["p_several"] = round(float(p), 4)
                p_several_list.append(float(p))

        prosody = (
            exp102.extract_prosody(y, sr, pure_cv_w)
            if pure_cv_w
            else np.zeros(len(exp102.PROSODY_NAMES), dtype=np.float32)
        )
        caws = exp103.segment_caws_in_windows(y, sr, pure_cv_w, max_caws=30)
        caw_feats = [
            exp103.extract_caw_44d(
                y[max(0, int(round(c["onset"] * sr))) : min(len(y), int(round(c["offset"] * sr)))],
                sr,
            )
            for c in caws
        ]

        return {
            "key": self.key,
            "ok": True,
            "duration_s": duration_s,
            "n_segs": len(segs),
            "n_corvus_w": len(all_cv_e),
            "n_pure_amecro_w": len(pure_am_w),
            "n_pure_corvus_w": len(pure_cv_w),
            "pure_amecro_frac": round(len(pure_am_w) / max(len(segs), 1), 4),
            "pure_corvus_frac": round(len(pure_cv_w) / max(len(segs), 1), 4),
            "duty_cycle": round(float(prosody[5]), 4),
            "p_several_mean": round(float(np.mean(p_several_list)), 4) if p_several_list else None,
            "p_several_median": round(float(np.median(p_several_list)), 4) if p_several_list else None,
            "max_raptor_conf": round(max_raptor, 4),
            "raptor_species": sorted(raptors),
            "corvus_species": dict(corvus_species.most_common(6)),
            "bystander_species": dict(bystanders.most_common(8)),
            "n_caws": len(caws),
            "windows": win_meta,
            "emb_pure_amecro_mean": np.mean(np.stack(pure_am_e), axis=0).astype(np.float32) if pure_am_e else None,
            "emb_pure_corvus_mean": np.mean(np.stack(pure_cv_e), axis=0).astype(np.float32) if pure_cv_e else None,
            "emb_all_corvus_mean": np.mean(np.stack(all_cv_e), axis=0).astype(np.float32) if all_cv_e else None,
            "win_embs": np.stack(win_embs).astype(np.float32) if win_embs else np.zeros((0, 1024), dtype=np.float32),
            "caw_feats": np.stack(caw_feats).astype(np.float32) if caw_feats else np.zeros((0, 44), dtype=np.float32),
        }


def _process(task: tuple[str, str]) -> dict:
    return ClipExtractor(*task).run()


def write_store(out_dir: Path, results: list[dict]) -> None:
    results = sorted((r for r in results if r.get("ok")), key=lambda r: r["key"])
    zero = np.zeros(1024, dtype=np.float32)
    records = []
    win_embs_all, win_rec_idx = [], []
    caw_x, caw_rec = [], []
    drop_keys = {"emb_pure_amecro_mean", "emb_pure_corvus_mean", "emb_all_corvus_mean", "win_embs", "caw_feats", "ok"}
    for i, r in enumerate(results):
        records.append({k: v for k, v in r.items() if k not in drop_keys})
        if len(r["win_embs"]):
            win_embs_all.append(r["win_embs"])
            win_rec_idx.extend([i] * len(r["win_embs"]))
        if len(r["caw_feats"]):
            caw_x.append(r["caw_feats"])
            caw_rec.extend([i] * len(r["caw_feats"]))

    (out_dir / "records.json").write_text(json.dumps(records, indent=1))
    np.savez_compressed(
        out_dir / "features.npz",
        keys=np.array([r["key"] for r in results]),
        emb_pure_amecro_mean=np.stack(
            [r["emb_pure_amecro_mean"] if r["emb_pure_amecro_mean"] is not None else zero for r in results]
        ),
        emb_pure_corvus_mean=np.stack(
            [r["emb_pure_corvus_mean"] if r["emb_pure_corvus_mean"] is not None else zero for r in results]
        ),
        emb_all_corvus_mean=np.stack(
            [r["emb_all_corvus_mean"] if r["emb_all_corvus_mean"] is not None else zero for r in results]
        ),
        has_pure_amecro=np.array([r["emb_pure_amecro_mean"] is not None for r in results]),
        has_pure_corvus=np.array([r["emb_pure_corvus_mean"] is not None for r in results]),
        win_embs=np.concatenate(win_embs_all, axis=0) if win_embs_all else np.zeros((0, 1024), dtype=np.float32),
        win_rec=np.array(win_rec_idx, dtype=np.int32),
        caw_x=np.concatenate(caw_x, axis=0) if caw_x else np.zeros((0, 44), dtype=np.float32),
        caw_rec=np.array(caw_rec, dtype=np.int32),
    )


def main():
    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    tasks = [(m["key"], m["audio"]) for m in manifest if Path(m["audio"]).exists()]
    run = Run("0122 confirmatory posture full-species BirdNET extraction", ["extract"])
    results, failed = [], 0
    with run.stage("extract") as st, ProcessPoolExecutor(max_workers=10, initializer=_init_worker) as ex:
        futs = [ex.submit(_process, t) for t in tasks]
        for k, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            results.append(r)
            failed += not r.get("ok")
            if k % 5 == 0 or k == len(tasks):
                st.update(k, len(tasks), extra=f"failed={failed}")
    write_store(OUT_DIR, results)
    usable_cv = sum(1 for r in results if r.get("ok") and r["n_pure_corvus_w"] >= 1)
    usable_am = sum(1 for r in results if r.get("ok") and r["n_pure_amecro_w"] >= 1)
    strict_cv = sum(
        1 for r in results if r.get("ok") and r["n_pure_corvus_w"] >= 1 and r["max_raptor_conf"] < 0.05
    )
    msg = (
        f"{len(results) - failed}/{len(tasks)} extracted; "
        f"pure_corvus={usable_cv} (strict={strict_cv}), pure_amecro={usable_am}"
    )
    run.note(msg)
    print(msg)


if __name__ == "__main__":
    main()
