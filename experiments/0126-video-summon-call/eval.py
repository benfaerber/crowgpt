"""Experiment 0126 step 5 (CPU): pre-registered single-shot evaluation of
Primary 1 (lag asymmetry across all camera-stable low-crowd Corvus clips),
Primary 2 (Perch 2.0 on blindly verified arrival vs. stationary + confound audits),
Primary 3 (timbre-free prosody_15d + bout_syntax_28d), and Secondaries S1-S4.

Usage:
    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0126-video-summon-call/eval.py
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
from scipy.stats import mannwhitneyu, spearmanr, wilcoxon
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA_DIR / "experiments" / "0126-video-summon-call"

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
    z_sc = StandardScaler().fit(Z_tr)
    Zt_tr = z_sc.transform(Z_tr)
    Zt_te = z_sc.transform(Z_te)
    reg = Ridge(alpha=1.0).fit(Zt_tr, X_tr)
    return X_tr - reg.predict(Zt_tr), X_te - reg.predict(Zt_te)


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
    """5-fold StratifiedGroupKFold with optional in-fold covariate residualisation,
    group-level permutation p-value, and group-resampled 95% bootstrap CI.
    If X_eval_alt is given, trains on X and evaluates on X_eval_alt (e.g. bg audit)."""
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    n_g_pos = len(set(groups[y == 1].tolist()))
    n_g_neg = len(set(groups[y == 0].tolist()))
    n_splits = min(5, n_g_pos, n_g_neg)
    if n_pos < 5 or n_neg < 5 or n_splits < 2:
        return {
            "n_pos": n_pos, "n_neg": n_neg,
            "n_groups_pos": n_g_pos, "n_groups_neg": n_g_neg,
            "auc": None, "p_perm": None, "ci95": None, "note": "insufficient n/groups",
        }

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
        if np.isnan(oof).any():
            return None
        return oof

    oof = _fit_oof(y)
    if oof is None:
        return {"n_pos": n_pos, "n_neg": n_neg, "auc": None, "note": "degenerate fold"}
    auc = float(roc_auc_score(y, oof))

    # Group-level permutation test (permute labels at unique group level)
    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    # Map each group to its majority label (for clean group-level shuffle)
    g_to_idxs = {g: np.flatnonzero(groups == g) for g in uniq_g}
    g_labels = np.array([int(np.round(np.mean(y[g_to_idxs[g]]))) for g in uniq_g])

    ge_cnt = 0
    valid_perm = 0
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

    # Group-resampled bootstrap 95% CI on OOF scores
    boot_aucs = []
    for _ in range(n_boot):
        bg = rng.choice(uniq_g, size=len(uniq_g), replace=True)
        idxs = np.concatenate([g_to_idxs[g] for g in bg])
        yb = y[idxs]
        if len(np.unique(yb)) < 2:
            continue
        boot_aucs.append(float(roc_auc_score(yb, oof[idxs])))
    ci95 = [round(float(np.percentile(boot_aucs, 2.5)), 4), round(float(np.percentile(boot_aucs, 97.5)), 4)] if boot_aucs else None

    return {
        "n_pos": n_pos,
        "n_neg": n_neg,
        "n_groups_pos": n_g_pos,
        "n_groups_neg": n_g_neg,
        "n_splits": n_splits,
        "auc": round(auc, 4),
        "p_perm": round(p_perm, 4) if p_perm is not None else None,
        "ci95": ci95,
        "oof_scores": [round(float(v), 4) for v in oof],
    }


def holm_bonferroni(pvals: list[float | None]) -> list[float | None]:
    valid = [(i, p) for i, p in enumerate(pvals) if p is not None]
    m = len(valid)
    out: list[float | None] = [None] * len(pvals)
    if m == 0:
        return out
    valid.sort(key=lambda x: x[1])
    running_max = 0.0
    for rank, (idx, p) in enumerate(valid):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        out[idx] = round(running_max, 4)
    return out


def eval_primary1_lag_asymmetry(audio_map: dict, vision_map: dict) -> dict:
    """Primary 1: Time-locked call -> visual arrival lag asymmetry across ALL
    camera-stable low-crowd Corvus clips (1 clip per uploader by sorted key)."""
    seen_up = set()
    clips = []
    for k in sorted(vision_map):
        v = vision_map[k]
        a = audio_map.get(k)
        if not v.get("ok") or not a:
            continue
        if not a.get("focal_low_crowd") or a.get("has_raptor"):
            continue
        frames = v["frames"]
        n_f = len(frames)
        tc = int(round(float(a["t_call"])))
        if tc < 4 or (n_f - 1 - tc) < 10:
            continue
        # Zero jump cuts in [tc - 4, tc + 10]
        span = frames[tc - 4 : tc + 11]
        if any(f["is_cut"] for f in span):
            continue
        if a["uploader"] in seen_up:
            continue
        seen_up.add(a["uploader"])
        clips.append((k, a, frames, tc))

    if not clips:
        return {"n_clips": 0, "note": "no eligible clips"}

    diffs_n = []
    diffs_new = []
    diffs_area = []
    diffs_mot = []
    lag_curve_n = {tau: [] for tau in range(-4, 11)}
    lag_curve_new = {tau: [] for tau in range(-4, 11)}

    for k, a, frames, tc in clips:
        pre = frames[tc - 4 : tc]  # -4, -3, -2, -1
        post = frames[tc + 1 : tc + 11]  # +1 .. +10
        pre_n = float(np.mean([f["n_birds"] for f in pre]))
        post_n = float(np.mean([f["n_birds"] for f in post]))
        diffs_n.append(post_n - pre_n)
        diffs_new.append(float(np.mean([f["new_birds"] for f in post])) - float(np.mean([f["new_birds"] for f in pre])))
        diffs_area.append(float(np.mean([f["bird_area"] for f in post])) - float(np.mean([f["bird_area"] for f in pre])))
        diffs_mot.append(float(np.mean([f["crow_motion"] for f in post])) - float(np.mean([f["crow_motion"] for f in pre])))
        for tau in range(-4, 11):
            lag_curve_n[tau].append(frames[tc + tau]["n_birds"] - pre_n)
            lag_curve_new[tau].append(frames[tc + tau]["new_birds"])

    diffs_n_arr = np.asarray(diffs_n, dtype=np.float64)
    diffs_new_arr = np.asarray(diffs_new, dtype=np.float64)
    obs_mean_n = float(np.mean(diffs_n_arr))
    obs_med_n = float(np.median(diffs_n_arr))

    # Wilcoxon signed-rank against 0 (two-sided)
    nz = diffs_n_arr[np.abs(diffs_n_arr) > 1e-9]
    w_p = float(wilcoxon(nz).pvalue) if len(nz) >= 5 else 1.0

    # Within-clip random-timestamp permutation null (1000 perms)
    rng = np.random.default_rng(42)
    null_means_n = []
    null_means_new = []
    # Precompute valid random t indices per clip (no cut in [t-4, t+10])
    valid_ts = []
    for k, a, frames, tc in clips:
        n_f = len(frames)
        cands = [t for t in range(4, n_f - 10) if not any(f["is_cut"] for f in frames[t - 4 : t + 11])]
        valid_ts.append(cands if cands else [tc])

    for _ in range(1000):
        sn = []
        snew = []
        for (k, a, frames, tc), cands in zip(clips, valid_ts):
            rt = cands[int(rng.integers(0, len(cands)))]
            pre = frames[rt - 4 : rt]
            post = frames[rt + 1 : rt + 11]
            sn.append(float(np.mean([f["n_birds"] for f in post])) - float(np.mean([f["n_birds"] for f in pre])))
            snew.append(float(np.mean([f["new_birds"] for f in post])) - float(np.mean([f["new_birds"] for f in pre])))
        null_means_n.append(float(np.mean(sn)))
        null_means_new.append(float(np.mean(snew)))

    null_n_arr = np.asarray(null_means_n)
    null_new_arr = np.asarray(null_means_new)
    obs_mean_new = float(np.mean(diffs_new_arr))
    p_shuf_n = float((np.sum(null_n_arr >= obs_mean_n) + 1) / (len(null_n_arr) + 1))
    p_shuf_new = float((np.sum(null_new_arr >= obs_mean_new) + 1) / (len(null_new_arr) + 1))

    # Also check ALL clips with t_call >= 0 (including calls near start t=0..3, comparing post vs [0..tc])
    all_seen_up = set()
    all_diffs = []
    for k in sorted(vision_map):
        v = vision_map[k]
        a = audio_map.get(k)
        if not v.get("ok") or not a or not a.get("focal_low_crowd") or a.get("has_raptor"):
            continue
        if not v["summary"].get("stable_post") or a["uploader"] in all_seen_up:
            continue
        all_seen_up.add(a["uploader"])
        all_diffs.append(v["summary"]["delta_mean_birds"])
    all_diffs_arr = np.asarray(all_diffs, dtype=np.float64)
    all_nz = all_diffs_arr[np.abs(all_diffs_arr) > 1e-9]
    all_wp = float(wilcoxon(all_nz).pvalue) if len(all_nz) >= 5 else 1.0

    return {
        "n_independent_uploaders": len(clips),
        "mean_delta_n_birds": round(obs_mean_n, 4),
        "median_delta_n_birds": round(obs_med_n, 4),
        "frac_positive_delta_n": round(float(np.mean(diffs_n_arr > 0)), 4),
        "frac_negative_delta_n": round(float(np.mean(diffs_n_arr < 0)), 4),
        "wilcoxon_p_vs_0": round(w_p, 4),
        "time_shuffle_null_mean_n": round(float(np.mean(null_n_arr)), 4),
        "time_shuffle_p_n": round(p_shuf_n, 4),
        "mean_delta_new_birds_rate": round(obs_mean_new, 4),
        "time_shuffle_null_mean_new": round(float(np.mean(null_new_arr)), 4),
        "time_shuffle_p_new": round(p_shuf_new, 4),
        "mean_delta_bird_area": round(float(np.mean(diffs_area)), 5),
        "mean_delta_crow_motion": round(float(np.mean(diffs_mot)), 4),
        "lag_curve_delta_n": {str(t): round(float(np.mean(vals)), 4) for t, vals in lag_curve_n.items()},
        "lag_curve_new_birds": {str(t): round(float(np.mean(vals)), 4) for t, vals in lag_curve_new.items()},
        "broader_t_ge_0_n_uploaders": len(all_diffs),
        "broader_mean_delta_n": round(float(np.mean(all_diffs_arr)), 4) if len(all_diffs_arr) else None,
        "broader_wilcoxon_p": round(all_wp, 4),
    }


def main():
    audio_list = json.loads((CACHE / "audio_records.json").read_text())
    audio_map = {r["key"]: r for r in audio_list}
    vision_list = json.loads((CACHE / "vision_tracks.json").read_text())
    vision_map = {r["key"]: r for r in vision_list}
    feat_npz = np.load(CACHE / "audio_features.npz")
    perch_npz = np.load(CACHE / "perch.npz")
    perch_map = {sid: emb.astype(np.float32) for sid, emb in zip(perch_npz["ids"].tolist(), perch_npz["embeddings"])}

    labels_path = HERE / "labels.json"
    labels = json.loads(labels_path.read_text())
    labels_sha = _sha256(labels_path)
    readme_sha = _sha256(HERE / "README.md")

    results = {
        "readme_sha256": readme_sha,
        "labels_sha256": labels_sha,
        "n_coded_labels": len(labels),
    }

    # --- Primary 1: Automated lag asymmetry across all camera-stable low-crowd clips ---
    p1 = eval_primary1_lag_asymmetry(audio_map, vision_map)
    results["primary1_lag_asymmetry"] = p1

    # --- Build verified Primary 2 & 3 dataset ---
    event_counts = Counter()
    clean_rows = []
    for k in sorted(labels):
        lab = labels[k]
        if not lab.get("clean_clip"):
            event_counts["excluded_not_clean"] += 1
            continue
        if lab.get("camera_pan_artifact"):
            event_counts["excluded_pan_artifact"] += 1
            continue
        if lab.get("raptor_visible"):
            event_counts["excluded_raptor"] += 1
            continue
        ev = lab.get("post_event", "ambiguous")
        event_counts[ev] += 1
        if k in audio_map:
            clean_rows.append((k, lab, audio_map[k]))
    results["blind_label_counts"] = dict(event_counts)

    # Cap at 3 clips per uploader per class for arrival (y=1) vs stationary (y=0)
    up_cls = defaultdict(int)
    p2_rows = []
    for k, lab, a in clean_rows:
        ev = lab.get("post_event")
        if ev not in ("arrival", "stationary"):
            continue
        y_val = 1 if ev == "arrival" else 0
        if up_cls[(a["uploader"], y_val)] >= 3:
            continue
        if f"{k}:focal" not in perch_map:
            continue
        up_cls[(a["uploader"], y_val)] += 1
        p2_rows.append((k, lab, a, y_val))

    def _pack(rows):
        keys = [r[0] for r in rows]
        y = np.array([r[3] for r in rows], dtype=np.int32)
        groups = np.array([r[2]["uploader"] for r in rows])
        Z = np.array([
            [
                float(r[2]["focal_window"]["p_several"]),
                float(r[2]["focal_window"]["snr_db"]),
                float(r[2]["focal_window"]["crow_rms_db"]),
            ]
            for r in rows
        ], dtype=np.float32)
        X_perch = np.stack([perch_map[f"{k}:focal"] for k in keys])
        X_perch_fw = np.stack([perch_map.get(f"{k}:fw", perch_map[f"{k}:focal"]) for k in keys])
        X_bn = np.stack([feat_npz[f"{k}:win_embs"][r[2]["focal_idx"]] for k, r in zip(keys, rows)])
        X_iso = np.stack([feat_npz[f"{k}:iso_caw_emb"] for k in keys])
        has_iso = np.array([bool(r[2].get("has_iso_caw_emb")) for r in rows])
        X_caw44 = np.stack([feat_npz[f"{k}:caw_44d"] for k in keys])
        X_pros15 = X_caw44[:, :15]
        X_bout28 = np.stack([feat_npz[f"{k}:bout_28d"] for k in keys])
        X_form43 = np.concatenate([X_pros15, X_bout28], axis=1)

        # Background embeddings (Perch and BirdNET)
        has_bg_perch = []
        X_perch_bg = []
        has_bg_bn = []
        X_bn_bg = []
        for k in keys:
            pbgs = [perch_map[f"{k}:bg:{i}"] for i in range(6) if f"{k}:bg:{i}" in perch_map]
            if pbgs:
                has_bg_perch.append(True)
                X_perch_bg.append(np.mean(pbgs, axis=0))
            else:
                has_bg_perch.append(False)
                X_perch_bg.append(np.zeros(X_perch.shape[1], dtype=np.float32))
            b_arr = feat_npz[f"{k}:bg_embs"]
            if b_arr.shape[0] > 0:
                has_bg_bn.append(True)
                X_bn_bg.append(np.mean(b_arr, axis=0))
            else:
                has_bg_bn.append(False)
                X_bn_bg.append(np.zeros(1024, dtype=np.float32))
        return {
            "keys": keys, "y": y, "groups": groups, "Z": Z,
            "perch": X_perch, "perch_fw": X_perch_fw, "bn": X_bn,
            "iso": X_iso, "has_iso": has_iso,
            "caw44": X_caw44, "pros15": X_pros15, "bout28": X_bout28, "form43": X_form43,
            "perch_bg": np.stack(X_perch_bg), "has_bg_perch": np.array(has_bg_perch),
            "bn_bg": np.stack(X_bn_bg), "has_bg_bn": np.array(has_bg_bn),
        }

    if p2_rows:
        D = _pack(p2_rows)
        y, groups, Z = D["y"], D["groups"], D["Z"]

        # Primary 2: Perch 2.0 crowd+SNR residualised
        p2_main = grouped_cv_auc(D["perch"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p2_raw = grouped_cv_auc(D["perch"], y, groups, Z=None, C=0.05, n_perm=400, seed=42)
        p2_nuis = grouped_cv_auc(Z, y, groups, Z=None, C=0.1, n_perm=200, seed=42)

        # Background-leak audits (0125)
        bg_m = D["has_bg_perch"]
        p2_bg_only = grouped_cv_auc(D["perch"][bg_m], y[bg_m], groups[bg_m], Z=None, C=0.05, n_perm=400, seed=42, X_eval_alt=D["perch_bg"][bg_m])
        p2_bg_train_bg_eval = grouped_cv_auc(D["perch_bg"][bg_m], y[bg_m], groups[bg_m], Z=None, C=0.05, n_perm=400, seed=42)
        p2_bg_sub = grouped_cv_auc(D["perch"][bg_m] - D["perch_bg"][bg_m], y[bg_m], groups[bg_m], Z=Z[bg_m], C=0.05, n_perm=400, seed=42)

        # Species & human-trigger subgroup audits
        am_m = np.array([bool(r[2]["is_american_crow"]) for r in p2_rows])
        nohum_m = np.array([not bool(r[1].get("human_trigger")) for r in p2_rows])
        sp_vals = [r[2]["top_species"] for r in p2_rows]
        sp_uniq = sorted(set(sp_vals))
        Z_sp = np.column_stack([Z, np.array([[1.0 if s == u else 0.0 for u in sp_uniq] for s in sp_vals], dtype=np.float32)])
        p2_sp_ctrl = grouped_cv_auc(D["perch"], y, groups, Z=Z_sp, C=0.05, n_perm=400, seed=42)
        p2_amecro = grouped_cv_auc(D["perch"][am_m], y[am_m], groups[am_m], Z=Z[am_m], C=0.05, n_perm=400, seed=42)
        p2_nohum = grouped_cv_auc(D["perch"][nohum_m], y[nohum_m], groups[nohum_m], Z=Z[nohum_m], C=0.05, n_perm=400, seed=42)

        # Strip oof_scores from json bloat except main
        for d_res in (p2_raw, p2_nuis, p2_bg_only, p2_bg_train_bg_eval, p2_bg_sub, p2_sp_ctrl, p2_amecro, p2_nohum):
            d_res.pop("oof_scores", None)

        results["primary2_perch_verified"] = {
            "residualized": {k: v for k, v in p2_main.items() if k != "oof_scores"},
            "raw": p2_raw,
            "nuisance_only": p2_nuis,
            "audit_bg_probe_on_bg": p2_bg_only,
            "audit_bg_only_cv": p2_bg_train_bg_eval,
            "audit_bg_subtracted": p2_bg_sub,
            "audit_species_residualized": p2_sp_ctrl,
            "audit_american_crow_only": p2_amecro,
            "audit_no_human_trigger": p2_nohum,
        }

        # Primary 3: Timbre-free prosody_15d + bout_syntax_28d
        p3_form = grouped_cv_auc(D["form43"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p3_pros = grouped_cv_auc(D["pros15"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        p3_bout = grouped_cv_auc(D["bout28"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        for d_res in (p3_form, p3_pros, p3_bout):
            d_res.pop("oof_scores", None)

        # Descriptive per-feature SMD (arrival - stationary)
        feat_names = list(PROSODY_NAMES) + list(BOUT_NAMES)
        smds = []
        for fi, fname in enumerate(feat_names):
            x1 = D["form43"][y == 1, fi]
            x0 = D["form43"][y == 0, fi]
            pooled_sd = float(np.sqrt(0.5 * (np.var(x1) + np.var(x0)) + 1e-12))
            smd = float((np.mean(x1) - np.mean(x0)) / pooled_sd)
            _, mwu_p = mannwhitneyu(x1, x0, alternative="two-sided") if (len(x1) >= 3 and len(x0) >= 3) else (0.0, 1.0)
            smds.append({
                "feature": fname,
                "arrival_med": round(float(np.median(x1)), 4),
                "stationary_med": round(float(np.median(x0)), 4),
                "smd": round(smd, 3),
                "mwu_p": round(float(mwu_p), 4),
            })
        smds.sort(key=lambda x: abs(x["smd"]), reverse=True)

        results["primary3_timbre_free"] = {
            "form43_residualized": p3_form,
            "prosody15_residualized": p3_pros,
            "bout28_residualized": p3_bout,
            "top_feature_smds": smds[:15],
        }

        # Holm-Bonferroni across the 3 pre-registered co-primary tests
        raw_ps = [
            p1.get("time_shuffle_p_n"),
            p2_main.get("p_perm"),
            p3_form.get("p_perm"),
        ]
        holm_ps = holm_bonferroni(raw_ps)
        results["holm_family_of_3"] = {
            "primary1_lag_asymmetry": {"raw_p": raw_ps[0], "holm_p": holm_ps[0]},
            "primary2_perch_verified": {"raw_p": raw_ps[1], "holm_p": holm_ps[1]},
            "primary3_form43_verified": {"raw_p": raw_ps[2], "holm_p": holm_ps[2]},
        }

        # --- Secondary S1: Alternative audio backbones & call-type head ---
        s1_bn = grouped_cv_auc(D["bn"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        s1_bn_bg = grouped_cv_auc(D["bn"][D["has_bg_bn"]], y[D["has_bg_bn"]], groups[D["has_bg_bn"]], Z=None, C=0.05, n_perm=400, seed=42, X_eval_alt=D["bn_bg"][D["has_bg_bn"]])
        im = D["has_iso"]
        s1_iso = grouped_cv_auc(D["iso"][im], y[im], groups[im], Z=Z[im], C=0.05, n_perm=400, seed=42)
        s1_caw44 = grouped_cv_auc(D["caw44"], y, groups, Z=Z, C=0.05, n_perm=400, seed=42)
        for d_res in (s1_bn, s1_bn_bg, s1_iso, s1_caw44):
            d_res.pop("oof_scores", None)

        # 5-class call-type probabilities shift
        ct_keys = sorted(p2_rows[0][2]["focal_window"].get("call_type_probs", {}).keys())
        ct_shift = {}
        for ck in ct_keys:
            v1 = [r[2]["focal_window"]["call_type_probs"].get(ck, 0.0) for r in p2_rows if r[3] == 1]
            v0 = [r[2]["focal_window"]["call_type_probs"].get(ck, 0.0) for r in p2_rows if r[3] == 0]
            _, mp = mannwhitneyu(v1, v0, alternative="two-sided") if (len(v1) >= 3 and len(v0) >= 3) else (0.0, 1.0)
            ct_shift[ck] = {
                "arrival_mean": round(float(np.mean(v1)), 4),
                "stationary_mean": round(float(np.mean(v0)), 4),
                "mwu_p": round(float(mp), 4),
            }
        # Also crowd P(several) and caw_rate shift
        for mname in ("p_several", "caw_rate", "duty_u", "snr_db"):
            v1 = [r[2]["focal_window"][mname] for r in p2_rows if r[3] == 1]
            v0 = [r[2]["focal_window"][mname] for r in p2_rows if r[3] == 0]
            _, mp = mannwhitneyu(v1, v0, alternative="two-sided")
            ct_shift[mname] = {
                "arrival_med": round(float(np.median(v1)), 4),
                "stationary_med": round(float(np.median(v0)), 4),
                "mwu_p": round(float(mp), 4),
            }

        results["secondary_s1_backbones"] = {
            "birdnet_3s_residualized": s1_bn,
            "birdnet_3s_bg_audit": s1_bn_bg,
            "birdnet_isolated_caw_residualized": s1_iso,
            "caw44_residualized": s1_caw44,
            "calltype_and_intensity_shifts": ct_shift,
        }

        # --- Secondary S2: Motion taxonomy (departure vs stationary, approach vs stationary, arrival vs departure) ---
        s2_out = {}
        for pos_ev, neg_ev in [("departure", "stationary"), ("approach", "stationary"), ("arrival", "departure"), ("any_motion", "stationary")]:
            sub_rows = []
            up_c = defaultdict(int)
            for k, lab, a in clean_rows:
                ev = lab.get("post_event")
                if pos_ev == "any_motion":
                    if ev in ("arrival", "approach", "departure"):
                        yv = 1
                    elif ev == "stationary":
                        yv = 0
                    else:
                        continue
                else:
                    if ev == pos_ev:
                        yv = 1
                    elif ev == neg_ev:
                        yv = 0
                    else:
                        continue
                if up_c[(a["uploader"], yv)] >= 3 or f"{k}:focal" not in perch_map:
                    continue
                up_c[(a["uploader"], yv)] += 1
                sub_rows.append((k, lab, a, yv))
            if sub_rows:
                Ds = _pack(sub_rows)
                r_p = grouped_cv_auc(Ds["perch"], Ds["y"], Ds["groups"], Z=Ds["Z"], C=0.05, n_perm=300, seed=42)
                r_f = grouped_cv_auc(Ds["form43"], Ds["y"], Ds["groups"], Z=Ds["Z"], C=0.05, n_perm=300, seed=42)
                r_p.pop("oof_scores", None)
                r_f.pop("oof_scores", None)
                s2_out[f"{pos_ev}_vs_{neg_ev}"] = {"perch_resid": r_p, "form43_resid": r_f}
        results["secondary_s2_motion_taxonomy"] = s2_out

        # --- Secondary S4: Top verified summon showcase ---
        oof_scores = p2_main.get("oof_scores", [0.0] * len(p2_rows))
        showcase = []
        for (k, lab, a, yv), sc in zip(p2_rows, oof_scores):
            if yv != 1:
                continue
            fw = a["focal_window"]
            c44 = feat_npz[f"{k}:caw_44d"]
            ct = fw.get("call_type_probs", {})
            top_ct = max(ct.items(), key=lambda x: x[1])[0] if ct else ""
            showcase.append({
                "key": k,
                "species": a["top_species"],
                "t_call_s": a["t_call"],
                "arrival_t_s": lab.get("arrival_t_s"),
                "corvus_visible_at_call": lab.get("corvus_visible_at_call"),
                "human_trigger": bool(lab.get("human_trigger")),
                "p_several": fw["p_several"],
                "caw_rate": fw["caw_rate"],
                "caw_dur_s": round(float(c44[0]), 3),
                "f0_med_hz": round(float(c44[3]), 1),
                "top_call_type": top_ct,
                "perch_oof_logit": round(float(sc), 3),
                "notes": lab.get("notes", ""),
            })
        showcase.sort(key=lambda x: (not x["human_trigger"], -x["perch_oof_logit"]))
        results["secondary_s4_verified_summon_showcase"] = showcase[:20]

    # --- Secondary S3: Full-corpus automated pairing (all camera-stable low-crowd non-raptor clips) ---
    s3_rows = []
    up_s3 = defaultdict(int)
    for k in sorted(vision_map):
        v = vision_map[k]
        a = audio_map.get(k)
        if not v.get("ok") or not a or not a.get("focal_low_crowd") or a.get("has_raptor"):
            continue
        s = v["summary"]
        if not s.get("stable_post"):
            continue
        if f"{k}:focal" not in perch_map:
            continue
        # Binary target: delta_n_birds >= 1 (1) vs delta_n_birds <= 0 and post_new_birds <= 2 (0)
        if s["delta_n_birds"] >= 1.0:
            yv = 1
        elif s["delta_n_birds"] <= 0.0 and s["post_new_birds"] <= 2:
            yv = 0
        else:
            continue
        if up_s3[(a["uploader"], yv)] >= 3:
            continue
        up_s3[(a["uploader"], yv)] += 1
        s3_rows.append((k, s, a, yv))

    if s3_rows:
        D3 = _pack(s3_rows)
        s3_p = grouped_cv_auc(D3["perch"], D3["y"], D3["groups"], Z=D3["Z"], C=0.05, n_perm=300, seed=42)
        s3_p_raw = grouped_cv_auc(D3["perch"], D3["y"], D3["groups"], Z=None, C=0.05, n_perm=200, seed=42)
        s3_bn = grouped_cv_auc(D3["bn"], D3["y"], D3["groups"], Z=D3["Z"], C=0.05, n_perm=300, seed=42)
        s3_form = grouped_cv_auc(D3["form43"], D3["y"], D3["groups"], Z=D3["Z"], C=0.05, n_perm=300, seed=42)
        bg3 = D3["has_bg_perch"]
        s3_bg = grouped_cv_auc(D3["perch"][bg3], D3["y"][bg3], D3["groups"][bg3], Z=None, C=0.05, n_perm=200, seed=42, X_eval_alt=D3["perch_bg"][bg3])
        s3_nuis = grouped_cv_auc(D3["Z"], D3["y"], D3["groups"], Z=None, C=0.1, n_perm=200, seed=42)
        for d_res in (s3_p, s3_p_raw, s3_bn, s3_form, s3_bg, s3_nuis):
            d_res.pop("oof_scores", None)
        results["secondary_s3_full_auto"] = {
            "perch_residualized": s3_p,
            "perch_raw": s3_p_raw,
            "birdnet_residualized": s3_bn,
            "form43_residualized": s3_form,
            "perch_bg_audit": s3_bg,
            "nuisance_only": s3_nuis,
        }

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
