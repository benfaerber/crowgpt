"""Experiment 0127 step 3 (CPU): single-shot pre-registered evaluation of
adult "food here" / feeding calls across clean audio archives (0102 + 0110)
and blindly visually verified short videos (0127), with Holm-Bonferroni
correction across Primaries 1-3, mandatory 0119/0125 confound audits, and
Secondaries S1-S4 (including Ben's Poe Family kept captures).

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0127-food-here-call/eval.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
from scipy.stats import mannwhitneyu
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE_126 = DATA_DIR / "experiments" / "0126-video-summon-call"
CACHE_127 = DATA_DIR / "experiments" / "0127-food-here-call"
COUNT_HEAD_PATH = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"
FIELD_DB = REPO / "fieldserver" / "instance" / "field.db"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(REPO / "experiments" / "0112-does-crowgpt-hear-what-birdnet-misses"))
from crowgpt.progress import Run  # noqa: E402
import sets as sets112  # noqa: E402

PROSODY_NAMES = (
    "caw_dur_s", "attack_frac", "peak_to_mean_rms", "f0_med_hz", "f0_iqr_hz",
    "f0_slope_hz_s", "f0_voiced_frac", "centroid_med_hz", "centroid_std_hz",
    "bandwidth_med_hz", "rolloff_med_hz", "flatness_med", "zcr_med",
    "harmonic_ratio", "low_mid_ratio",
)
BOUT_NAMES = (
    "bout_len_mean", "bout_len_std", "bout_len_max", "frac_caws_in_multibout",
    "multibout_dur_mean", "ici_mean", "ici_median", "ici_iqr", "ici_cv", "interbout_gap_median",
    "slope_mean_dur", "slope_mean_attack", "slope_mean_p2m", "slope_mean_f0", "slope_mean_f0slope",
    "slope_std_dur", "slope_std_attack", "slope_std_p2m", "slope_std_f0", "slope_std_f0slope",
    "last_minus_first_dur", "last_minus_first_f0", "last_minus_first_attack",
    "step_signed_dur", "step_abs_dur", "step_signed_f0", "step_abs_f0", "ici_log_accel",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _residualize_fold(X_tr: np.ndarray, X_te: np.ndarray, Z_tr: np.ndarray, Z_te: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if Z_tr.size == 0 or Z_tr.shape[1] == 0:
        return X_tr, X_te
    z_mu = Z_tr.mean(axis=0, keepdims=True)
    z_sd = Z_tr.std(axis=0, keepdims=True)
    z_sd = np.where(z_sd < 1e-8, 1.0, z_sd)
    Zt_tr = (Z_tr - z_mu) / z_sd
    Zt_te = (Z_te - z_mu) / z_sd
    x_mu = X_tr.mean(axis=0, keepdims=True)
    Xc_tr = X_tr - x_mu
    k = Zt_tr.shape[1]
    W = np.linalg.solve(Zt_tr.T @ Zt_tr + np.eye(k, dtype=np.float64), Zt_tr.T @ Xc_tr)
    return Xc_tr - Zt_tr @ W, (X_te - x_mu) - Zt_te @ W


def zero_shot_score(scores: np.ndarray, y: np.ndarray, groups: np.ndarray, n_boot: int = 1000, seed: int = 42) -> dict:
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    if n_pos < 5 or n_neg < 5:
        return {"n_pos": n_pos, "n_neg": n_neg, "auc": None, "mwu_p": None, "ci95": None}
    auc = float(roc_auc_score(y, scores))
    _, p = mannwhitneyu(scores[y == 1], scores[y == 0], alternative="two-sided")
    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_to_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    boots = []
    for _ in range(n_boot):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_to_idxs[g] for g in bg])
        if len(np.unique(y[idxs])) < 2:
            continue
        boots.append(float(roc_auc_score(y[idxs], scores[idxs])))
    ci95 = [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None
    return {
        "n_pos": n_pos,
        "n_neg": n_neg,
        "n_groups_pos": len(set(groups[y == 1].tolist())),
        "n_groups_neg": len(set(groups[y == 0].tolist())),
        "auc": round(auc, 4),
        "mwu_p": round(float(p), 4),
        "ci95": ci95,
    }


def grouped_cv_auc(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    Z: np.ndarray | None = None,
    C: float = 0.05,
    n_perm: int = 400,
    n_boot: int = 1000,
    seed: int = 42,
    X_eval_alt: np.ndarray | None = None,
) -> dict:
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    n_g_pos = len(set(groups[y == 1].tolist()))
    n_g_neg = len(set(groups[y == 0].tolist()))
    n_splits = min(5, n_g_pos, n_g_neg)
    if n_pos < 5 or n_neg < 5 or n_splits < 2:
        return {"n_pos": n_pos, "n_neg": n_neg, "n_groups_pos": n_g_pos, "n_groups_neg": n_g_neg, "auc": None, "p_perm": None, "ci95": None}

    def _fit_oof(target_y: np.ndarray) -> np.ndarray | None:
        sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        oof = np.full(len(target_y), np.nan, dtype=np.float64)
        for tr, te in sgkf.split(X, target_y, groups):
            if len(np.unique(target_y[tr])) < 2:
                return None
            Xtr, Xte = X[tr], (X_eval_alt[te] if X_eval_alt is not None else X[te])
            if Z is not None:
                Xtr, Xte = _residualize_fold(Xtr, Xte, Z[tr], Z[te])
            sc = StandardScaler().fit(Xtr)
            clf = LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=2000)
            clf.fit(sc.transform(Xtr), target_y[tr])
            oof[te] = clf.decision_function(sc.transform(Xte))
        return None if np.isnan(oof).any() else oof

    oof = _fit_oof(y)
    if oof is None:
        return {"n_pos": n_pos, "n_neg": n_neg, "auc": None}
    auc = float(roc_auc_score(y, oof))

    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_to_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    g_labels = np.array([int(np.round(np.mean(y[g_to_idxs[g]]))) for g in uniq_g])

    ge_cnt, valid_perm = 0, 0
    for _ in range(n_perm):
        perm_gl = rng.permutation(g_labels)
        y_perm = np.zeros_like(y)
        for g, gl in zip(uniq_g, perm_gl):
            y_perm[g_to_idxs[g]] = gl
        if len(np.unique(y_perm)) < 2:
            continue
        p_oof = _fit_oof(y_perm)
        if p_oof is None:
            continue
        valid_perm += 1
        if float(roc_auc_score(y_perm, p_oof)) >= auc - 1e-12:
            ge_cnt += 1
    p_perm = float((ge_cnt + 1) / (valid_perm + 1)) if valid_perm > 0 else None

    boots = []
    for _ in range(n_boot):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_to_idxs[g] for g in bg])
        if len(np.unique(y[idxs])) < 2:
            continue
        boots.append(float(roc_auc_score(y[idxs], oof[idxs])))
    ci95 = [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None

    return {
        "n_pos": n_pos,
        "n_neg": n_neg,
        "n_groups_pos": n_g_pos,
        "n_groups_neg": n_g_neg,
        "n_splits": n_splits,
        "auc": round(auc, 4),
        "p_perm": round(p_perm, 4) if p_perm is not None else None,
        "ci95": ci95,
    }


def holm_bonferroni(pvals: list[float | None]) -> list[float | None]:
    valid = [(i, p) for i, p in enumerate(pvals) if p is not None]
    m = len(valid)
    out: list[float | None] = [None] * len(pvals)
    if m == 0:
        return out
    valid.sort(key=lambda x: x[1])
    running = 0.0
    for rank, (idx, p) in enumerate(valid):
        running = max(running, min(1.0, p * (m - rank)))
        out[idx] = round(running, 4)
    return out


def load_archive_domain() -> list[dict]:
    """Load 0102 (archive) + 0110 (outside) American Crow recordings with
    cached Perch 2.0, CrowGPT b4, BirdNET, and 0109 P(several)."""
    count_head = joblib.load(COUNT_HEAD_PATH)
    perch_npz = np.load(sets112.CACHE / "perch.npz")
    perch_map = dict(zip(perch_npz["ids"].tolist(), perch_npz["embeddings"]))
    cg_npz = np.load(sets112.CACHE / "crowgpt.npz")
    cg_map = dict(zip(cg_npz["ids"].tolist(), cg_npz["layers"]))

    rows = []
    for dom_name, rec_set in [("0102_archive", sets112.ArchiveSet()), ("0110_outside", sets112.OutsideSet())]:
        for rec in rec_set.recordings:
            if not rec.label or not sets112.WindowTable.exists(rec.key):
                continue
            wt = sets112.WindowTable(rec.key)
            mask = wt.clean()
            if not mask.any():
                continue
            bn_embs = wt.embedding[mask].astype(np.float32)
            bn_mean = bn_embs.mean(axis=0)
            p_sev = float(np.mean(count_head.predict_proba(bn_embs)[:, 1]))

            p_rows = [perch_map[f"{rec.key}@{float(s):.2f}"].astype(np.float32)
                      for s in wt.start[mask] if f"{rec.key}@{float(s):.2f}" in perch_map]
            cg_rows = [cg_map[f"{rec.key}@{float(s):.2f}"][3].astype(np.float32)
                       for s in wt.start[mask] if f"{rec.key}@{float(s):.2f}" in cg_map]
            if not p_rows:
                continue
            rows.append({
                "key": rec.key,
                "domain": dom_name,
                "group": rec.group,
                "context": rec.label,
                "p_several": p_sev,
                "perch": np.mean(p_rows, axis=0),
                "birdnet": bn_mean,
                "crowgpt_b4": np.mean(cg_rows, axis=0) if cg_rows else None,
            })
    return rows


def fit_frozen_head(X: np.ndarray, y: np.ndarray, Z: np.ndarray | None = None, C: float = 0.05):
    z_sc = None
    reg = None
    X_fit = X
    if Z is not None and Z.size > 0:
        z_sc = StandardScaler().fit(Z)
        Zt = z_sc.transform(Z)
        reg = Ridge(alpha=1.0).fit(Zt, X)
        X_fit = X - reg.predict(Zt)
    sc = StandardScaler().fit(X_fit)
    clf = LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=2000).fit(sc.transform(X_fit), y)

    def _predict(X_new: np.ndarray, Z_new: np.ndarray | None = None) -> np.ndarray:
        Xn = X_new
        if reg is not None and Z_new is not None:
            Xn = X_new - reg.predict(z_sc.transform(Z_new))
        return clf.decision_function(sc.transform(Xn))

    return _predict


def main():
    run = Run("0127 — food-here call evaluation", stages=["archive", "primary1", "primary2", "primary3", "secondaries", "save"])
    labels_path = HERE / "labels.json"
    labels = json.loads(labels_path.read_text())
    blind_idx = {r["key"]: r for r in json.loads((CACHE_127 / "blind_index.json").read_text())}
    audio_map = {r["key"]: r for r in json.loads((CACHE_126 / "audio_records.json").read_text())}
    feat_npz = np.load(CACHE_126 / "audio_features.npz")
    perch_npz = np.load(CACHE_127 / "perch.npz")
    perch_map = {sid: emb.astype(np.float32) for sid, emb in zip(perch_npz["ids"].tolist(), perch_npz["embeddings"])}

    results = {
        "readme_sha256": _sha256(HERE / "README.md"),
        "labels_sha256": _sha256(labels_path),
        "n_coded_sheets": len(labels),
    }

    # --- 1. Load Domain A (0102 + 0110 archives) ---
    with run.stage("archive") as st:
        arch_rows = load_archive_domain()
        arch_counts = Counter((r["domain"], r["context"]) for r in arch_rows)
        results["domain_a_archive_counts"] = {f"{d}:{c}": n for (d, c), n in sorted(arch_counts.items())}
        st.update(len(arch_rows), total=len(arch_rows), extra="loaded archive domain")

    # Fit frozen Perch 2.0 & BirdNET food heads on pooled 0102+0110: food_foraging vs roost+flight (non-predator adult)
    arch_nonpred = [r for r in arch_rows if r["context"] in ("food_foraging", "roost_gathering", "flight_contact")]
    y_anp = np.array([1 if r["context"] == "food_foraging" else 0 for r in arch_nonpred], dtype=np.int32)
    Z_anp = np.array([[r["p_several"]] for r in arch_nonpred], dtype=np.float32)
    X_anp_p = np.stack([r["perch"] for r in arch_nonpred])
    X_anp_bn = np.stack([r["birdnet"] for r in arch_nonpred])
    frozen_arch_perch = fit_frozen_head(X_anp_p, y_anp, Z=Z_anp, C=0.05)
    frozen_arch_perch_raw = fit_frozen_head(X_anp_p, y_anp, Z=None, C=0.05)
    frozen_arch_bn = fit_frozen_head(X_anp_bn, y_anp, Z=Z_anp, C=0.05)

    # Also fit on food_foraging vs ALL non-begging adult (roost + flight + raptor_mobbing)
    arch_all_ad = [r for r in arch_rows if r["context"] in ("food_foraging", "roost_gathering", "flight_contact", "raptor_mobbing")]
    y_aad = np.array([1 if r["context"] == "food_foraging" else 0 for r in arch_all_ad], dtype=np.int32)
    Z_aad = np.array([[r["p_several"]] for r in arch_all_ad], dtype=np.float32)
    frozen_arch_perch_allad = fit_frozen_head(np.stack([r["perch"] for r in arch_all_ad]), y_aad, Z=Z_aad, C=0.05)

    # --- 2. Build Domain B (blindly verified adult food vs non-food videos) ---
    funnel = Counter()
    v_rows = []
    up_cls = defaultdict(int)
    for k in sorted(labels):
        lab = labels[k]
        bi = blind_idx.get(k, {})
        a = audio_map.get(k)
        if not lab.get("clean_clip"):
            funnel["excluded_not_clean"] += 1
            continue
        if lab.get("juvenile_begging"):
            funnel["excluded_juvenile_begging"] += 1
            continue
        if lab.get("raptor_visible"):
            funnel["excluded_raptor"] += 1
            continue
        fv = lab.get("food_visible", "none")
        has_ft = bool(bi.get("has_food_text"))
        if fv in ("active_feeding", "human_offering"):
            yv = 1
            funnel[f"food_{fv}"] += 1
        elif fv == "none" and not has_ft:
            yv = 0
            funnel["nonfood_verified"] += 1
        else:
            funnel["excluded_text_only_no_visual_food"] += 1
            continue
        if a is None or f"{k}:focal" not in perch_map:
            continue
        if up_cls[(a["uploader"], yv)] >= 2:
            funnel["excluded_uploader_cap"] += 1
            continue
        up_cls[(a["uploader"], yv)] += 1
        v_rows.append((k, lab, bi, a, yv))

    results["domain_b_funnel"] = dict(funnel)
    dist_ct = Counter((r[4], r[1].get("scene_distance")) for r in v_rows)
    results["domain_b_distance_crosstab"] = {f"y{y}_{d}": n for (y, d), n in sorted(dist_ct.items())}

    def _pack_video(rows):
        keys = [r[0] for r in rows]
        y = np.array([r[4] for r in rows], dtype=np.int32)
        groups = np.array([r[3]["uploader"] for r in rows])
        p_sev_clip = np.array([float(np.mean([w["p_several"] for w in r[3]["windows"]])) for r in rows], dtype=np.float32)
        Z = np.array([
            [
                float(r[3]["focal_window"]["p_several"]),
                float(r[3]["focal_window"]["snr_db"]),
                float(r[3]["focal_window"]["crow_rms_db"]),
                float(r[3]["focal_window"].get("call_type_probs", {}).get("begging", 0.0)),
            ]
            for r in rows
        ], dtype=np.float32)
        X_pf = np.stack([perch_map[f"{k}:focal"] for k in keys])
        # Clip-level mean across Corvus windows (matches archive clip-level mean!)
        X_pm = []
        for k in keys:
            ws = [perch_map[f"{k}:w:{i}"] for i in range(8) if f"{k}:w:{i}" in perch_map]
            X_pm.append(np.mean(ws, axis=0) if ws else perch_map[f"{k}:focal"])
        X_pm = np.stack(X_pm)

        X_bn = np.stack([feat_npz[f"{k}:win_embs"][r[3]["focal_idx"]] for k, r in zip(keys, rows)])
        X_bn_mean = np.stack([feat_npz[f"{k}:win_embs"].mean(axis=0) for k in keys])
        X_iso = np.stack([feat_npz[f"{k}:iso_caw_emb"] for k in keys])
        has_iso = np.array([bool(r[3].get("has_iso_caw_emb")) for r in rows])
        X_caw44 = np.stack([feat_npz[f"{k}:caw_44d"] for k in keys])
        X_pros15 = X_caw44[:, :15]
        X_bout28 = np.stack([feat_npz[f"{k}:bout_28d"] for k in keys])
        X_form43 = np.concatenate([X_pros15, X_bout28], axis=1)

        has_bgp, X_pbg, has_bgb, X_bbg = [], [], [], []
        for k in keys:
            pbgs = [perch_map[f"{k}:bg:{i}"] for i in range(6) if f"{k}:bg:{i}" in perch_map]
            has_bgp.append(bool(pbgs))
            X_pbg.append(np.mean(pbgs, axis=0) if pbgs else np.zeros(X_pf.shape[1], dtype=np.float32))
            ba = feat_npz[f"{k}:bg_embs"]
            has_bgb.append(ba.shape[0] > 0)
            X_bbg.append(ba.mean(axis=0) if ba.shape[0] > 0 else np.zeros(1024, dtype=np.float32))
        return {
            "keys": keys, "y": y, "groups": groups, "Z": Z, "p_sev_clip": p_sev_clip[:, None],
            "perch": X_pf, "perch_mean": X_pm, "bn": X_bn, "bn_mean": X_bn_mean,
            "iso": X_iso, "has_iso": has_iso,
            "caw44": X_caw44, "pros15": X_pros15, "bout28": X_bout28, "form43": X_form43,
            "perch_bg": np.stack(X_pbg), "has_bg_perch": np.array(has_bgp),
            "bn_bg": np.stack(X_bbg), "has_bg_bn": np.array(has_bgb),
        }

    D = _pack_video(v_rows)
    y, groups, Z = D["y"], D["groups"], D["Z"]
    bgm = D["has_bg_perch"]
    am_m = np.array([bool(r[3]["is_american_crow"]) for r in v_rows])
    close_m = np.array([r[1].get("scene_distance") == "close" for r in v_rows])
    lowbeg_m = np.array([float(r[3]["focal_window"].get("call_type_probs", {}).get("begging", 0.0)) < 0.20 for r in v_rows])

    # --- PRIMARY 1: Zero-shot archive -> video Perch 2.0 ---
    with run.stage("primary1") as st:
        zs_p = frozen_arch_perch(D["perch_mean"], D["p_sev_clip"])
        zs_p_raw = frozen_arch_perch_raw(D["perch_mean"], None)
        zs_p_bg = frozen_arch_perch_raw(D["perch_bg"][bgm], None)
        zs_p_bgsub = frozen_arch_perch_raw(D["perch_mean"][bgm] - D["perch_bg"][bgm], None)
        zs_p_allad = frozen_arch_perch_allad(D["perch_mean"], D["p_sev_clip"])
        zs_bn = frozen_arch_bn(D["bn_mean"], D["p_sev_clip"])

        p1_main = zero_shot_score(zs_p, y, groups)
        results["primary1_zeroshot_archive_to_video"] = {
            "perch_crowd_resid": p1_main,
            "perch_raw": zero_shot_score(zs_p_raw, y, groups),
            "perch_bg_only_audit": zero_shot_score(zs_p_bg, y[bgm], groups[bgm]),
            "perch_bg_subtracted": zero_shot_score(zs_p_bgsub, y[bgm], groups[bgm]),
            "perch_american_crow_only": zero_shot_score(zs_p[am_m], y[am_m], groups[am_m]),
            "perch_close_distance_only": zero_shot_score(zs_p[close_m], y[close_m], groups[close_m]),
            "perch_trained_vs_all_adult": zero_shot_score(zs_p_allad, y, groups),
            "birdnet_crowd_resid": zero_shot_score(zs_bn, y, groups),
        }
        st.update(1, total=1, extra=f"P1 AUC={p1_main.get('auc')}")

    # --- PRIMARY 2: Within-video Perch 2.0 + full confound audits ---
    with run.stage("primary2") as st:
        st.update(0, total=12, extra="focal resid")
        p2_main = grouped_cv_auc(D["perch"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        st.update(1, total=12, extra=f"focal AUC={p2_main.get('auc')}")
        p2_mean = grouped_cv_auc(D["perch_mean"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        st.update(2, total=12, extra="clip mean")
        p2_raw = grouped_cv_auc(D["perch"], y, groups, Z=None, C=0.05, n_perm=400, seed=42)
        st.update(3, total=12, extra="raw")
        p2_nuis = grouped_cv_auc(Z, y, groups, Z=None, C=0.1, n_perm=200, seed=42)
        st.update(4, total=12, extra="nuisance")
        p2_bg_probe = grouped_cv_auc(D["perch"][bgm], y[bgm], groups[bgm], Z=None, C=0.05, n_perm=400, seed=42, X_eval_alt=D["perch_bg"][bgm])
        st.update(5, total=12, extra="bg probe")
        p2_bg_cv = grouped_cv_auc(D["perch_bg"][bgm], y[bgm], groups[bgm], Z=None, C=0.05, n_perm=400, seed=42)
        st.update(6, total=12, extra="bg cv")
        p2_bg_sub = grouped_cv_auc(D["perch"][bgm] - D["perch_bg"][bgm], y[bgm], groups[bgm], Z=Z[bgm], C=0.05, n_perm=400, seed=42)
        st.update(7, total=12, extra="bg sub")
        p2_close = grouped_cv_auc(D["perch"][close_m], y[close_m], groups[close_m], Z=Z[close_m], C=0.05, n_perm=400, seed=42)
        st.update(8, total=12, extra="close dist")
        p2_close_bgsub = grouped_cv_auc(
            (D["perch"] - D["perch_bg"])[close_m & bgm],
            y[close_m & bgm], groups[close_m & bgm], Z=Z[close_m & bgm], C=0.05, n_perm=400, seed=42,
        )
        st.update(9, total=12, extra="close bgsub")
        p2_am = grouped_cv_auc(D["perch"][am_m], y[am_m], groups[am_m], Z=Z[am_m], C=0.05, n_perm=400, seed=42)
        st.update(10, total=12, extra="amcrow")
        p2_lowbeg = grouped_cv_auc(D["perch"][lowbeg_m], y[lowbeg_m], groups[lowbeg_m], Z=Z[lowbeg_m], C=0.05, n_perm=400, seed=42)
        st.update(11, total=12, extra="lowbeg")

        sp_vals = [r[3]["top_species"] for r in v_rows]
        sp_u = sorted(set(sp_vals))
        Z_sp = np.column_stack([Z, np.array([[1.0 if s == u else 0.0 for u in sp_u] for s in sp_vals], dtype=np.float32)])
        p2_sp = grouped_cv_auc(D["perch"], y, groups, Z=Z_sp, C=0.05, n_perm=400, seed=42)
        st.update(12, total=12, extra="done")

        results["primary2_within_video_perch"] = {
            "focal_residualized": p2_main,
            "clip_mean_residualized": p2_mean,
            "focal_raw": p2_raw,
            "nuisance_only": p2_nuis,
            "audit_bg_probe_on_bg": p2_bg_probe,
            "audit_bg_only_cv": p2_bg_cv,
            "audit_bg_subtracted": p2_bg_sub,
            "audit_close_distance_only": p2_close,
            "audit_close_distance_bg_subtracted": p2_close_bgsub,
            "audit_species_residualized": p2_sp,
            "audit_american_crow_only": p2_am,
            "audit_low_begging_only": p2_lowbeg,
        }

    # --- PRIMARY 3: Timbre-free prosody_15d + bout_syntax_28d ---
    with run.stage("primary3") as st:
        p3_form = grouped_cv_auc(D["form43"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p3_pros = grouped_cv_auc(D["pros15"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p3_bout = grouped_cv_auc(D["bout28"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p3_close = grouped_cv_auc(D["form43"][close_m], y[close_m], groups[close_m], Z=Z[close_m], C=0.05, n_perm=400, seed=42)
        st.update(1, total=1, extra=f"P3 AUC={p3_form.get('auc')}")

    fnames = list(PROSODY_NAMES) + list(BOUT_NAMES)
    smds = []
    for fi, fn in enumerate(fnames):
        x1, x0 = D["form43"][y == 1, fi], D["form43"][y == 0, fi]
        psd = float(np.sqrt(0.5 * (np.var(x1) + np.var(x0)) + 1e-12))
        smd = float((np.mean(x1) - np.mean(x0)) / psd)
        _, mp = mannwhitneyu(x1, x0, alternative="two-sided")
        smds.append({
            "feature": fn,
            "food_med": round(float(np.median(x1)), 4),
            "nonfood_med": round(float(np.median(x0)), 4),
            "smd": round(smd, 3),
            "mwu_p": round(float(mp), 4),
        })
    smds.sort(key=lambda x: abs(x["smd"]), reverse=True)

    results["primary3_timbre_free"] = {
        "form43_residualized": p3_form,
        "prosody15_residualized": p3_pros,
        "bout28_residualized": p3_bout,
        "form43_close_distance_only": p3_close,
        "top_feature_smds": smds[:15],
    }

    # Holm-Bonferroni across Primaries 1-3
    raw_ps = [p1_main.get("mwu_p"), p2_main.get("p_perm"), p3_form.get("p_perm")]
    holm_ps = holm_bonferroni(raw_ps)
    results["holm_family_of_3"] = {
        "primary1_zeroshot_archive_to_video": {"raw_p": raw_ps[0], "holm_p": holm_ps[0]},
        "primary2_within_video_perch": {"raw_p": raw_ps[1], "holm_p": holm_ps[1]},
        "primary3_timbre_free_form43": {"raw_p": raw_ps[2], "holm_p": holm_ps[2]},
    }

    # --- Secondary S1: Strict "food here!" / calling-before-eating & explicit food-call text ---
    with run.stage("secondaries") as st:
        st.update(0, total=4, extra="S1 food-announce")
        cbe_m = np.array([(r[4] == 0) or bool(r[1].get("calling_before_eating")) for r in v_rows])
        efc_m = np.array([(r[4] == 0) or bool(r[2].get("explicit_food_call_text")) for r in v_rows])
        s1_out = {}
        for name, msk in [("calling_before_eating_vs_nonfood", cbe_m), ("explicit_food_call_text_vs_nonfood", efc_m)]:
            m_bg = msk & bgm
            m_iso = msk & D["has_iso"]
            s1_out[name] = {
                "perch_resid": grouped_cv_auc(D["perch"][msk], y[msk], groups[msk], Z=Z[msk], C=0.05, n_perm=300, seed=42),
                "perch_bg_sub": grouped_cv_auc((D["perch"] - D["perch_bg"])[m_bg], y[m_bg], groups[m_bg], Z=Z[m_bg], C=0.05, n_perm=300, seed=42),
                "form43_resid": grouped_cv_auc(D["form43"][msk], y[msk], groups[msk], Z=Z[msk], C=0.05, n_perm=300, seed=42),
                "iso_caw_bn_resid": grouped_cv_auc(D["iso"][m_iso], y[m_iso], groups[m_iso], Z=Z[m_iso], C=0.05, n_perm=300, seed=42),
            }
        results["secondary_s1_food_announcement_subsets"] = s1_out
        st.update(1, total=4, extra="S2 backbones")

        # --- Secondary S2: Alternative backbones, phase/BG audits, call-type shifts ---
        bgbm = D["has_bg_bn"]
        im = D["has_iso"]
        ct_keys = sorted(v_rows[0][3]["focal_window"].get("call_type_probs", {}).keys())
        ct_shifts = {}
        for ck in ct_keys:
            v1 = [r[3]["focal_window"]["call_type_probs"].get(ck, 0.0) for r in v_rows if r[4] == 1]
            v0 = [r[3]["focal_window"]["call_type_probs"].get(ck, 0.0) for r in v_rows if r[4] == 0]
            _, mp = mannwhitneyu(v1, v0, alternative="two-sided")
            ct_shifts[ck] = {"food_mean": round(float(np.mean(v1)), 4), "nonfood_mean": round(float(np.mean(v0)), 4), "mwu_p": round(float(mp), 4)}
        for mname in ("p_several", "caw_rate", "duty_u", "snr_db"):
            v1 = [r[3]["focal_window"][mname] for r in v_rows if r[4] == 1]
            v0 = [r[3]["focal_window"][mname] for r in v_rows if r[4] == 0]
            _, mp = mannwhitneyu(v1, v0, alternative="two-sided")
            ct_shifts[mname] = {"food_med": round(float(np.median(v1)), 4), "nonfood_med": round(float(np.median(v0)), 4), "mwu_p": round(float(mp), 4)}

        results["secondary_s2_backbones_and_calltypes"] = {
            "birdnet_3s_resid": grouped_cv_auc(D["bn"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42),
            "birdnet_3s_bg_probe": grouped_cv_auc(D["bn"][bgbm], y[bgbm], groups[bgbm], Z=None, C=0.05, n_perm=300, seed=42, X_eval_alt=D["bn_bg"][bgbm]),
            "birdnet_3s_bg_sub": grouped_cv_auc((D["bn"] - D["bn_bg"])[bgbm], y[bgbm], groups[bgbm], Z=Z[bgbm], C=0.05, n_perm=300, seed=42),
            "birdnet_isolated_caw_resid": grouped_cv_auc(D["iso"][im], y[im], groups[im], Z=Z[im], C=0.05, n_perm=400, seed=42),
            "caw44_resid": grouped_cv_auc(D["caw44"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42),
            "calltype_and_intensity_shifts": ct_shifts,
        }
        st.update(2, total=4, extra="S3 archive")

        # --- Secondary S3: Within-archive (0102 + 0110) Perch 2.0, CrowGPT b4, BirdNET ---
        s3 = {}
        for tag, sub in [
            ("pooled_food_vs_roost_flight", arch_nonpred),
            ("pooled_food_vs_all_adult", arch_all_ad),
            ("0102_food_vs_roost_flight", [r for r in arch_nonpred if r["domain"] == "0102_archive"]),
        ]:
            ys = np.array([1 if r["context"] == "food_foraging" else 0 for r in sub], dtype=np.int32)
            gs = np.array([r["group"] for r in sub])
            Zs = np.array([[r["p_several"]] for r in sub], dtype=np.float32)
            cg_ok = [i for i, r in enumerate(sub) if r["crowgpt_b4"] is not None]
            s3[tag] = {
                "perch_resid": grouped_cv_auc(np.stack([r["perch"] for r in sub]), ys, gs, Z=Zs, C=0.05, n_perm=300, seed=42),
                "perch_raw": grouped_cv_auc(np.stack([r["perch"] for r in sub]), ys, gs, Z=None, C=0.05, n_perm=200, seed=42),
                "birdnet_resid": grouped_cv_auc(np.stack([r["birdnet"] for r in sub]), ys, gs, Z=Zs, C=0.05, n_perm=300, seed=42),
                "crowgpt_b4_resid": grouped_cv_auc(np.stack([sub[i]["crowgpt_b4"] for i in cg_ok]), ys[cg_ok], gs[cg_ok], Z=Zs[cg_ok], C=0.05, n_perm=300, seed=42),
                "crowd_only": grouped_cv_auc(Zs, ys, gs, Z=None, C=0.1, n_perm=100, seed=42),
            }

        # Zero-shot 0102 -> 0110 transfer (Perch 2.0, CrowGPT b4, BirdNET) on food vs roost+flight
        tr_02 = [r for r in arch_nonpred if r["domain"] == "0102_archive"]
        te_10 = [r for r in arch_nonpred if r["domain"] == "0110_outside"]
        y02 = np.array([1 if r["context"] == "food_foraging" else 0 for r in tr_02], dtype=np.int32)
        y10 = np.array([1 if r["context"] == "food_foraging" else 0 for r in te_10], dtype=np.int32)
        g10 = np.array([r["group"] for r in te_10])
        z02 = np.array([[r["p_several"]] for r in tr_02], dtype=np.float32)
        z10 = np.array([[r["p_several"]] for r in te_10], dtype=np.float32)
        h_p02 = fit_frozen_head(np.stack([r["perch"] for r in tr_02]), y02, Z=z02, C=0.05)
        h_b02 = fit_frozen_head(np.stack([r["birdnet"] for r in tr_02]), y02, Z=z02, C=0.05)
        tr_cg = [r for r in tr_02 if r["crowgpt_b4"] is not None]
        te_cg = [r for r in te_10 if r["crowgpt_b4"] is not None]
        h_c02 = fit_frozen_head(
            np.stack([r["crowgpt_b4"] for r in tr_cg]),
            np.array([1 if r["context"] == "food_foraging" else 0 for r in tr_cg]),
            Z=np.array([[r["p_several"]] for r in tr_cg], dtype=np.float32),
            C=0.05,
        )
        s3["zeroshot_0102_to_0110_food_vs_roost_flight"] = {
            "perch_resid": zero_shot_score(h_p02(np.stack([r["perch"] for r in te_10]), z10), y10, g10),
            "birdnet_resid": zero_shot_score(h_b02(np.stack([r["birdnet"] for r in te_10]), z10), y10, g10),
            "crowgpt_b4_resid": zero_shot_score(
                h_c02(np.stack([r["crowgpt_b4"] for r in te_cg]), np.array([[r["p_several"]] for r in te_cg], dtype=np.float32)),
                np.array([1 if r["context"] == "food_foraging" else 0 for r in te_cg]),
                np.array([r["group"] for r in te_cg]),
            ),
        }
        results["secondary_s3_archive_food"] = s3
        st.update(3, total=4, extra="S4 Poe Family")

        # --- Secondary S4: Ben's Poe Family kept captures ---
        vid_perch_head = fit_frozen_head(D["perch_mean"], y, Z=None, C=0.05)
        cap_groups = defaultdict(list)
        for sid, emb in perch_map.items():
            if sid.startswith("cap:"):
                cid = int(sid.split(":")[1])
                cap_groups[cid].append(emb)
        if cap_groups and FIELD_DB.exists():
            con = sqlite3.connect(f"file:{FIELD_DB}?mode=ro", uri=True)
            meta_caps = {
                row[0]: (row[1] or "", row[2] or "")
                for row in con.execute("SELECT id, behavior_guess, notes FROM captures WHERE keep = 1").fetchall()
            }
            con.close()
            cap_scores = []
            for cid in sorted(cap_groups):
                emb = np.mean(cap_groups[cid], axis=0, keepdims=True)
                s_arch = float(frozen_arch_perch_raw(emb, None)[0])
                s_vid = float(vid_perch_head(emb, None)[0])
                bg, nt = meta_caps.get(cid, ("", ""))
                cap_scores.append({
                    "capture_id": cid,
                    "n_windows": len(cap_groups[cid]),
                    "archive_food_logit": round(s_arch, 3),
                    "video_food_logit": round(s_vid, 3),
                    "behavior_guess": bg[:90],
                })
            cap_scores.sort(key=lambda x: x["archive_food_logit"], reverse=True)
            pos_ids = {69, 94, 95, 96, 97, 100, 114, 115}
            neg_ids = {87, 88, 89, 102, 103, 113, 154}
            sub_c = [c for c in cap_scores if c["capture_id"] in pos_ids or c["capture_id"] in neg_ids]
            yc = np.array([1 if c["capture_id"] in pos_ids else 0 for c in sub_c])
            s4_arch_auc = round(float(roc_auc_score(yc, [c["archive_food_logit"] for c in sub_c])), 4) if len(np.unique(yc)) == 2 else None
            s4_vid_auc = round(float(roc_auc_score(yc, [c["video_food_logit"] for c in sub_c])), 4) if len(np.unique(yc)) == 2 else None
            results["secondary_s4_poe_family_captures"] = {
                "n_pos_feeding_peanut": int(yc.sum()),
                "n_neg_stranger_ordinary": int((1 - yc).sum()),
                "archive_food_head_auc": s4_arch_auc,
                "video_food_head_auc": s4_vid_auc,
                "captures": cap_scores,
            }
        st.update(4, total=4, extra="done")

    with run.stage("save") as st:
        (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
        st.update(1, total=1, extra="saved results.json")
    run.note(f"P1={p1_main.get('auc')} P2={p2_main.get('auc')} P3={p3_form.get('auc')}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
