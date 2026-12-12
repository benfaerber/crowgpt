"""Experiment 0122 S4 (GPU/Perch 2.0): extract Perch 2.0 (1536-d) embeddings over all
pure-Corvus windows of the 56 clean visually confirmed clips, then evaluate Primary 1,
Primary 2, and S3 on Perch 2.0 (independent of BirdNET).

    pipelines/representation/perch/.venv/bin/python \
        experiments/0122-confirmatory-posture-and-transitions/eval_perch.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import warnings
from collections import defaultdict
from importlib import util
from pathlib import Path

os.environ.setdefault("TF_FORCE_GPU_ALLOW_GROWTH", "true")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import librosa  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import mannwhitneyu  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder, StandardScaler  # noqa: E402

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA_DIR / "experiments" / "0122-confirmatory-posture"
PERCH_OUT = CACHE / "perch.npz"
EXP112 = REPO / "experiments" / "0112-does-crowgpt-hear-what-birdnet-misses"
EXP116 = REPO / "experiments" / "0116-sibling-checklist-posture-recovery"

os.environ.setdefault("KAGGLEHUB_CACHE", str(DATA_DIR / "models"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(EXP112))
from crowgpt.progress import Run  # noqa: E402
import sets as sets112  # noqa: E402

SR = 32000
WINDOW = 5 * SR
BATCH = 32


def load_module(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


e122 = load_module("e122_perch", HERE / "eval.py")
exp112_eval = load_module("e112_perch", EXP112 / "evaluate.py")


def extract_perch_0122(cs: e122.ClipSet0122) -> dict[str, np.ndarray]:
    """Return key -> (n_pure_corvus_w, 1536) array for all clean eligible clips."""
    manifest = {m["key"]: m for m in json.loads((CACHE / "manifest.json").read_text())}
    clean_clips = [c for c in cs.clips if c.eligible_corvus]

    done: dict[str, np.ndarray] = {}
    if PERCH_OUT.exists():
        npz = np.load(PERCH_OUT)
        for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
            done[sid] = emb.astype(np.float32)

    todo = []
    for c in clean_clips:
        path = manifest[c.key]["audio"]
        for wi, w in enumerate(c.record.get("windows") or []):
            sid = f"{c.key}:{wi}"
            if sid not in done:
                todo.append((c.key, wi, path, float(w["start_s"]), float(w["end_s"])))

    if todo:
        from perch_hoplite.zoo import model_configs

        run = Run("0122 S4 Perch 2.0 embedding extraction", ["embed"])
        model = model_configs.load_model_by_name("perch_v2")
        by_file = defaultdict(list)
        for item in todo:
            by_file[item[2]].append(item)

        finished = 0
        with run.stage("embed") as st:
            st.update(0, len(todo))
            for path, items in by_file.items():
                y, _ = librosa.load(path, sr=SR, mono=True, duration=185.0)
                for i in range(0, len(items), BATCH):
                    chunk = items[i : i + BATCH]
                    batch = np.zeros((BATCH, WINDOW), dtype=np.float32)
                    for j, (_, _, _, st_s, en_s) in enumerate(chunk):
                        centre = int(((st_s + en_s) / 2.0) * SR)
                        lo = centre - WINDOW // 2
                        src_lo, src_hi = max(0, lo), min(len(y), lo + WINDOW)
                        if src_hi > src_lo:
                            batch[j, src_lo - lo : src_hi - lo] = y[src_lo:src_hi]
                    embs = np.asarray(model.batch_embed(batch).embeddings, dtype=np.float32).reshape(BATCH, -1)
                    for (k, wi, _, _, _), emb in zip(chunk, embs):
                        if np.isfinite(emb).all():
                            done[f"{k}:{wi}"] = emb.astype(np.float32)
                    finished += len(chunk)
                st.update(finished, len(todo))
        np.savez_compressed(
            PERCH_OUT,
            ids=np.array(list(done.keys())),
            embeddings=np.stack([v.astype(np.float16) for v in done.values()]),
        )

    by_key: dict[str, np.ndarray] = {}
    for c in clean_clips:
        wins = c.record.get("windows") or []
        vecs = [done[f"{c.key}:{wi}"] for wi in range(len(wins)) if f"{c.key}:{wi}" in done]
        if vecs:
            by_key[c.key] = np.stack(vecs).astype(np.float32)
    return by_key


def main():
    cs = e122.ClipSet0122()
    perch_win = extract_perch_0122(cs)
    perch_mean = {k: np.mean(v, axis=0) for k, v in perch_win.items()}
    perch_am_mean = {}
    for c in cs.clips:
        if c.key not in perch_win:
            continue
        wins = c.record.get("windows") or []
        am_idx = [i for i, w in enumerate(wins) if w.get("is_pure_amecro") and i < len(perch_win[c.key])]
        if am_idx:
            perch_am_mean[c.key] = np.mean(perch_win[c.key][am_idx], axis=0)

    reps = exp112_eval.Representations()
    cs04 = e122.exp104.ClipSet()

    def v04_perch(clips):
        out = []
        for c in clips:
            vk = f"v{c.key}"
            if sets112.WindowTable.exists(vk):
                vt = sets112.WindowTable(vk)
                vec = reps.window_mean("perch", vt, vt.pure())
                if vec is not None:
                    out.append((c, vec))
        return out

    # 1. Frozen 0104 Perch 2.0 hawk posture probe
    hp04 = v04_perch(cs04.cap_per_channel(cs04.cell("hawk", "perched", strict=False)))
    hf04 = v04_perch(cs04.cap_per_channel(cs04.cell("hawk", "flying", strict=False)))
    clf_post = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced", max_iter=2000),
    ).fit(np.stack([v for _, v in hp04 + hf04]), np.array([1] * len(hp04) + [0] * len(hf04)))

    def score_zs(clf, pos_clips, neg_clips, vec_map):
        p = [vec_map[c.key] for c in pos_clips if c.key in vec_map]
        n = [vec_map[c.key] for c in neg_clips if c.key in vec_map]
        if len(p) < 3 or len(n) < 3:
            return {"n_pos": len(p), "n_neg": len(n), "auc": None}
        sp = clf.predict_proba(np.stack(p))[:, 1]
        sn = clf.predict_proba(np.stack(n))[:, 1]
        y = np.array([1] * len(p) + [0] * len(n))
        sc = np.concatenate([sp, sn])
        return {
            "n_pos": len(p),
            "n_neg": len(n),
            "auc": round(float(roc_auc_score(y, sc)), 4),
            "ci_95": e122.bootstrap_auc_ci(y, sc),
            "mw_p": round(float(mannwhitneyu(sp, sn, alternative="two-sided")[1]), 6),
        }

    hp22 = cs.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=False)
    hf22 = cs.select("hawk", "flying", disjoint_0104=True, amecro_only=False, strict=False)
    hstat22 = [c for c in cs.clips if c.eligible_corvus and not c.channel_overlap_0104 and c.predator_group == "hawk" and c.state in ("perched", "on_ground")]
    hp22_st = cs.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=True)
    hf22_st = cs.select("hawk", "flying", disjoint_0104=True, amecro_only=False, strict=True)

    # 2. Frozen 0104 Perch 2.0 perched eagle vs hawk probe
    ep04 = v04_perch(cs04.cap_per_channel(cs04.cell("eagle", "perched", strict=False)))
    clf_eh = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced", max_iter=2000),
    ).fit(np.stack([v for _, v in ep04 + hp04]), np.array([1] * len(ep04) + [0] * len(hp04)))
    ep22 = cs.select("eagle", "perched", disjoint_0104=True, amecro_only=False, strict=False)

    # 3. 3-domain pooled strict perched owl vs hawk in Perch 2.0 (0116 + 0104 + 0122)
    o04_s = v04_perch(cs04.cap_per_channel(cs04.cell("owl", "perched", strict=True)))
    h04_s = v04_perch(cs04.cap_per_channel(cs04.cell("hawk", "perched", strict=True)))
    coded = json.loads((EXP116 / "checklist_posture_labels.json").read_text())
    meta_102 = {r["id"]: r for r in json.loads((sets112.ARCHIVE_CACHE / "records.json").read_text())}
    labs_102 = {r["id"]: r for r in json.loads((sets112.EXP102 / "labels.json").read_text())}
    con = sqlite3.connect(f"file:{sets112.DB}?mode=ro", uri=True)
    rec_map = {rid: (rec or f"rec:{rid}").strip().lower() for rid, rec in con.execute("SELECT id, recordist FROM recordings").fetchall()}
    con.close()

    X16_l, y16_l, g16_l = [], [], []
    for c in coded["labels"]:
        rid = c["id"]
        if c["posture"] != "perched":
            continue
        m102, l102 = meta_102.get(rid, {}), labs_102.get(rid, {})
        if l102.get("pred_vocal") or c.get("pred_vocal_checklist") or float(m102.get("max_raptor_conf", 0.0)) >= 0.05:
            continue
        akey = f"a{rid}"
        if not sets112.WindowTable.exists(akey):
            continue
        tbl = sets112.WindowTable(akey)
        if float(tbl.raptor.max()) >= 0.05:
            continue
        pure = tbl.pure() & (tbl.raptor < 0.05)
        vec = reps.window_mean("perch", tbl, pure) if pure.any() else None
        if vec is not None:
            X16_l.append(vec)
            y16_l.append(1 if c["context"] == "owl_mobbing" else 0)
            g16_l.append(f"a16:{rec_map.get(rid, f'rec:{rid}')}")

    X16, y16, g16 = np.stack(X16_l), np.array(y16_l), np.array(g16_l)
    X04 = np.stack([v for _, v in o04_s + h04_s])
    y04 = np.array([1] * len(o04_s) + [0] * len(h04_s))
    g04 = np.array([f"v04:{c.channel}" for c, _ in o04_s + h04_s])

    o22_cv = [c for c in cs.select("owl", "perched", disjoint_0104=True, amecro_only=False, strict=True) if c.key in perch_mean]
    h22_cv = [c for c in cs.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=True) if c.key in perch_mean]
    o22_am = [c for c in cs.select("owl", "perched", disjoint_0104=True, amecro_only=True, strict=True) if c.key in perch_am_mean]
    h22_am = [c for c in cs.select("hawk", "perched", disjoint_0104=True, amecro_only=True, strict=True) if c.key in perch_am_mean]

    res_test = e122.ResidualisedGroupedTest(C=0.05, n_perm=400)
    pooled_perch = {}
    for tag, o22, h22, vmap in [
        ("pooled_0104_0116_0122_amecro_strict_perch", o22_am, h22_am, perch_am_mean),
        ("pooled_0104_0116_0122_allcorvus_strict_perch", o22_cv, h22_cv, perch_mean),
    ]:
        X22 = np.stack([vmap[c.key] for c in o22 + h22])
        y22 = np.array([1] * len(o22) + [0] * len(h22))
        g22 = np.array([f"v22:{c.channel}" for c in o22 + h22])
        X_all = np.vstack([X16, X04, X22])
        y_all = np.concatenate([y16, y04, y22])
        g_all = np.concatenate([g16, g04, g22])
        dom = np.array([0] * len(y16) + [1] * len(y04) + [2] * len(y22))
        ohe = OneHotEncoder(sparse_output=False).fit_transform(dom.reshape(-1, 1))[:, 1:]
        pooled_perch[tag] = res_test.run(X_all, ohe, y_all, g_all, strata=dom)

    out = {
        "n_clips_embedded": len(perch_win),
        "P1_hawk_posture_zeroshot_perch": score_zs(clf_post, hp22, hf22, perch_mean),
        "P1_hawk_strict_zeroshot_perch": score_zs(clf_post, hp22_st, hf22_st, perch_mean),
        "exploratory_hawk_stationary_vs_flying_zeroshot_perch": score_zs(clf_post, hstat22, hf22, perch_mean),
        "S3_perched_eagle_vs_hawk_zeroshot_perch": score_zs(clf_eh, ep22, hp22, perch_mean),
        **pooled_perch,
    }
    (HERE / "results_perch.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
