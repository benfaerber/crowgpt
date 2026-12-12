"""Experiment 0128 step 4 (CPU): pre-registered single-shot three-domain
evaluation of flying vs. perched caller acoustics (caw duration, SNR-invariant
FWHM, timbre-free prosody_15d + bout_syntax_28d, isolated-caw BirdNET, Perch
2.0 + BG/sky audits, cross-species zero-shot transfer, and archive->video
zero-shot transfer).

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0128-flying-vs-perched-caller/eval.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE_126 = DATA_DIR / "experiments" / "0126-video-summon-call"
CACHE_128 = DATA_DIR / "experiments" / "0128-flying-vs-perched"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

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


def _resid_fit_apply(X_tr: np.ndarray, X_te: np.ndarray, Z_tr: np.ndarray, Z_te: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if Z_tr is None or Z_tr.size == 0 or Z_tr.shape[1] == 0:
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


def scalar_shorter_test(
    val: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    Z: np.ndarray | None = None,
    n_perm: int = 1000,
    seed: int = 42,
) -> dict:
    """Test H1: flying (y=1) < perched (y=0) on a scalar (e.g. caw_dur_s, caw_fwhm_s),
    both raw and covariate-residualised, with observer-grouped permutation p."""
    n1, n0 = int(np.sum(y == 1)), int(np.sum(y == 0))
    if n1 < 5 or n0 < 5:
        return {"n_fly": n1, "n_perch": n0, "note": "insufficient n"}
    v1_raw, v0_raw = val[y == 1], val[y == 0]
    psd_raw = float(np.sqrt(0.5 * (np.var(v1_raw) + np.var(v0_raw)) + 1e-12))
    smd_raw = float((np.mean(v1_raw) - np.mean(v0_raw)) / psd_raw)
    _, mwu_p_raw = mannwhitneyu(v1_raw, v0_raw, alternative="less")

    # Residualise Z across full sample (linear projection, independent of y!)
    if Z is not None and Z.size > 0:
        res_v, _ = _resid_fit_apply(val[:, None], val[:, None], Z, Z)
        rv = res_v[:, 0]
    else:
        rv = val.copy()
    v1, v0 = rv[y == 1], rv[y == 0]
    diff_obs = float(np.mean(v1) - np.mean(v0))
    psd = float(np.sqrt(0.5 * (np.var(v1) + np.var(v0)) + 1e-12))
    smd_res = float(diff_obs / psd)
    auc_short = float(roc_auc_score(y, -rv))

    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    g_lab = np.array([int(np.round(np.mean(y[g_idxs[g]]))) for g in uniq_g])

    le_cnt, valid = 0, 0
    for _ in range(n_perm):
        pgl = rng.permutation(g_lab)
        yp = np.zeros_like(y)
        for g, gl in zip(uniq_g, pgl):
            yp[g_idxs[g]] = gl
        if np.sum(yp == 1) < 2 or np.sum(yp == 0) < 2:
            continue
        valid += 1
        d = float(np.mean(rv[yp == 1]) - np.mean(rv[yp == 0]))
        if d <= diff_obs + 1e-12:
            le_cnt += 1
    p_one = float((le_cnt + 1) / (valid + 1)) if valid > 0 else 1.0

    # Observer-resampled 95% CI on raw delta (ms) and residualised SMD
    boots_ms, boots_smd = [], []
    for _ in range(1000):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_idxs[g] for g in bg])
        yb = y[idxs]
        if np.sum(yb == 1) < 2 or np.sum(yb == 0) < 2:
            continue
        boots_ms.append(float((np.mean(val[idxs][yb == 1]) - np.mean(val[idxs][yb == 0])) * 1000.0))
        r1, r0 = rv[idxs][yb == 1], rv[idxs][yb == 0]
        ps = float(np.sqrt(0.5 * (np.var(r1) + np.var(r0)) + 1e-12))
        boots_smd.append(float((np.mean(r1) - np.mean(r0)) / ps))

    return {
        "n_fly": n1,
        "n_perch": n0,
        "n_obs_fly": len(set(groups[y == 1].tolist())),
        "n_obs_perch": len(set(groups[y == 0].tolist())),
        "fly_med_ms": round(float(np.median(v1_raw) * 1000.0), 1),
        "perch_med_ms": round(float(np.median(v0_raw) * 1000.0), 1),
        "fly_mean_ms": round(float(np.mean(v1_raw) * 1000.0), 1),
        "perch_mean_ms": round(float(np.mean(v0_raw) * 1000.0), 1),
        "raw_delta_ms": round(float((np.mean(v1_raw) - np.mean(v0_raw)) * 1000.0), 1),
        "raw_delta_ms_ci95": [round(float(np.percentile(boots_ms, 2.5)), 1), round(float(np.percentile(boots_ms, 97.5)), 1)],
        "raw_smd": round(smd_raw, 3),
        "raw_mwu_p_less": round(float(mwu_p_raw), 4),
        "resid_delta_ms": round(diff_obs * 1000.0, 1),
        "resid_smd": round(smd_res, 3),
        "resid_smd_ci95": [round(float(np.percentile(boots_smd, 2.5)), 3), round(float(np.percentile(boots_smd, 97.5)), 3)],
        "resid_auc_shorter": round(auc_short, 4),
        "resid_perm_p_less": round(p_one, 4),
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
    n_pos, n_neg = int(np.sum(y == 1)), int(np.sum(y == 0))
    n_gp, n_gn = len(set(groups[y == 1].tolist())), len(set(groups[y == 0].tolist()))
    n_splits = min(5, n_gp, n_gn)
    if n_pos < 5 or n_neg < 5 or n_splits < 2:
        return {"n_pos": n_pos, "n_neg": n_neg, "n_groups_pos": n_gp, "n_groups_neg": n_gn, "auc": None, "p_perm": None, "ci95": None}

    def _fit_oof(target_y: np.ndarray) -> np.ndarray | None:
        sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        oof = np.full(len(target_y), np.nan, dtype=np.float64)
        for tr, te in sgkf.split(X, target_y, groups):
            if len(np.unique(target_y[tr])) < 2:
                return None
            Xtr, Xte = X[tr], (X_eval_alt[te] if X_eval_alt is not None else X[te])
            if Z is not None:
                Xtr, Xte = _resid_fit_apply(Xtr, Xte, Z[tr], Z[te])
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
    g_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    g_lab = np.array([int(np.round(np.mean(y[g_idxs[g]]))) for g in uniq_g])

    ge_cnt, valid = 0, 0
    for _ in range(n_perm):
        pgl = rng.permutation(g_lab)
        yp = np.zeros_like(y)
        for g, gl in zip(uniq_g, pgl):
            yp[g_idxs[g]] = gl
        if len(np.unique(yp)) < 2:
            continue
        poof = _fit_oof(yp)
        if poof is None:
            continue
        valid += 1
        if float(roc_auc_score(yp, poof)) >= auc - 1e-12:
            ge_cnt += 1
    p_perm = float((ge_cnt + 1) / (valid + 1)) if valid > 0 else None

    boots = []
    for _ in range(n_boot):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_idxs[g] for g in bg])
        if len(np.unique(y[idxs])) < 2:
            continue
        boots.append(float(roc_auc_score(y[idxs], oof[idxs])))
    ci95 = [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None

    return {
        "n_pos": n_pos, "n_neg": n_neg,
        "n_groups_pos": n_gp, "n_groups_neg": n_gn, "n_splits": n_splits,
        "auc": round(auc, 4), "p_perm": round(p_perm, 4) if p_perm is not None else None,
        "ci95": ci95,
    }


def fit_frozen_head(X: np.ndarray, y: np.ndarray, Z: np.ndarray | None = None, C: float = 0.05):
    z_mu = z_sd = x_mu = W = None
    Xf = X
    if Z is not None and Z.size > 0:
        z_mu = Z.mean(axis=0, keepdims=True)
        z_sd = Z.std(axis=0, keepdims=True)
        z_sd = np.where(z_sd < 1e-8, 1.0, z_sd)
        Zt = (Z - z_mu) / z_sd
        x_mu = X.mean(axis=0, keepdims=True)
        Xc = X - x_mu
        W = np.linalg.solve(Zt.T @ Zt + np.eye(Zt.shape[1], dtype=np.float64), Zt.T @ Xc)
        Xf = Xc - Zt @ W
    sc = StandardScaler().fit(Xf)
    clf = LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=2000).fit(sc.transform(Xf), y)

    def _predict(Xn: np.ndarray, Zn: np.ndarray | None = None) -> np.ndarray:
        Xm = Xn
        if W is not None and Zn is not None:
            Znt = (Zn - z_mu) / z_sd
            Xm = (Xn - x_mu) - Znt @ W
        return clf.decision_function(sc.transform(Xm))

    return _predict


def zero_shot_score(scores: np.ndarray, y: np.ndarray, groups: np.ndarray, n_boot: int = 1000, seed: int = 42) -> dict:
    n1, n0 = int(np.sum(y == 1)), int(np.sum(y == 0))
    if n1 < 5 or n0 < 5:
        return {"n_pos": n1, "n_neg": n0, "auc": None}
    auc = float(roc_auc_score(y, scores))
    _, mp = mannwhitneyu(scores[y == 1], scores[y == 0], alternative="two-sided")
    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    boots = []
    for _ in range(n_boot):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_idxs[g] for g in bg])
        if len(np.unique(y[idxs])) < 2:
            continue
        boots.append(float(roc_auc_score(y[idxs], scores[idxs])))
    ci95 = [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None
    return {
        "n_pos": n1, "n_neg": n0,
        "n_groups_pos": len(set(groups[y == 1].tolist())),
        "n_groups_neg": len(set(groups[y == 0].tolist())),
        "auc": round(auc, 4), "mwu_p": round(float(mp), 4), "ci95": ci95,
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


def _pack_archive(recs: list[dict], npz) -> dict:
    keys = [r["key"] for r in recs]
    y = np.array([1 if r["label"] == "flying" else 0 for r in recs], dtype=np.int32)
    groups = np.array([r["observer"] for r in recs])
    Z = np.array([[r["p_several_mean"], r["snr_db_mean"], r["crow_rms_db_mean"]] for r in recs], dtype=np.float32)
    sps = [r["slug"] for r in recs]
    sp_u = sorted(set(sps))
    Z_sp = np.column_stack([Z, np.array([[1.0 if s == u else 0.0 for u in sp_u] for s in sps], dtype=np.float32)])
    caw44 = np.stack([npz[f"{k}:caw_44d"] for k in keys])
    pros15 = caw44[:, :15]
    bout28 = np.stack([npz[f"{k}:bout_28d"] for k in keys])
    form43 = np.concatenate([pros15, bout28], axis=1)
    bn = np.stack([npz[f"{k}:bn_mean"] for k in keys])
    iso = np.stack([npz[f"{k}:iso_emb"] for k in keys])
    has_iso = np.array([bool(r["has_iso_caw_emb"]) for r in recs])
    dur_med = np.array([r["caw_dur_med_s"] for r in recs], dtype=np.float64)
    fwhm_med = np.array([r["caw_fwhm_med_s"] for r in recs], dtype=np.float64)
    p_flight = np.array([r["p_flight_call"] for r in recs], dtype=np.float64)
    return {
        "y": y, "groups": groups, "Z": Z, "Z_sp": Z_sp,
        "caw44": caw44, "pros15": pros15, "bout28": bout28, "form43": form43,
        "bn": bn, "iso": iso, "has_iso": has_iso,
        "dur_med": dur_med, "fwhm_med": fwhm_med, "p_flight": p_flight,
    }


def _top_smds(X: np.ndarray, y: np.ndarray, names: list[str], top_k: int = 12) -> list[dict]:
    out = []
    for i, nm in enumerate(names):
        a, b = X[y == 1, i], X[y == 0, i]
        psd = float(np.sqrt(0.5 * (np.var(a) + np.var(b)) + 1e-12))
        smd = float((np.mean(a) - np.mean(b)) / psd)
        _, mp = mannwhitneyu(a, b, alternative="two-sided")
        out.append({
            "feature": nm,
            "fly_med": round(float(np.median(a)), 4),
            "perch_med": round(float(np.median(b)), 4),
            "smd": round(smd, 3),
            "mwu_p": round(float(mp), 4),
        })
    out.sort(key=lambda x: abs(x["smd"]), reverse=True)
    return out[:top_k]


def main():
    run = Run("0128 — flying vs perched 3-domain evaluation", stages=["domain_a", "domain_b", "domain_c", "secondaries", "save"])

    arch_recs = json.loads((CACHE_128 / "archive_records.json").read_text())
    arch_npz = np.load(CACHE_128 / "archive_features.npz")

    labels_path = HERE / "labels.json"
    labels = json.loads(labels_path.read_text())
    audio_vid = {r["key"]: r for r in json.loads((CACHE_126 / "audio_records.json").read_text())}
    vid_feat = np.load(CACHE_126 / "audio_features.npz")
    vid_fwhm = json.loads((CACHE_128 / "video_fwhm.json").read_text())
    vid_pnpz = np.load(CACHE_128 / "video_perch.npz")
    vid_pmap = {sid: emb.astype(np.float32) for sid, emb in zip(vid_pnpz["ids"].tolist(), vid_pnpz["embeddings"])}

    results = {
        "readme_sha256": _sha256(HERE / "README.md"),
        "labels_sha256": _sha256(labels_path),
    }

    fnames = list(PROSODY_NAMES) + list(BOUT_NAMES)

    # --- PRIMARY 1: Domain A (American Crow archives) ---
    dom_a = [r for r in arch_recs if r["domain"] == "A_american_crow"]
    DA = _pack_archive(dom_a, arch_npz)
    with run.stage("domain_a") as st:
        st.update(0, total=5, extra="duration + form43")
        p1_dur = scalar_shorter_test(DA["dur_med"], DA["y"], DA["groups"], Z=DA["Z"], n_perm=1000, seed=42)
        p1_fwhm = scalar_shorter_test(DA["fwhm_med"], DA["y"], DA["groups"], Z=DA["Z"], n_perm=1000, seed=42)
        st.update(1, total=5, extra=f"dur d={p1_dur.get('raw_delta_ms')}ms")
        p1_form = grouped_cv_auc(DA["form43"], DA["y"], DA["groups"], Z=DA["Z"], C=0.05, n_perm=400, seed=42)
        p1_pros = grouped_cv_auc(DA["pros15"], DA["y"], DA["groups"], Z=DA["Z"], C=0.05, n_perm=400, seed=42)
        p1_bout = grouped_cv_auc(DA["bout28"], DA["y"], DA["groups"], Z=DA["Z"], C=0.05, n_perm=400, seed=42)
        st.update(3, total=5, extra=f"form43={p1_form.get('auc')}")
        p1_iso = grouped_cv_auc(DA["iso"][DA["has_iso"]], DA["y"][DA["has_iso"]], DA["groups"][DA["has_iso"]], Z=DA["Z"][DA["has_iso"]], C=0.05, n_perm=300, seed=42)
        p1_bn = grouped_cv_auc(DA["bn"], DA["y"], DA["groups"], Z=DA["Z"], C=0.05, n_perm=300, seed=42)
        p1_nuis = grouped_cv_auc(DA["Z"], DA["y"], DA["groups"], Z=None, C=0.1, n_perm=200, seed=42)
        # Explicit perched only sensitivity
        exp_m = np.array([(r["label"] == "flying") or bool(r["explicit_perched"]) for r in dom_a])
        p1_dur_exp = scalar_shorter_test(DA["dur_med"][exp_m], DA["y"][exp_m], DA["groups"][exp_m], Z=DA["Z"][exp_m], n_perm=1000, seed=42)
        p1_fwhm_exp = scalar_shorter_test(DA["fwhm_med"][exp_m], DA["y"][exp_m], DA["groups"][exp_m], Z=DA["Z"][exp_m], n_perm=1000, seed=42)
        p1_form_exp = grouped_cv_auc(DA["form43"][exp_m], DA["y"][exp_m], DA["groups"][exp_m], Z=DA["Z"][exp_m], C=0.05, n_perm=300, seed=42)
        st.update(5, total=5, extra="done")

    results["primary1_domain_a_american_crow"] = {
        "caw_dur_shorter": p1_dur,
        "caw_fwhm_shorter": p1_fwhm,
        "form43_resid": p1_form,
        "prosody15_resid": p1_pros,
        "bout28_resid": p1_bout,
        "birdnet_iso_caw_resid": p1_iso,
        "birdnet_3s_resid": p1_bn,
        "nuisance_only": p1_nuis,
        "explicit_perched_only_dur": p1_dur_exp,
        "explicit_perched_only_fwhm": p1_fwhm_exp,
        "explicit_perched_only_form43": p1_form_exp,
        "top_feature_smds": _top_smds(DA["form43"], DA["y"], fnames),
    }

    # --- PRIMARY 2: Domain B (6 non-American Corvus species) ---
    dom_b = [r for r in arch_recs if r["domain"] == "B_other_corvus"]
    DB = _pack_archive(dom_b, arch_npz)
    with run.stage("domain_b") as st:
        st.update(0, total=5, extra="6-species duration + form43")
        p2_dur = scalar_shorter_test(DB["dur_med"], DB["y"], DB["groups"], Z=DB["Z_sp"], n_perm=1000, seed=42)
        p2_fwhm = scalar_shorter_test(DB["fwhm_med"], DB["y"], DB["groups"], Z=DB["Z_sp"], n_perm=1000, seed=42)
        st.update(1, total=5, extra=f"dur d={p2_dur.get('raw_delta_ms')}ms")
        p2_form = grouped_cv_auc(DB["form43"], DB["y"], DB["groups"], Z=DB["Z_sp"], C=0.05, n_perm=400, seed=42)
        p2_pros = grouped_cv_auc(DB["pros15"], DB["y"], DB["groups"], Z=DB["Z_sp"], C=0.05, n_perm=400, seed=42)
        p2_bout = grouped_cv_auc(DB["bout28"], DB["y"], DB["groups"], Z=DB["Z_sp"], C=0.05, n_perm=400, seed=42)
        p2_nuis = grouped_cv_auc(DB["Z_sp"], DB["y"], DB["groups"], Z=None, C=0.1, n_perm=200, seed=42)
        st.update(3, total=5, extra=f"form43={p2_form.get('auc')}")
        # Zero-shot bidirectional transfer: American Crow <-> 6 other Corvus species (form43 & prosody15)
        h_a_form = fit_frozen_head(DA["form43"], DA["y"], Z=DA["Z"], C=0.05)
        h_a_pros = fit_frozen_head(DA["pros15"], DA["y"], Z=DA["Z"], C=0.05)
        h_b_form = fit_frozen_head(DB["form43"], DB["y"], Z=DB["Z"], C=0.05)
        h_b_pros = fit_frozen_head(DB["pros15"], DB["y"], Z=DB["Z"], C=0.05)
        zs_a_to_b_form = zero_shot_score(h_a_form(DB["form43"], DB["Z"]), DB["y"], DB["groups"])
        zs_a_to_b_pros = zero_shot_score(h_a_pros(DB["pros15"], DB["Z"]), DB["y"], DB["groups"])
        zs_b_to_a_form = zero_shot_score(h_b_form(DA["form43"], DA["Z"]), DA["y"], DA["groups"])
        zs_b_to_a_pros = zero_shot_score(h_b_pros(DA["pros15"], DA["Z"]), DA["y"], DA["groups"])
        st.update(5, total=5, extra="done")

    results["primary2_domain_b_other_corvus"] = {
        "caw_dur_shorter": p2_dur,
        "caw_fwhm_shorter": p2_fwhm,
        "form43_resid": p2_form,
        "prosody15_resid": p2_pros,
        "bout28_resid": p2_bout,
        "nuisance_only": p2_nuis,
        "zeroshot_amcrow_to_other_form43": zs_a_to_b_form,
        "zeroshot_amcrow_to_other_prosody15": zs_a_to_b_pros,
        "zeroshot_other_to_amcrow_form43": zs_b_to_a_form,
        "zeroshot_other_to_amcrow_prosody15": zs_b_to_a_pros,
        "top_feature_smds": _top_smds(DB["form43"], DB["y"], fnames),
    }

    # --- PRIMARY 3: Domain C (Blindly visually verified videos) ---
    vid_funnel = Counter()
    v_rows = []
    up_cls = defaultdict(int)
    transitions = []

    for k in sorted(labels):
        lab = labels[k]
        if not lab.get("clean_clip"):
            vid_funnel["excluded_not_clean"] += 1
            continue
        if lab.get("raptor_visible"):
            vid_funnel["excluded_raptor"] += 1
            continue
        if lab.get("juvenile_begging"):
            vid_funnel["excluded_begging"] += 1
            continue
        loc = lab.get("caller_locomotion", "ambiguous")
        vid_funnel[loc] += 1
        if loc == "mixed_transition" and k in vid_fwhm and vid_fwhm[k].get("transition"):
            tr = dict(vid_fwhm[k]["transition"])
            tr["key"] = k
            tr["species"] = audio_vid[k]["top_species"] if k in audio_vid else ""
            transitions.append(tr)
        if loc not in ("flying", "perched"):
            continue
        if k not in audio_vid or k not in vid_fwhm or f"{k}:focal" not in vid_pmap:
            continue
        if vid_fwhm[k]["n_focal_caws"] < 1:
            continue
        yv = 1 if loc == "flying" else 0
        a = audio_vid[k]
        if up_cls[(a["uploader"], yv)] >= 2:
            vid_funnel["excluded_uploader_cap"] += 1
            continue
        up_cls[(a["uploader"], yv)] += 1
        v_rows.append((k, lab, a, vid_fwhm[k], yv))

    results["domain_c_video_funnel"] = dict(vid_funnel)
    sky_ct = Counter((r[4], bool(r[1].get("sky_background"))) for r in v_rows)
    results["domain_c_sky_crosstab"] = {f"y{y}_sky{int(sk)}": n for (y, sk), n in sorted(sky_ct.items())}

    # Pack video arrays
    vkeys = [r[0] for r in v_rows]
    vy = np.array([r[4] for r in v_rows], dtype=np.int32)
    vg = np.array([r[2]["uploader"] for r in v_rows])
    vZ = np.array([[r[2]["focal_window"]["p_several"], r[2]["focal_window"]["snr_db"], r[2]["focal_window"]["crow_rms_db"]] for r in v_rows], dtype=np.float32)
    vsps = [r[2]["top_species"] for r in v_rows]
    vsp_u = sorted(set(vsps))
    vZ_sp = np.column_stack([vZ, np.array([[1.0 if s == u else 0.0 for u in vsp_u] for s in vsps], dtype=np.float32)])
    vcaw44 = np.stack([vid_feat[f"{k}:caw_44d"] for k in vkeys])
    vpros15 = vcaw44[:, :15]
    vbout28 = np.stack([vid_feat[f"{k}:bout_28d"] for k in vkeys])
    vform43 = np.concatenate([vpros15, vbout28], axis=1)
    vdur = np.array([r[3]["caw_dur_med_s"] for r in v_rows], dtype=np.float64)
    vfwhm = np.array([r[3]["caw_fwhm_med_s"] for r in v_rows], dtype=np.float64)
    vbn = np.stack([vid_feat[f"{k}:win_embs"][r[2]["focal_idx"]] for k, r in zip(vkeys, v_rows)])
    viso = np.stack([vid_feat[f"{k}:iso_caw_emb"] for k in vkeys])
    vhas_iso = np.array([bool(r[2].get("has_iso_caw_emb")) for r in v_rows])
    vperch = np.stack([vid_pmap[f"{k}:focal"] for k in vkeys])
    vhas_bgp, vpbg, vhas_bgb, vbbg = [], [], [], []
    for k in vkeys:
        pbgs = [vid_pmap[f"{k}:bg:{i}"] for i in range(6) if f"{k}:bg:{i}" in vid_pmap]
        vhas_bgp.append(bool(pbgs))
        vpbg.append(np.mean(pbgs, axis=0) if pbgs else np.zeros(vperch.shape[1], dtype=np.float32))
        ba = vid_feat[f"{k}:bg_embs"]
        vhas_bgb.append(ba.shape[0] > 0)
        vbbg.append(ba.mean(axis=0) if ba.shape[0] > 0 else np.zeros(1024, dtype=np.float32))
    vhas_bgp = np.array(vhas_bgp)
    vpbg = np.stack(vpbg)
    vhas_bgb = np.array(vhas_bgb)
    vbbg = np.stack(vbbg)
    vsky = np.array([bool(r[1].get("sky_background")) for r in v_rows])
    vam = np.array([bool(r[2]["is_american_crow"]) for r in v_rows])
    vp_flight = np.array([float(r[2]["focal_window"].get("call_type_probs", {}).get("flight call", 0.0)) for r in v_rows])

    # Fit pooled archive timbre-free heads (Domain A + B) for zero-shot transfer to video
    DALL = _pack_archive(arch_recs, arch_npz)
    h_arch_form = fit_frozen_head(DALL["form43"], DALL["y"], Z=DALL["Z"], C=0.05)
    h_arch_pros = fit_frozen_head(DALL["pros15"], DALL["y"], Z=DALL["Z"], C=0.05)
    h_arch_iso = fit_frozen_head(DALL["iso"][DALL["has_iso"]], DALL["y"][DALL["has_iso"]], Z=DALL["Z"][DALL["has_iso"]], C=0.05)

    with run.stage("domain_c") as st:
        st.update(0, total=4, extra="video duration + form43")
        p3_dur = scalar_shorter_test(vdur, vy, vg, Z=vZ_sp, n_perm=1000, seed=42)
        p3_fwhm = scalar_shorter_test(vfwhm, vy, vg, Z=vZ_sp, n_perm=1000, seed=42)
        p3_form = grouped_cv_auc(vform43, vy, vg, Z=vZ_sp, C=0.05, n_perm=400, seed=42)
        p3_pros = grouped_cv_auc(vpros15, vy, vg, Z=vZ_sp, C=0.05, n_perm=400, seed=42)
        p3_bout = grouped_cv_auc(vbout28, vy, vg, Z=vZ_sp, C=0.05, n_perm=400, seed=42)
        st.update(2, total=4, extra=f"form43={p3_form.get('auc')}")
        zs_arch_vid_form = zero_shot_score(h_arch_form(vform43, vZ), vy, vg)
        zs_arch_vid_pros = zero_shot_score(h_arch_pros(vpros15, vZ), vy, vg)
        zs_arch_vid_iso = zero_shot_score(h_arch_iso(viso[vhas_iso], vZ[vhas_iso]), vy[vhas_iso], vg[vhas_iso])
        st.update(4, total=4, extra="done")

    results["primary3_domain_c_video"] = {
        "caw_dur_shorter": p3_dur,
        "caw_fwhm_shorter": p3_fwhm,
        "form43_resid": p3_form,
        "prosody15_resid": p3_pros,
        "bout28_resid": p3_bout,
        "zeroshot_archive_to_video_form43": zs_arch_vid_form,
        "zeroshot_archive_to_video_prosody15": zs_arch_vid_pros,
        "zeroshot_archive_to_video_iso_caw_bn": zs_arch_vid_iso,
        "top_feature_smds": _top_smds(vform43, vy, fnames),
    }

    # Holm-Bonferroni across Primaries 1-3 (both form43 and directional caw_dur_s reported cleanly)
    raw_ps_form = [p1_form.get("p_perm"), p2_form.get("p_perm"), p3_form.get("p_perm")]
    holm_form = holm_bonferroni(raw_ps_form)
    raw_ps_dur = [p1_dur.get("resid_perm_p_less"), p2_dur.get("resid_perm_p_less"), p3_dur.get("resid_perm_p_less")]
    holm_dur = holm_bonferroni(raw_ps_dur)
    results["holm_family_of_3"] = {
        "form43": {
            "primary1_amcrow_archive": {"raw_p": raw_ps_form[0], "holm_p": holm_form[0]},
            "primary2_6species_archive": {"raw_p": raw_ps_form[1], "holm_p": holm_form[1]},
            "primary3_verified_video": {"raw_p": raw_ps_form[2], "holm_p": holm_form[2]},
        },
        "caw_dur_shorter_one_sided": {
            "primary1_amcrow_archive": {"raw_p": raw_ps_dur[0], "holm_p": holm_dur[0]},
            "primary2_6species_archive": {"raw_p": raw_ps_dur[1], "holm_p": holm_dur[1]},
            "primary3_verified_video": {"raw_p": raw_ps_dur[2], "holm_p": holm_dur[2]},
        },
    }

    # --- Secondaries S1-S4 ---
    with run.stage("secondaries") as st:
        st.update(0, total=4, extra="S1 video ladder")
        s1 = {
            "nuisance_only": grouped_cv_auc(vZ, vy, vg, Z=None, C=0.1, n_perm=200, seed=42),
            "caw44_resid": grouped_cv_auc(vcaw44, vy, vg, Z=vZ_sp, C=0.05, n_perm=300, seed=42),
            "birdnet_iso_caw_resid": grouped_cv_auc(viso[vhas_iso], vy[vhas_iso], vg[vhas_iso], Z=vZ_sp[vhas_iso], C=0.05, n_perm=300, seed=42),
            "birdnet_3s_resid": grouped_cv_auc(vbn, vy, vg, Z=vZ_sp, C=0.05, n_perm=300, seed=42),
            "birdnet_3s_bg_probe": grouped_cv_auc(vbn[vhas_bgb], vy[vhas_bgb], vg[vhas_bgb], Z=None, C=0.05, n_perm=200, seed=42, X_eval_alt=vbbg[vhas_bgb]),
            "birdnet_3s_bg_sub": grouped_cv_auc((vbn - vbbg)[vhas_bgb], vy[vhas_bgb], vg[vhas_bgb], Z=vZ_sp[vhas_bgb], C=0.05, n_perm=300, seed=42),
            "perch_resid": grouped_cv_auc(vperch, vy, vg, Z=vZ_sp, C=0.05, n_perm=300, seed=42),
            "perch_raw": grouped_cv_auc(vperch, vy, vg, Z=None, C=0.05, n_perm=200, seed=42),
            "perch_bg_probe": grouped_cv_auc(vperch[vhas_bgp], vy[vhas_bgp], vg[vhas_bgp], Z=None, C=0.05, n_perm=200, seed=42, X_eval_alt=vpbg[vhas_bgp]),
            "perch_bg_only_cv": grouped_cv_auc(vpbg[vhas_bgp], vy[vhas_bgp], vg[vhas_bgp], Z=None, C=0.05, n_perm=200, seed=42),
            "perch_bg_sub": grouped_cv_auc((vperch - vpbg)[vhas_bgp], vy[vhas_bgp], vg[vhas_bgp], Z=vZ_sp[vhas_bgp], C=0.05, n_perm=300, seed=42),
            "non_sky_only_dur": scalar_shorter_test(vdur[~vsky], vy[~vsky], vg[~vsky], Z=vZ[~vsky], n_perm=1000, seed=42),
            "non_sky_only_fwhm": scalar_shorter_test(vfwhm[~vsky], vy[~vsky], vg[~vsky], Z=vZ[~vsky], n_perm=1000, seed=42),
            "non_sky_only_form43": grouped_cv_auc(vform43[~vsky], vy[~vsky], vg[~vsky], Z=vZ[~vsky], C=0.05, n_perm=300, seed=42),
            "american_crow_only_dur": scalar_shorter_test(vdur[vam], vy[vam], vg[vam], Z=vZ[vam], n_perm=1000, seed=42),
            "american_crow_only_form43": grouped_cv_auc(vform43[vam], vy[vam], vg[vam], Z=vZ[vam], C=0.05, n_perm=300, seed=42),
        }
        results["secondary_s1_video_ladder"] = s1
        st.update(1, total=4, extra="S2 7-species table")

        # S2: Per-species breakdown across all 7 Corvus species
        s2 = {}
        for slug in sorted({r["slug"] for r in arch_recs}):
            sub = [r for r in arch_recs if r["slug"] == slug]
            Ds = _pack_archive(sub, arch_npz)
            s2[slug] = {
                "caw_dur": scalar_shorter_test(Ds["dur_med"], Ds["y"], Ds["groups"], Z=Ds["Z"], n_perm=500, seed=42),
                "caw_fwhm": scalar_shorter_test(Ds["fwhm_med"], Ds["y"], Ds["groups"], Z=Ds["Z"], n_perm=500, seed=42),
                "form43_resid": grouped_cv_auc(Ds["form43"], Ds["y"], Ds["groups"], Z=Ds["Z"], C=0.05, n_perm=200, seed=42),
                "f0_fly_med": round(float(np.median(Ds["pros15"][Ds["y"] == 1, 3])), 1) if np.any(Ds["y"] == 1) else None,
                "f0_perch_med": round(float(np.median(Ds["pros15"][Ds["y"] == 0, 3])), 1) if np.any(Ds["y"] == 0) else None,
            }
        results["secondary_s2_per_species"] = s2
        st.update(2, total=4, extra="S3 transitions")

        # S3: Within-clip mixed transitions
        results["secondary_s3_within_clip_transitions"] = transitions
        st.update(3, total=4, extra="S4 existing flight-call head")

        # S4: Existing analyzer flight-call head recall/AUC
        s4 = {
            "domain_a_american_crow": {
                "auc": round(float(roc_auc_score(DA["y"], DA["p_flight"])), 4),
                "fly_mean_p": round(float(np.mean(DA["p_flight"][DA["y"] == 1])), 4),
                "perch_mean_p": round(float(np.mean(DA["p_flight"][DA["y"] == 0])), 4),
                "fly_frac_ge_0.5": round(float(np.mean(DA["p_flight"][DA["y"] == 1] >= 0.5)), 4),
                "perch_frac_ge_0.5": round(float(np.mean(DA["p_flight"][DA["y"] == 0] >= 0.5)), 4),
            },
            "domain_c_video_amcrow": {
                "auc": round(float(roc_auc_score(vy[vam], vp_flight[vam])), 4) if len(np.unique(vy[vam])) == 2 else None,
                "fly_mean_p": round(float(np.mean(vp_flight[vam & (vy == 1)])), 4) if np.any(vam & (vy == 1)) else None,
                "perch_mean_p": round(float(np.mean(vp_flight[vam & (vy == 0)])), 4) if np.any(vam & (vy == 0)) else None,
                "fly_frac_ge_0.5": round(float(np.mean(vp_flight[vam & (vy == 1)] >= 0.5)), 4) if np.any(vam & (vy == 1)) else None,
            },
        }
        results["secondary_s4_existing_flight_head"] = s4
        st.update(4, total=4, extra="done")

    with run.stage("save") as st:
        (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
        st.update(1, total=1, extra="saved results.json")
    run.note(f"P1 form43={p1_form.get('auc')} dur={p1_dur.get('raw_delta_ms')}ms | P2={p2_form.get('auc')} | P3={p3_form.get('auc')}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
