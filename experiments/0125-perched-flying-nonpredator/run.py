"""0125 — Does perched vs. flying vs. non-predator survive background controls,
caller-flight transfer, and channel-blind prosody?

Run once after pre-registration is frozen in README.md:

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0125-perched-flying-nonpredator/run.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import warnings
from collections import Counter, defaultdict
from importlib import util
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
EXP112 = REPO / "experiments" / "0112-does-crowgpt-hear-what-birdnet-misses"
EXP115 = REPO / "experiments" / "0115-does-bout-syntax-carry-context-or-predator"
EXP116 = REPO / "experiments" / "0116-sibling-checklist-posture-recovery"

sys.path.insert(0, str(EXP112))
import sets  # noqa: E402

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402


def load_module(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


exp103_eval = load_module("exp103_eval_0125", sets.EXP103 / "eval_dev.py")
exp104 = load_module("exp104_0125", sets.EXP104 / "eval.py")
exp112_eval = load_module("exp112_eval_0125", EXP112 / "evaluate.py")
exp115 = load_module("exp115_0125", EXP115 / "run.py")


def holm_adjust(p_map: dict[str, float | None]) -> dict[str, float | None]:
    valid = {k: v for k, v in p_map.items() if v is not None}
    ordered = sorted(valid, key=valid.get)
    running = 0.0
    out: dict[str, float | None] = {k: None for k in p_map}
    for rank, k in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * valid[k]))
        out[k] = round(running, 4)
    return out


def _fit_clf(X: np.ndarray, y: np.ndarray, C: float):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=3000),
    ).fit(X, y)


def _residualise_fit_apply(
    X_tr: np.ndarray, cov_tr: np.ndarray, X_te: np.ndarray, cov_te: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    z_tr = np.column_stack([np.ones(len(X_tr)), cov_tr])
    z_te = np.column_stack([np.ones(len(X_te)), cov_te])
    beta, *_ = np.linalg.lstsq(z_tr, X_tr, rcond=None)
    return X_tr - z_tr @ beta, X_te - z_te @ beta


def grouped_binary_cv(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    *,
    C: float = 0.05,
    cov: np.ndarray | None = None,
    n_perm: int = 400,
    seed: int = 42,
) -> dict:
    """5-fold StratifiedGroupKFold ROC-AUC with optional in-fold covariate residualisation."""
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    X = np.asarray(X, dtype=np.float64)
    cov_arr = None if cov is None else np.asarray(cov, dtype=np.float64).reshape(len(y), -1)

    n_pos = int((y == 1).sum())
    n_neg = int((y == 0).sum())
    ug_pos = len(set(groups[y == 1].tolist()))
    ug_neg = len(set(groups[y == 0].tolist()))
    n_splits = min(5, ug_pos, ug_neg)
    out = {
        "n": int(len(y)),
        "pos": n_pos,
        "neg": n_neg,
        "groups": int(len(set(groups.tolist()))),
        "auc": None,
        "perm_p": None,
        "perm_mean": None,
    }
    if n_splits < 2:
        return out

    def _score(y_vec: np.ndarray) -> float | None:
        probs = np.zeros(len(y_vec), dtype=np.float64)
        sgkf = StratifiedGroupKFold(n_splits=n_splits)
        for tr, te in sgkf.split(X, y_vec, groups):
            if len(set(y_vec[tr].tolist())) < 2:
                return None
            if cov_arr is not None:
                Xtr, Xte = _residualise_fit_apply(X[tr], cov_arr[tr], X[te], cov_arr[te])
            else:
                Xtr, Xte = X[tr], X[te]
            clf = _fit_clf(Xtr, y_vec[tr], C)
            probs[te] = clf.predict_proba(Xte)[:, 1]
        return float(roc_auc_score(y_vec, probs))

    obs = _score(y)
    if obs is None:
        return out
    out["auc"] = round(obs, 4)

    if n_perm > 0:
        rng = np.random.default_rng(seed)
        ug = np.array(sorted(set(groups.tolist())))
        gy = np.array([int(round(float(np.mean(y[groups == g])))) for g in ug])
        vals = []
        for _ in range(n_perm):
            mp = dict(zip(ug, rng.permutation(gy)))
            py = np.array([mp[g] for g in groups], dtype=int)
            a = _score(py)
            if a is not None:
                vals.append(a)
        if vals:
            hits = sum(v >= obs for v in vals)
            out["perm_p"] = round((hits + 1) / (len(vals) + 1), 4)
            out["perm_mean"] = round(float(np.mean(vals)), 4)
            out["n_perm_valid"] = len(vals)
    return out


def grouped_multiclass_ovr_cv(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    classes: list[str],
    *,
    C: float = 0.05,
    cov: np.ndarray | None = None,
    n_perm: int = 400,
    seed: int = 42,
) -> dict:
    """5-fold StratifiedGroupKFold 3-class macro OvR ROC-AUC with optional in-fold residualisation."""
    y = np.asarray(y)
    groups = np.asarray(groups)
    X = np.asarray(X, dtype=np.float64)
    cov_arr = None if cov is None else np.asarray(cov, dtype=np.float64).reshape(len(y), -1)

    c_to_i = {c: i for i, c in enumerate(classes)}
    yi = np.array([c_to_i[c] for c in y], dtype=int)
    counts = {c: int((y == c).sum()) for c in classes}
    min_groups = min(len(set(groups[y == c].tolist())) for c in classes)
    n_splits = min(5, min_groups)
    out = {
        "n": int(len(y)),
        "counts": counts,
        "groups": int(len(set(groups.tolist()))),
        "macro_ovr_auc": None,
        "per_class_ovr_auc": {},
        "perm_p": None,
        "perm_mean": None,
    }
    if n_splits < 2:
        return out

    def _score(y_idx: np.ndarray) -> tuple[float, dict[str, float]] | None:
        n_cls = len(classes)
        probs = np.zeros((len(y_idx), n_cls), dtype=np.float64)
        sgkf = StratifiedGroupKFold(n_splits=n_splits)
        for tr, te in sgkf.split(X, y_idx, groups):
            if len(set(y_idx[tr].tolist())) < n_cls:
                return None
            if cov_arr is not None:
                Xtr, Xte = _residualise_fit_apply(X[tr], cov_arr[tr], X[te], cov_arr[te])
            else:
                Xtr, Xte = X[tr], X[te]
            for ci in range(n_cls):
                yb = (y_idx[tr] == ci).astype(int)
                clf = _fit_clf(Xtr, yb, C)
                probs[te, ci] = clf.predict_proba(Xte)[:, 1]
        per_cls = {
            classes[ci]: float(roc_auc_score((y_idx == ci).astype(int), probs[:, ci]))
            for ci in range(n_cls)
        }
        return float(np.mean(list(per_cls.values()))), per_cls

    obs = _score(yi)
    if obs is None:
        return out
    obs_macro, obs_per = obs
    out["macro_ovr_auc"] = round(obs_macro, 4)
    out["per_class_ovr_auc"] = {k: round(v, 4) for k, v in obs_per.items()}

    if n_perm > 0:
        rng = np.random.default_rng(seed)
        ug = np.array(sorted(set(groups.tolist())))
        # Majority class per group for group-level permutation
        gy = np.array([Counter(yi[groups == g].tolist()).most_common(1)[0][0] for g in ug], dtype=int)
        vals = []
        for _ in range(n_perm):
            mp = dict(zip(ug, rng.permutation(gy)))
            py = np.array([mp[g] for g in groups], dtype=int)
            res = _score(py)
            if res is not None:
                vals.append(res[0])
        if vals:
            hits = sum(v >= obs_macro for v in vals)
            out["perm_p"] = round((hits + 1) / (len(vals) + 1), 4)
            out["perm_mean"] = round(float(np.mean(vals)), 4)
            out["n_perm_valid"] = len(vals)
    return out


def zero_shot_auc_bootstrap(
    scores: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    *,
    n_boot: int = 1000,
    seed: int = 42,
) -> dict:
    """ROC-AUC, two-sided Mann-Whitney U p, and group-resampled 95% bootstrap CI."""
    scores = np.asarray(scores, dtype=np.float64)
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    pos = scores[y == 1]
    neg = scores[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return {"n": int(len(y)), "pos": int(len(pos)), "neg": int(len(neg)), "auc": None}
    auc = float(roc_auc_score(y, scores))
    mw = mannwhitneyu(pos, neg, alternative="two-sided")

    rng = np.random.default_rng(seed)
    ug = np.array(sorted(set(groups.tolist())))
    by_g = {g: np.flatnonzero(groups == g) for g in ug}
    boots = []
    for _ in range(n_boot):
        picked = rng.choice(ug, size=len(ug), replace=True)
        idx = np.concatenate([by_g[g] for g in picked])
        yb = y[idx]
        if len(set(yb.tolist())) < 2:
            continue
        boots.append(float(roc_auc_score(yb, scores[idx])))
    ci = [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None
    return {
        "n": int(len(y)),
        "pos": int(len(pos)),
        "neg": int(len(neg)),
        "groups": int(len(ug)),
        "auc": round(auc, 4),
        "ci95": ci,
        "mw_p": round(float(mw.pvalue), 6),
        "pos_median": round(float(np.median(pos)), 4),
        "neg_median": round(float(np.median(neg)), 4),
    }


def channel_bootstrap_smd(
    vals_pos: np.ndarray,
    g_pos: np.ndarray,
    vals_neg: np.ndarray,
    g_neg: np.ndarray,
    *,
    n_boot: int = 1000,
    seed: int = 42,
) -> dict:
    """Standardized mean difference (pos - neg) / pooled_sd with group-resampled 95% CI."""
    vp = np.asarray(vals_pos, dtype=np.float64)
    vn = np.asarray(vals_neg, dtype=np.float64)
    all_v = np.concatenate([vp, vn])
    sd = float(np.std(all_v, ddof=1))
    d = float((np.mean(vp) - np.mean(vn)) / max(sd, 1e-12))

    rng = np.random.default_rng(seed)
    ug_p = np.array(sorted(set(g_pos.tolist())))
    ug_n = np.array(sorted(set(g_neg.tolist())))
    by_p = {g: np.flatnonzero(g_pos == g) for g in ug_p}
    by_n = {g: np.flatnonzero(g_neg == g) for g in ug_n}
    boots = []
    for _ in range(n_boot):
        ip = np.concatenate([by_p[g] for g in rng.choice(ug_p, size=len(ug_p), replace=True)])
        in_ = np.concatenate([by_n[g] for g in rng.choice(ug_n, size=len(ug_n), replace=True)])
        a, b = vp[ip], vn[in_]
        s = float(np.std(np.concatenate([a, b]), ddof=1))
        if s > 1e-12:
            boots.append(float((np.mean(a) - np.mean(b)) / s))
    return {
        "pos_median": round(float(np.median(vp)), 4),
        "neg_median": round(float(np.median(vn)), 4),
        "smd": round(d, 4),
        "ci95": [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)],
    }


def main():
    readme_sha = hashlib.sha256((HERE / "README.md").read_bytes()).hexdigest()
    run = Run(
        "0125 perched flying nonpredator",
        ["load", "primary1_background", "primary2_cross_transfer", "primary3_three_way_archive", "primary4_prosody"],
    )
    run.note(f"pre-registration README sha256={readme_sha[:12]}")

    stage = run.stage("load").__enter__()
    reps = exp112_eval.Representations()
    cs04 = exp104.ClipSet()
    count_cut = exp115.CrowGPTCountCut(reps)
    stage.update(2, 6)

    # Load 0116 checklist posture labels
    lbl16_list = json.loads((EXP116 / "checklist_posture_labels.json").read_text())["labels"]
    lbl16_by_id = {int(v["id"]): v for v in lbl16_list}

    # Load 0115 archive window splits & bouts
    splits15 = json.loads((DATA_DIR / "experiments" / "0115-bout-syntax" / "archive_window_splits.json").read_text())
    bouts15 = json.loads((DATA_DIR / "experiments" / "0115-bout-syntax" / "bouts.json").read_text())

    # Load 0110 sealed non-archive records & 0111 ordinary seasonal archive embeddings
    recs10 = json.loads((DATA_DIR / "experiments" / "0110-contexts" / "records.json").read_text())
    seasonal11 = json.loads((DATA_DIR / "experiments" / "0111-begging-false-alarms" / "seasonal.json").read_text())

    # Load 0104 features.npz (caw_x + keys) and records.json (duty_cycle)
    f04 = np.load(DATA_DIR / "experiments" / "0104-perched-posture" / "features.npz", allow_pickle=True)
    keys04 = f04["keys"].tolist()
    key04_to_idx = {k: i for i, k in enumerate(keys04)}
    caw_x04 = f04["caw_x"].astype(np.float64)
    caw_rec04 = f04["caw_rec"].astype(int)
    recs04_by_key = {
        r["key"]: r
        for r in json.loads((DATA_DIR / "experiments" / "0104-perched-posture" / "records.json").read_text())
    }
    stage.update(6, 6)
    stage.__exit__(None, None, None)

    results: dict = {
        "prereg_readme_sha256": readme_sha,
        "crowgpt_count_cut": count_cut.report,
    }

    # =========================================================================
    # PRIMARY 1 + S3: Background-subtracted posture & crow-free background control (0104 hawks)
    # =========================================================================
    stage = run.stage("primary1_background").__enter__()
    hp_clips = cs04.cap_per_channel(cs04.cell("hawk", "perched", strict=False))
    hf_clips = cs04.cap_per_channel(cs04.cell("hawk", "flying", strict=False))
    all_hawk_clips = [(c, 1) for c in hp_clips] + [(c, 0) for c in hf_clips]

    # Collect per-clip pure-crow, bg, silent-bg, Perch, CrowGPT, and single-bird vectors
    hawk_rows = []
    for c, label in all_hawk_clips:
        wkey = f"v{c.key}"
        wt = sets.WindowTable(wkey)
        m_pure = (wt.american_crow >= 0.25) & (wt.other < 0.05) & (wt.raptor < 0.05)
        m_bg = (wt.corvid < 0.05) & (wt.raptor < 0.05)
        m_sil = m_bg & (wt.other < 0.05)
        emb_pure = wt.embedding[m_pure].mean(0) if m_pure.any() else None
        emb_bg = wt.embedding[m_bg].mean(0) if m_bg.any() else None
        emb_sil = wt.embedding[m_sil].mean(0) if m_sil.any() else None

        # Perch 2.0 on pure windows
        perch_pure = reps.window_mean("perch", wt, m_pure)
        # CrowGPT b4 crowd score per pure window -> single-bird mask
        p_sev_list = []
        single_indices = []
        pure_indices = np.flatnonzero(m_pure)
        for wi in pure_indices:
            vec_b4 = reps.span("crowgpt_b4", f"{wkey}@{float(wt.start[wi]):.2f}")
            if vec_b4 is not None:
                p = float(count_cut.model.predict_proba(vec_b4.reshape(1, -1))[0, 1])
                p_sev_list.append(p)
                if p < count_cut.threshold:
                    single_indices.append(wi)
        emb_single = wt.embedding[single_indices].mean(0) if single_indices else None

        hawk_rows.append({
            "key": c.key,
            "channel": c.channel,
            "y": label,
            "strict": bool(c.strict),
            "emb_pure": emb_pure,
            "emb_bg": emb_bg,
            "emb_sil": emb_sil,
            "perch_pure": perch_pure,
            "emb_single": emb_single,
            "mean_p_several": float(np.mean(p_sev_list)) if p_sev_list else None,
            "n_pure_w": int(m_pure.sum()),
            "n_bg_w": int(m_bg.sum()),
            "n_sil_w": int(m_sil.sum()),
            "duty_cycle": float(recs04_by_key[c.key]["duty_cycle"]),
        })

    # Matched subset having both pure-crow and crow-free bg windows
    bg_sub = [r for r in hawk_rows if r["emb_pure"] is not None and r["emb_bg"] is not None]
    X_pure_bgsub = np.stack([r["emb_pure"] for r in bg_sub])
    X_bg = np.stack([r["emb_bg"] for r in bg_sub])
    X_diff = X_pure_bgsub - X_bg
    y_bgsub = np.array([r["y"] for r in bg_sub], dtype=int)
    g_bgsub = np.array([r["channel"] for r in bg_sub])

    p1_bg_sub = grouped_binary_cv(X_diff, y_bgsub, g_bgsub, C=0.05, n_perm=400, seed=42)
    stage.update(1, 5)
    p1_pure_matched = grouped_binary_cv(X_pure_bgsub, y_bgsub, g_bgsub, C=0.05, n_perm=400, seed=42)
    stage.update(2, 5)
    p1_bg_only = grouped_binary_cv(X_bg, y_bgsub, g_bgsub, C=0.05, n_perm=400, seed=42)
    stage.update(3, 5)

    # S3a: strictly bird-free silent background
    sil_sub = [r for r in hawk_rows if r["emb_pure"] is not None and r["emb_sil"] is not None]
    s3_sil_bg = grouped_binary_cv(
        np.stack([r["emb_sil"] for r in sil_sub]),
        np.array([r["y"] for r in sil_sub], dtype=int),
        np.array([r["channel"] for r in sil_sub]),
        C=0.05,
        n_perm=400,
        seed=42,
    )
    s3_sil_diff = grouped_binary_cv(
        np.stack([r["emb_pure"] - r["emb_sil"] for r in sil_sub]),
        np.array([r["y"] for r in sil_sub], dtype=int),
        np.array([r["channel"] for r in sil_sub]),
        C=0.05,
        n_perm=400,
        seed=42,
    )

    # S3b: out-of-fold cross-apply: train on pure-crow windows, score on crow-free bg windows of held-out channels
    oof_crow_on_bg = np.zeros(len(bg_sub), dtype=np.float64)
    oof_bg_on_crow = np.zeros(len(bg_sub), dtype=np.float64)
    for tr, te in StratifiedGroupKFold(n_splits=5).split(X_pure_bgsub, y_bgsub, g_bgsub):
        clf_c = _fit_clf(X_pure_bgsub[tr], y_bgsub[tr], C=0.05)
        oof_crow_on_bg[te] = clf_c.decision_function(X_bg[te])
        clf_b = _fit_clf(X_bg[tr], y_bgsub[tr], C=0.05)
        oof_bg_on_crow[te] = clf_b.decision_function(X_pure_bgsub[te])
    s3_crow_probe_on_bg = zero_shot_auc_bootstrap(oof_crow_on_bg, y_bgsub, g_bgsub, seed=42)
    s3_bg_probe_on_crow = zero_shot_auc_bootstrap(oof_bg_on_crow, y_bgsub, g_bgsub, seed=42)

    # S3c: 0104 hawks restricted to single-bird windows (crowgpt_b4 cut) + crowd-residualized on all 48
    sb04 = [r for r in hawk_rows if r["emb_single"] is not None]
    s3_0104_single = grouped_binary_cv(
        np.stack([r["emb_single"] for r in sb04]),
        np.array([r["y"] for r in sb04], dtype=int),
        np.array([r["channel"] for r in sb04]),
        C=0.05,
        n_perm=400,
        seed=42,
    )
    all48_cov = [r for r in hawk_rows if r["emb_pure"] is not None and r["mean_p_several"] is not None]
    s3_0104_crowd_resid = grouped_binary_cv(
        np.stack([r["emb_pure"] for r in all48_cov]),
        np.array([r["y"] for r in all48_cov], dtype=int),
        np.array([r["channel"] for r in all48_cov]),
        C=0.05,
        cov=np.array([r["mean_p_several"] for r in all48_cov]),
        n_perm=400,
        seed=42,
    )
    stage.update(5, 5)
    stage.__exit__(None, None, None)

    results["primary1_background"] = {
        "PRIMARY_bg_subtracted": p1_bg_sub,
        "pure_crow_matched_subset": p1_pure_matched,
        "crow_free_bg_only": p1_bg_only,
        "s3_silent_bg_only": s3_sil_bg,
        "s3_silent_bg_subtracted": s3_sil_diff,
        "s3_crow_probe_scored_on_bg_oof": s3_crow_probe_on_bg,
        "s3_bg_probe_scored_on_crow_oof": s3_bg_probe_on_crow,
        "s3_0104_single_bird_only": s3_0104_single,
        "s3_0104_all48_crowd_residualised": s3_0104_crowd_resid,
    }

    # =========================================================================
    # PRIMARY 2 + S1/S2: Zero-shot caller-locomotion cross-transfer (0104 hawk posture -> 0110 non-predator)
    # =========================================================================
    stage = run.stage("primary2_cross_transfer").__enter__()
    X04_bn = np.stack([r["emb_pure"] for r in hawk_rows])
    y04 = np.array([r["y"] for r in hawk_rows], dtype=int)
    probe04_bn = _fit_clf(X04_bn, y04, C=0.05)

    # Perch 2.0 frozen 0104 hawk probe
    hawk_perch_rows = [r for r in hawk_rows if r["perch_pure"] is not None]
    probe04_perch = _fit_clf(
        np.stack([r["perch_pure"] for r in hawk_perch_rows]),
        np.array([r["y"] for r in hawk_perch_rows], dtype=int),
        C=0.05,
    )

    # Aggregate 0110 sealed events (mean decision_function per event, matching 0110)
    ev_scores_bn: dict[str, list[float]] = defaultdict(list)
    ev_scores_perch: dict[str, list[float]] = defaultdict(list)
    ev_meta: dict[str, tuple[str, str]] = {}
    for r in recs10:
        if not (r.get("ok") and r.get("mean_clean") is not None and r.get("context")):
            continue
        ev = r["event"]
        ev_meta[ev] = (r["context"], r["observer"])
        vec_bn = np.asarray(r["mean_clean"], dtype=np.float64).reshape(1, -1)
        ev_scores_bn[ev].append(float(probe04_bn.decision_function(vec_bn)[0]))
        wkey = f"o{r['recording_id']}"
        if sets.WindowTable.exists(wkey):
            wt = sets.WindowTable(wkey)
            pvec = reps.window_mean("perch", wt, wt.clean())
            if pvec is not None:
                ev_scores_perch[ev].append(float(probe04_perch.decision_function(pvec.reshape(1, -1))[0]))

    def _eval_0110_pair(score_map: dict[str, list[float]], pos_ctxs: set[str], neg_ctxs: set[str]) -> dict:
        sc, yy, gg = [], [], []
        for ev, (ctx, obs) in sorted(ev_meta.items()):
            if ev not in score_map or not score_map[ev]:
                continue
            if ctx in pos_ctxs:
                sc.append(float(np.mean(score_map[ev]))); yy.append(1); gg.append(obs)
            elif ctx in neg_ctxs:
                sc.append(float(np.mean(score_map[ev]))); yy.append(0); gg.append(obs)
        return zero_shot_auc_bootstrap(np.array(sc), np.array(yy), np.array(gg), seed=42)

    p2_primary_bn = _eval_0110_pair(ev_scores_bn, {"roost_gathering", "food_foraging"}, {"flight_contact"})
    p2_food_vs_flight_bn = _eval_0110_pair(ev_scores_bn, {"food_foraging"}, {"flight_contact"})
    p2_roost_vs_flight_bn = _eval_0110_pair(ev_scores_bn, {"roost_gathering"}, {"flight_contact"})
    p2_mob_vs_flight_bn = _eval_0110_pair(ev_scores_bn, {"raptor_mobbing"}, {"flight_contact"})
    p2_mob_vs_roost_bn = _eval_0110_pair(ev_scores_bn, {"raptor_mobbing"}, {"roost_gathering"})

    s1_primary_perch = _eval_0110_pair(ev_scores_perch, {"roost_gathering", "food_foraging"}, {"flight_contact"})
    s1_food_vs_flight_perch = _eval_0110_pair(ev_scores_perch, {"food_foraging"}, {"flight_contact"})

    # Distribution of frozen 0104 hawk posture probe across all 5 contexts in 0110 + 0111 everyday recordings
    ctx_dists_0110 = {}
    for ctx in ("raptor_mobbing", "roost_gathering", "food_foraging", "flight_contact", "begging"):
        vals = [float(np.mean(ev_scores_bn[ev])) for ev, (c, _) in ev_meta.items() if c == ctx and ev_scores_bn[ev]]
        ctx_dists_0110[ctx] = {
            "n_events": len(vals),
            "median_logit": round(float(np.median(vals)), 4),
            "iqr": [round(float(np.percentile(vals, 25)), 4), round(float(np.percentile(vals, 75)), 4)],
            "frac_perched_gt0": round(float(np.mean(np.array(vals) > 0.0)), 4),
        }

    X11_ord = np.asarray([v for v in seasonal11.values() if v is not None], dtype=np.float64)
    ord_logits = probe04_bn.decision_function(X11_ord)
    ctx_dists_0110["everyday_0111_seasonal"] = {
        "n_recordings": int(len(ord_logits)),
        "median_logit": round(float(np.median(ord_logits)), 4),
        "iqr": [round(float(np.percentile(ord_logits, 25)), 4), round(float(np.percentile(ord_logits, 75)), 4)],
        "frac_perched_gt0": round(float(np.mean(ord_logits > 0.0)), 4),
    }
    stage.update(4, 4)
    stage.__exit__(None, None, None)

    results["primary2_cross_transfer"] = {
        "PRIMARY_0104_hawk_probe_to_0110_nonpred_perched_vs_flight_birdnet": p2_primary_bn,
        "food_only_vs_flight_birdnet": p2_food_vs_flight_bn,
        "roost_only_vs_flight_birdnet": p2_roost_vs_flight_bn,
        "raptor_mobbing_vs_flight_birdnet": p2_mob_vs_flight_bn,
        "raptor_mobbing_vs_roost_birdnet": p2_mob_vs_roost_bn,
        "s1_perch_nonpred_perched_vs_flight": s1_primary_perch,
        "s1_perch_food_only_vs_flight": s1_food_vs_flight_perch,
        "score_distributions_0110_and_0111": ctx_dists_0110,
    }

    # =========================================================================
    # PRIMARY 3 + S1/S2/S3/S4: 3-way adult-call triangle on strict archive (BirdNET, Perch, CrowGPT, Bouts)
    # =========================================================================
    stage = run.stage("primary3_three_way_archive").__enter__()
    arc = sets.ArchiveSet()
    arc_rows = []
    for rec in arc.recordings:
        rid = int(rec.extra["id"])
        fine_ctx = rec.extra["fine_context"]
        if not sets.WindowTable.exists(rec.key):
            continue
        wt = sets.WindowTable(rec.key)
        m_pure = (wt.american_crow >= 0.25) & (wt.other < 0.05) & (wt.raptor < 0.05)
        if not m_pure.any():
            continue
        strict = (not rec.extra["pred_vocal"]) and (float(wt.raptor.max()) < 0.05)
        lbl16 = lbl16_by_id.get(rid)
        if lbl16 and lbl16.get("pred_vocal_checklist"):
            strict = False
        if not strict:
            continue

        # Assign 3-way label
        if fine_ctx in ("owl_mobbing", "hawk_mobbing"):
            if lbl16 is None:
                continue
            posture = lbl16["posture"]
            if posture == "perched":
                tri = "perched_predator"
            elif posture == "flying":
                tri = "flying_predator"
            else:
                continue
        elif fine_ctx in ("roost_gathering", "food_foraging", "flight_contact"):
            tri = "non_predator_adult"
            posture = "non_predator"
        elif fine_ctx == "begging":
            tri = "begging"
            posture = "non_predator"
        else:
            continue

        sp = splits15.get(rec.key)
        if not sp or not sp.get("p_several"):
            continue
        mean_p_sev = float(np.mean(sp["p_several"]))

        # Single-bird pure windows
        single_starts = set(round(float(s), 2) for s in sp.get("single", []))
        m_single = np.array([round(float(s), 2) in single_starts for s in wt.start], dtype=bool) & m_pure
        m_bg = (wt.corvid < 0.05) & (wt.raptor < 0.05)

        emb_bn = wt.embedding[m_pure].mean(0)
        emb_perch = reps.window_mean("perch", wt, m_pure)
        emb_cgpt = reps.window_mean("crowgpt_b4", wt, m_pure)
        emb_bn_single = wt.embedding[m_single].mean(0) if m_single.any() else None
        emb_bn_bg = wt.embedding[m_bg].mean(0) if m_bg.any() else None

        bout_vec = None
        bout_cad = None
        bout_summary = None
        if rec.key in bouts15:
            bf = exp115.compute_bout_features(bouts15[rec.key]["spans_bouts"], rng=None)
            if bf is not None:
                bout_cad, bout_ord = bf
                bout_vec = np.concatenate([bout_cad, bout_ord])
                bag47 = bouts15[rec.key]["bag_47d"]
                bout_summary = {
                    "bout_len_mean": float(bout_cad[0]),
                    "ici_median": float(bout_cad[6]),
                    "caw_dur_s": float(bag47[0]),
                    "f0_med_hz": float(bag47[3]),
                    "caw_rate": float(bag47[44]),
                }

        arc_rows.append({
            "key": rec.key,
            "id": rid,
            "group": rec.group,
            "fine_context": fine_ctx,
            "tri": tri,
            "posture": posture,
            "mean_p_several": mean_p_sev,
            "emb_bn": emb_bn,
            "emb_perch": emb_perch,
            "emb_cgpt": emb_cgpt,
            "emb_bn_single": emb_bn_single,
            "emb_bn_bg": emb_bn_bg,
            "bout_28d": bout_vec,
            "cadence_10d": bout_cad,
            "bout_summary": bout_summary,
        })

    adult_rows = [r for r in arc_rows if r["tri"] in ("perched_predator", "flying_predator", "non_predator_adult")]
    CLASSES_3 = ["perched_predator", "flying_predator", "non_predator_adult"]

    def _run_three_way_suite(rows: list[dict], feat_key: str, *, C: float = 0.05, n_perm: int = 400) -> dict:
        sub = [r for r in rows if r[feat_key] is not None]
        X = np.stack([r[feat_key] for r in sub])
        y = np.array([r["tri"] for r in sub])
        g = np.array([r["group"] for r in sub])
        cov = np.array([r["mean_p_several"] for r in sub])

        raw_3 = grouped_multiclass_ovr_cv(X, y, g, CLASSES_3, C=C, cov=None, n_perm=n_perm, seed=42)
        res_3 = grouped_multiclass_ovr_cv(X, y, g, CLASSES_3, C=C, cov=cov, n_perm=n_perm, seed=42)
        crowd_only_3 = grouped_multiclass_ovr_cv(cov.reshape(-1, 1), y, g, CLASSES_3, C=0.5, cov=None, n_perm=0)

        pairs = {}
        for a, b in [
            ("perched_predator", "flying_predator"),
            ("perched_predator", "non_predator_adult"),
            ("flying_predator", "non_predator_adult"),
        ]:
            psub = [r for r in sub if r["tri"] in (a, b)]
            Xp = np.stack([r[feat_key] for r in psub])
            yp = np.array([1 if r["tri"] == a else 0 for r in psub], dtype=int)
            gp = np.array([r["group"] for r in psub])
            cp = np.array([r["mean_p_several"] for r in psub])
            pairs[f"{a}_vs_{b}"] = {
                "raw": grouped_binary_cv(Xp, yp, gp, C=C, cov=None, n_perm=n_perm, seed=42),
                "crowd_residualised": grouped_binary_cv(Xp, yp, gp, C=C, cov=cp, n_perm=n_perm, seed=42),
                "crowd_only_null": grouped_binary_cv(cp.reshape(-1, 1), yp, gp, C=0.5, cov=None, n_perm=0),
            }
        return {
            "three_way_raw": raw_3,
            "three_way_crowd_residualised": res_3,
            "three_way_crowd_only_null": crowd_only_3,
            "pairwise": pairs,
        }

    p3_birdnet = _run_three_way_suite(adult_rows, "emb_bn", C=0.05, n_perm=400)
    stage.update(2, 8)
    s1_perch = _run_three_way_suite(adult_rows, "emb_perch", C=0.05, n_perm=400)
    stage.update(4, 8)
    s1_crowgpt = _run_three_way_suite(adult_rows, "emb_cgpt", C=0.05, n_perm=400)
    stage.update(5, 8)

    # S3: single-bird-only 3-way archive (BirdNET)
    s3_arc_single = _run_three_way_suite(adult_rows, "emb_bn_single", C=0.05, n_perm=400)
    # S3: archive background-only perched vs flying predator (underpowered)
    arc_bg_pred = [r for r in adult_rows if r["tri"] in ("perched_predator", "flying_predator") and r["emb_bn_bg"] is not None]
    s3_arc_bg_pred = grouped_binary_cv(
        np.stack([r["emb_bn_bg"] for r in arc_bg_pred]),
        np.array([1 if r["tri"] == "perched_predator" else 0 for r in arc_bg_pred], dtype=int),
        np.array([r["group"] for r in arc_bg_pred]),
        C=0.05,
        n_perm=400,
        seed=42,
    )
    stage.update(6, 8)

    # S2: Hardest non-predator foils (perched_pred vs roost; flying_pred vs flight_contact)
    def _eval_foil(pos_filter, neg_filter, feat_key="emb_bn", C=0.05, n_perm=400):
        psub = [r for r in arc_rows if r[feat_key] is not None and (pos_filter(r) or neg_filter(r))]
        Xp = np.stack([r[feat_key] for r in psub])
        yp = np.array([1 if pos_filter(r) else 0 for r in psub], dtype=int)
        gp = np.array([r["group"] for r in psub])
        cp = np.array([r["mean_p_several"] for r in psub])
        return {
            "raw": grouped_binary_cv(Xp, yp, gp, C=C, cov=None, n_perm=n_perm, seed=42),
            "crowd_residualised": grouped_binary_cv(Xp, yp, gp, C=C, cov=cp, n_perm=n_perm, seed=42),
            "crowd_only_null": grouped_binary_cv(cp.reshape(-1, 1), yp, gp, C=0.5, cov=None, n_perm=0),
        }

    s2_foils = {
        "perched_pred_vs_roost_birdnet": _eval_foil(
            lambda r: r["tri"] == "perched_predator",
            lambda r: r["fine_context"] == "roost_gathering",
            "emb_bn",
        ),
        "perched_pred_vs_roost_perch": _eval_foil(
            lambda r: r["tri"] == "perched_predator",
            lambda r: r["fine_context"] == "roost_gathering",
            "emb_perch",
        ),
        "flying_pred_vs_flight_contact_birdnet": _eval_foil(
            lambda r: r["tri"] == "flying_predator",
            lambda r: r["fine_context"] == "flight_contact",
            "emb_bn",
        ),
        "flying_pred_vs_flight_contact_perch": _eval_foil(
            lambda r: r["tri"] == "flying_predator",
            lambda r: r["fine_context"] == "flight_contact",
            "emb_perch",
        ),
        "flying_pred_vs_food_birdnet": _eval_foil(
            lambda r: r["tri"] == "flying_predator",
            lambda r: r["fine_context"] == "food_foraging",
            "emb_bn",
        ),
        "flying_pred_vs_roost_birdnet": _eval_foil(
            lambda r: r["tri"] == "flying_predator",
            lambda r: r["fine_context"] == "roost_gathering",
            "emb_bn",
        ),
        "perched_pred_vs_food_birdnet": _eval_foil(
            lambda r: r["tri"] == "perched_predator",
            lambda r: r["fine_context"] == "food_foraging",
            "emb_bn",
        ),
    }

    # S2 extended: 0102 emb_clean broader non-predator contexts (includes territorial_agonistic, rattle_social, 24 flight_contact)
    meta02 = json.loads((DATA_DIR / "experiments" / "0102-archive-remarks" / "records.json").read_text())
    f02 = np.load(DATA_DIR / "experiments" / "0102-archive-remarks" / "features.npz", allow_pickle=True)
    emb02_clean = f02["emb_clean"].astype(np.float64)
    has02_clean = f02["has_clean"]
    ext02_rows = []
    for i, r in enumerate(meta02):
        if not (r["slug"] == "american-crow" and r["witnessed"] and has02_clean[i]):
            continue
        rid = int(r["id"])
        ctx = r["context"]
        grp = (r["recordist"] or f"rec:{rid}").strip().lower()
        if ctx in ("owl_mobbing", "hawk_mobbing"):
            l16 = lbl16_by_id.get(rid)
            if not l16 or r.get("pred_vocal") or l16.get("pred_vocal_checklist") or float(r.get("max_raptor_conf", 0.0)) >= 0.05:
                continue
            if l16["posture"] in ("perched", "flying"):
                ext02_rows.append({"tri": f"{l16['posture']}_predator", "ctx": ctx, "group": grp, "emb": emb02_clean[i]})
        elif ctx in ("roost_gathering", "food_foraging", "flight_contact", "territorial_agonistic", "rattle_social"):
            if float(r.get("max_raptor_conf", 0.0)) < 0.05:
                ext02_rows.append({"tri": "non_predator_adult", "ctx": ctx, "group": grp, "emb": emb02_clean[i]})

    def _eval_ext02(pos_fn, neg_fn):
        sub = [r for r in ext02_rows if pos_fn(r) or neg_fn(r)]
        return grouped_binary_cv(
            np.stack([r["emb"] for r in sub]),
            np.array([1 if pos_fn(r) else 0 for r in sub], dtype=int),
            np.array([r["group"] for r in sub]),
            C=0.05,
            n_perm=400,
            seed=42,
        )

    s2_foils["ext0102_flying_pred_vs_flight_contact_24"] = _eval_ext02(
        lambda r: r["tri"] == "flying_predator",
        lambda r: r["ctx"] == "flight_contact",
    )
    s2_foils["ext0102_flying_pred_vs_all_adult_nonpred"] = _eval_ext02(
        lambda r: r["tri"] == "flying_predator",
        lambda r: r["tri"] == "non_predator_adult",
    )
    s2_foils["ext0102_perched_pred_vs_all_adult_nonpred"] = _eval_ext02(
        lambda r: r["tri"] == "perched_predator",
        lambda r: r["tri"] == "non_predator_adult",
    )

    # S2 calibration: fit 3-way archive BirdNET model once and score 0111 everyday recordings + 0110 sealed contexts
    X_ad_bn = np.stack([r["emb_bn"] for r in adult_rows])
    y_ad = np.array([r["tri"] for r in adult_rows])
    clfs_3 = {c: _fit_clf(X_ad_bn, (y_ad == c).astype(int), C=0.05) for c in CLASSES_3}

    def _predict_3way_shares(X_mat: np.ndarray) -> dict:
        probs = np.column_stack([clfs_3[c].predict_proba(X_mat)[:, 1] for c in CLASSES_3])
        pred_idx = np.argmax(probs, axis=1)
        return {
            "n": int(len(X_mat)),
            "argmax_shares": {CLASSES_3[i]: round(float(np.mean(pred_idx == i)), 4) for i in range(3)},
            "median_probs": {CLASSES_3[i]: round(float(np.median(probs[:, i])), 4) for i in range(3)},
        }

    s2_everyday_3way = {"everyday_0111_seasonal": _predict_3way_shares(X11_ord)}
    for ctx in ("raptor_mobbing", "roost_gathering", "food_foraging", "flight_contact", "begging"):
        # Event-mean embedding in 0110
        by_ev: dict[str, list[np.ndarray]] = defaultdict(list)
        for r in recs10:
            if r.get("ok") and r.get("mean_clean") is not None and r.get("context") == ctx:
                by_ev[r["event"]].append(np.asarray(r["mean_clean"], dtype=np.float64))
        if by_ev:
            X_ev = np.stack([np.mean(v, axis=0) for v in by_ev.values()])
            s2_everyday_3way[f"0110_{ctx}"] = _predict_3way_shares(X_ev)
    stage.update(7, 8)

    # S4: Channel-blind 0115 bout_syntax_28d on archive posture & 3-way
    s4_bouts = _run_three_way_suite(adult_rows, "bout_28d", C=0.1, n_perm=400)
    s4_cadence = _run_three_way_suite(adult_rows, "cadence_10d", C=0.1, n_perm=400)
    # Descriptive bout stats for perched_pred vs flying_pred vs non_pred_adult
    s4_desc = {}
    for cls in CLASSES_3:
        bsub = [r["bout_summary"] for r in adult_rows if r["tri"] == cls and r["bout_summary"] is not None]
        if bsub:
            s4_desc[cls] = {
                "n": len(bsub),
                **{
                    k: round(float(np.median([d[k] for d in bsub])), 4)
                    for k in ("bout_len_mean", "ici_median", "caw_dur_s", "f0_med_hz", "caw_rate")
                },
            }
    stage.update(8, 8)
    stage.__exit__(None, None, None)

    results["primary3_three_way_archive"] = {
        "PRIMARY_birdnet_3way_and_pairs": p3_birdnet,
        "s1_perch_3way_and_pairs": s1_perch,
        "s1_crowgpt_b4_3way_and_pairs": s1_crowgpt,
        "s2_hardest_foils": s2_foils,
        "s2_everyday_and_0110_3way_projection": s2_everyday_3way,
        "s3_archive_single_bird_3way": s3_arc_single,
        "s3_archive_bg_only_perched_vs_flying_underpowered": s3_arc_bg_pred,
        "s4_bout_syntax_28d": s4_bouts,
        "s4_cadence_10d": s4_cadence,
        "s4_bout_medians_by_class": s4_desc,
    }

    # =========================================================================
    # PRIMARY 4: Channel-blind single-caw prosody on 0104 within-hawk perched vs. flying
    # =========================================================================
    stage = run.stage("primary4_prosody").__enter__()
    CORE_5_IDX = [0, 1, 2, 3, 5]  # dur, attack_frac, peak_to_mean, f0_med, f0_slope
    PROSODY_15_IDX = list(range(15))  # zero MFCCs

    rec_caw_rows = []
    per_caw_X44, per_caw_y, per_caw_rid, per_caw_g = [], [], [], []
    for r in hawk_rows:
        idx04 = key04_to_idx[r["key"]]
        mask = caw_rec04 == idx04
        if not mask.any():
            continue
        caws = caw_x04[mask]
        rec_caw_rows.append({
            "key": r["key"],
            "channel": r["channel"],
            "y": r["y"],
            "n_caws": int(len(caws)),
            "mean_44d": np.mean(caws, axis=0),
            "mean_15d": np.mean(caws[:, PROSODY_15_IDX], axis=0),
            "mean_5d": np.mean(caws[:, CORE_5_IDX], axis=0),
            "duty_cycle": r["duty_cycle"],
        })
        per_caw_X44.append(caws)
        per_caw_y.append(np.full(len(caws), r["y"], dtype=int))
        per_caw_rid.append(np.full(len(caws), idx04, dtype=int))
        per_caw_g.append(np.full(len(caws), r["channel"]))

    X_15d = np.stack([r["mean_15d"] for r in rec_caw_rows])
    X_5d = np.stack([r["mean_5d"] for r in rec_caw_rows])
    X_44d = np.stack([r["mean_44d"] for r in rec_caw_rows])
    y_c = np.array([r["y"] for r in rec_caw_rows], dtype=int)
    g_c = np.array([r["channel"] for r in rec_caw_rows])

    p4_primary_15d = grouped_binary_cv(X_15d, y_c, g_c, C=0.1, n_perm=400, seed=42)
    stage.update(1, 4)
    p4_core_5d = grouped_binary_cv(X_5d, y_c, g_c, C=0.1, n_perm=400, seed=42)
    stage.update(2, 4)
    p4_full_44d = grouped_binary_cv(X_44d, y_c, g_c, C=0.1, n_perm=400, seed=42)

    # Inverse-recording-weighted per-caw CV (matching 0103)
    X_pc_44 = np.vstack(per_caw_X44)
    y_pc = np.concatenate(per_caw_y)
    rid_pc = np.concatenate(per_caw_rid)
    g_pc = np.concatenate(per_caw_g)
    p4_per_caw_15d = exp103_eval.eval_caw_cv(X_pc_44[:, PROSODY_15_IDX], y_pc, rid_pc, g_pc, C=0.1, n_perm=400, seed=42)
    p4_per_caw_44d = exp103_eval.eval_caw_cv(X_pc_44, y_pc, rid_pc, g_pc, C=0.1, n_perm=400, seed=42)
    stage.update(3, 4)

    # Descriptive effect sizes (perched vs flying hawk)
    FEAT_CHECK = [
        ("caw_dur_s", 0),
        ("attack_frac", 1),
        ("peak_to_mean_rms", 2),
        ("f0_med_hz", 3),
        ("f0_iqr_hz", 4),
        ("f0_slope_hz_s", 5),
        ("voiced_frac", 6),
        ("spectral_centroid_hz", 7),
        ("spectral_bandwidth_hz", 9),
        ("spectral_flatness", 11),
        ("harm_ratio", 13),
        ("low_mid_ratio", 14),
    ]
    desc_feats = {}
    pos_m = y_c == 1
    neg_m = y_c == 0
    for fname, fi in FEAT_CHECK:
        desc_feats[fname] = channel_bootstrap_smd(X_44d[pos_m, fi], g_c[pos_m], X_44d[neg_m, fi], g_c[neg_m])
    dc = np.array([r["duty_cycle"] for r in rec_caw_rows])
    desc_feats["duty_cycle"] = channel_bootstrap_smd(dc[pos_m], g_c[pos_m], dc[neg_m], g_c[neg_m])
    stage.update(4, 4)
    stage.__exit__(None, None, None)

    results["primary4_prosody"] = {
        "n_clips_perched": int(pos_m.sum()),
        "n_clips_flying": int(neg_m.sum()),
        "n_caws_perched": int(sum(r["n_caws"] for r in rec_caw_rows if r["y"] == 1)),
        "n_caws_flying": int(sum(r["n_caws"] for r in rec_caw_rows if r["y"] == 0)),
        "PRIMARY_rec_mean_prosody_15d_zero_mfcc": p4_primary_15d,
        "rec_mean_core_5d": p4_core_5d,
        "rec_mean_caw_44d": p4_full_44d,
        "per_caw_prosody_15d": p4_per_caw_15d,
        "per_caw_caw_44d": p4_per_caw_44d,
        "descriptive_smds_perched_minus_flying": desc_feats,
    }

    # =========================================================================
    # Holm-Bonferroni correction across the 4 co-primary tests
    # =========================================================================
    raw_p_family = {
        "P1_bg_subtracted_posture": p1_bg_sub["perm_p"],
        "P2_zero_shot_0104_to_0110_nonpred_perched_vs_flight": p2_primary_bn["mw_p"],
        "P3_archive_3way_crowd_residualised_macro_ovr": p3_birdnet["three_way_crowd_residualised"]["perm_p"],
        "P4_0104_hawk_prosody_15d_zero_mfcc": p4_primary_15d["perm_p"],
    }
    results["co_primary_family_holm"] = {
        "raw_p": raw_p_family,
        "holm_p": holm_adjust(raw_p_family),
    }

    out_path = HERE / "results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n")
    run.note("0125 complete; saved results.json")

    # Concise console summary
    print("\n=== 0125 CO-PRIMARY SUMMARY ===")
    print(f"P1 bg-subtracted 0104 hawks (21/15): AUC={p1_bg_sub['auc']} (raw p={p1_bg_sub['perm_p']}, Holm={results['co_primary_family_holm']['holm_p']['P1_bg_subtracted_posture']})")
    print(f"   matched pure-crow={p1_pure_matched['auc']} (p={p1_pure_matched['perm_p']}), crow-free BG ONLY={p1_bg_only['auc']} (p={p1_bg_only['perm_p']})")
    print(f"   silent BG ONLY={s3_sil_bg['auc']} (p={s3_sil_bg['perm_p']}), crow-probe-on-BG={s3_crow_probe_on_bg['auc']} (p={s3_crow_probe_on_bg['mw_p']})")
    print(f"P2 0104 hawk probe -> 0110 non-pred perched vs flight: BirdNET AUC={p2_primary_bn['auc']} {p2_primary_bn['ci95']} (mw_p={p2_primary_bn['mw_p']}, Holm={results['co_primary_family_holm']['holm_p']['P2_zero_shot_0104_to_0110_nonpred_perched_vs_flight']})")
    print(f"   food-only vs flight: BirdNET={p2_food_vs_flight_bn['auc']}, Perch={s1_food_vs_flight_perch['auc']} (all perched vs flight Perch={s1_primary_perch['auc']})")
    p3r = p3_birdnet["three_way_crowd_residualised"]
    print(f"P3 Archive 3-way adult crowd-resid BirdNET: macro_OvR={p3r['macro_ovr_auc']} (p={p3r['perm_p']}, Holm={results['co_primary_family_holm']['holm_p']['P3_archive_3way_crowd_residualised_macro_ovr']}) per-class={p3r['per_class_ovr_auc']}")
    for k, v in p3_birdnet["pairwise"].items():
        print(f"   {k}: raw={v['raw']['auc']} (p={v['raw']['perm_p']}), crowd_resid={v['crowd_residualised']['auc']} (p={v['crowd_residualised']['perm_p']}), crowd_null={v['crowd_only_null']['auc']}")
    print(f"P4 0104 hawk prosody_15d (zero MFCC): AUC={p4_primary_15d['auc']} (p={p4_primary_15d['perm_p']}, Holm={results['co_primary_family_holm']['holm_p']['P4_0104_hawk_prosody_15d_zero_mfcc']})")
    print(f"   core_5d={p4_core_5d['auc']} (p={p4_core_5d['perm_p']}), full_44d={p4_full_44d['auc']} (p={p4_full_44d['perm_p']})")
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
