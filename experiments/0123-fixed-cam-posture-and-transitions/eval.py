"""Experiment 0123 step 4: single-shot evaluation of pre-registered primaries & secondaries
after labels.json is frozen and Perch 2.0 embeddings are extracted.

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0123-fixed-cam-posture-and-transitions/eval.py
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
from scipy.stats import binomtest, mannwhitneyu, wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA_DIR / "experiments" / "0123-fixed-cam-posture"
EXP112 = REPO / "experiments" / "0112-does-crowgpt-hear-what-birdnet-misses"
EXP116 = REPO / "experiments" / "0116-sibling-checklist-posture-recovery"

sys.path.insert(0, str(EXP112))
import sets as sets112  # noqa: E402


def load_module(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


exp104 = load_module("exp104_0123", sets112.EXP104 / "eval.py")
exp112_eval = load_module("exp112_0123", EXP112 / "evaluate.py")


def holm_adjust(p_map: dict[str, float | None]) -> dict[str, float | None]:
    valid = {k: v for k, v in p_map.items() if v is not None}
    ordered = sorted(valid, key=valid.get)
    running = 0.0
    out: dict[str, float | None] = {k: None for k in p_map}
    for rank, k in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * valid[k]))
        out[k] = round(running, 4)
    return out


def _fit_clf(X: np.ndarray, y: np.ndarray, C: float = 0.05):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=3000),
    ).fit(X, y)


def _residualise(X_tr: np.ndarray, cov_tr: np.ndarray, X_te: np.ndarray, cov_te: np.ndarray):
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
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    X = np.asarray(X, dtype=np.float64)
    cov_arr = None if cov is None else np.asarray(cov, dtype=np.float64).reshape(len(y), -1)
    n_pos, n_neg = int((y == 1).sum()), int((y == 0).sum())
    ug_pos = len(set(groups[y == 1].tolist()))
    ug_neg = len(set(groups[y == 0].tolist()))
    n_splits = min(5, ug_pos, ug_neg)
    out = {
        "n": int(len(y)),
        "pos": n_pos,
        "neg": n_neg,
        "groups": int(len(set(groups.tolist()))),
        "pos_groups": ug_pos,
        "neg_groups": ug_neg,
        "auc": None,
        "perm_p": None,
    }
    if n_splits < 2:
        return out

    def _score(yv: np.ndarray) -> float | None:
        probs = np.zeros(len(yv), dtype=np.float64)
        for tr, te in StratifiedGroupKFold(n_splits=n_splits).split(X, yv, groups):
            if len(set(yv[tr].tolist())) < 2:
                return None
            if cov_arr is not None:
                Xtr, Xte = _residualise(X[tr], cov_arr[tr], X[te], cov_arr[te])
            else:
                Xtr, Xte = X[tr], X[te]
            probs[te] = _fit_clf(Xtr, yv[tr], C).predict_proba(Xte)[:, 1]
        return float(roc_auc_score(yv, probs))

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
            out["perm_p"] = round((sum(v >= obs for v in vals) + 1) / (len(vals) + 1), 4)
            out["perm_mean"] = round(float(np.mean(vals)), 4)
    return out


def zero_shot_auc(scores: np.ndarray, y: np.ndarray, groups: np.ndarray, *, n_boot: int = 1000, seed: int = 42) -> dict:
    scores = np.asarray(scores, dtype=np.float64)
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    pos, neg = scores[y == 1], scores[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return {"n": int(len(y)), "pos": int(len(pos)), "neg": int(len(neg)), "auc": None}
    auc = float(roc_auc_score(y, scores))
    mw = mannwhitneyu(pos, neg, alternative="two-sided")
    rng = np.random.default_rng(seed)
    ug = np.array(sorted(set(groups.tolist())))
    by_g = {g: np.flatnonzero(groups == g) for g in ug}
    boots = []
    for _ in range(n_boot):
        idx = np.concatenate([by_g[g] for g in rng.choice(ug, size=len(ug), replace=True)])
        if len(set(y[idx].tolist())) < 2:
            continue
        boots.append(float(roc_auc_score(y[idx], scores[idx])))
    return {
        "n": int(len(y)),
        "pos": int(len(pos)),
        "neg": int(len(neg)),
        "groups": int(len(ug)),
        "auc": round(auc, 4),
        "ci95": [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None,
        "mw_p": round(float(mw.pvalue), 6),
        "pos_median": round(float(np.median(pos)), 4),
        "neg_median": round(float(np.median(neg)), 4),
    }


def cap_per_channel(items: list[dict], cap: int) -> list[dict]:
    by_ch: dict[str, list[dict]] = defaultdict(list)
    for it in sorted(items, key=lambda x: x["key"]):
        by_ch[it["channel"]].append(it)
    out = []
    for ch in sorted(by_ch):
        out.extend(by_ch[ch][:cap])
    return out


def build_frozen_probes() -> dict:
    """Fit all frozen probes strictly on prior datasets (0104 and 0116/0102 archive)."""
    reps = exp112_eval.Representations()
    cs04 = exp104.ClipSet()
    hp = cs04.cap_per_channel(cs04.cell("hawk", "perched", strict=False))
    hf = cs04.cap_per_channel(cs04.cell("hawk", "flying", strict=False))

    X04_bn, X04_perch, y04_bn, y04_perch = [], [], [], []
    for c, lab in [(x, 1) for x in hp] + [(x, 0) for x in hf]:
        wt = sets112.WindowTable(f"v{c.key}")
        m = (wt.american_crow >= 0.25) & (wt.other < 0.05) & (wt.raptor < 0.05)
        if m.any():
            X04_bn.append(wt.embedding[m].mean(0))
            y04_bn.append(lab)
            pv = reps.window_mean("perch", wt, m)
            if pv is not None:
                X04_perch.append(pv)
                y04_perch.append(lab)

    # Archive 0116 + 0102 strict probes: (a) perched_pred vs flying_pred, (b) perched_pred vs non_pred_adult
    arc = sets112.ArchiveSet()
    lbl16 = {int(v["id"]): v for v in json.loads((EXP116 / "checklist_posture_labels.json").read_text())["labels"]}
    arc_bn_pf, arc_p_pf, y_pf = [], [], []
    arc_bn_pn, arc_p_pn, y_pn = [], [], []
    for rec in arc.recordings:
        rid = int(rec.extra["id"])
        ctx = rec.extra["fine_context"]
        if not sets112.WindowTable.exists(rec.key):
            continue
        wt = sets112.WindowTable(rec.key)
        m = (wt.american_crow >= 0.25) & (wt.other < 0.05) & (wt.raptor < 0.05)
        if not m.any():
            continue
        strict = (not rec.extra["pred_vocal"]) and (float(wt.raptor.max()) < 0.05)
        l16 = lbl16.get(rid)
        if l16 and l16.get("pred_vocal_checklist"):
            strict = False
        if not strict:
            continue
        eb = wt.embedding[m].mean(0)
        ep = reps.window_mean("perch", wt, m)
        if ep is None:
            continue
        if ctx in ("owl_mobbing", "hawk_mobbing") and l16:
            if l16["posture"] == "perched":
                arc_bn_pf.append(eb); arc_p_pf.append(ep); y_pf.append(1)
                arc_bn_pn.append(eb); arc_p_pn.append(ep); y_pn.append(1)
            elif l16["posture"] == "flying":
                arc_bn_pf.append(eb); arc_p_pf.append(ep); y_pf.append(0)
        elif ctx in ("roost_gathering", "food_foraging", "flight_contact"):
            arc_bn_pn.append(eb); arc_p_pn.append(ep); y_pn.append(0)

    return {
        "0104_hawk_perch": _fit_clf(np.stack(X04_perch), np.array(y04_perch), C=0.05),
        "0104_hawk_birdnet": _fit_clf(np.stack(X04_bn), np.array(y04_bn), C=0.05),
        "0116_arc_posture_perch": _fit_clf(np.stack(arc_p_pf), np.array(y_pf), C=0.05),
        "0116_arc_posture_birdnet": _fit_clf(np.stack(arc_bn_pf), np.array(y_pf), C=0.05),
        "0125_arc_perched_vs_nonpred_perch": _fit_clf(np.stack(arc_p_pn), np.array(y_pn), C=0.05),
        "0125_arc_perched_vs_nonpred_birdnet": _fit_clf(np.stack(arc_bn_pn), np.array(y_pn), C=0.05),
        "train_counts": {
            "0104_hawk_perch": [int(sum(y04_perch)), int(len(y04_perch) - sum(y04_perch))],
            "0116_arc_posture": [int(sum(y_pf)), int(len(y_pf) - sum(y_pf))],
            "0125_arc_perched_vs_nonpred": [int(sum(y_pn)), int(len(y_pn) - sum(y_pn))],
        },
    }


def eval_transitions(
    clips: list[dict],
    probes: dict,
    *,
    allowed_types: tuple[str, ...],
    probe_perch_key: str,
    probe_bn_key: str,
    half_window_s: float | None = 30.0,
) -> dict:
    """Paired within-clip transition test (perched side minus other side)."""
    rows = []
    for c in clips:
        if not (c["clean_wildlife"] and c["fixed_cam"]):
            continue
        wins = c["record"].get("windows") or []
        if not wins or c["win_perch"] is None or c["win_bn"] is None:
            continue
        valid_tr = [
            tr for tr in (c["label"].get("transitions") or [])
            if tr.get("continuous_shot") and tr.get("type") in allowed_types and tr.get("t_s") is not None
        ]
        valid_tr.sort(key=lambda tr: float(tr["t_s"]))
        chosen = None
        for tr in valid_tr:
            t_s = float(tr["t_s"])
            pre_idx, post_idx = [], []
            for wi, w in enumerate(wins):
                st, en = float(w["start_s"]), float(w["end_s"])
                if en <= t_s + 0.5 and (half_window_s is None or st >= t_s - half_window_s):
                    pre_idx.append(wi)
                elif st >= t_s - 0.5 and (half_window_s is None or en <= t_s + half_window_s):
                    post_idx.append(wi)
            if pre_idx and post_idx:
                chosen = (tr, pre_idx, post_idx)
                break
        if chosen is None:
            continue

        tr, pre_idx, post_idx = chosen
        ttype = tr["type"]
        # Positive direction = perched side minus non-perched (flying or absent) side
        if ttype in ("perched_to_flying", "perched_to_absent"):
            p_idx, o_idx = pre_idx, post_idx
        else:
            p_idx, o_idx = post_idx, pre_idx

        lp = probes[probe_perch_key].decision_function(c["win_perch"])
        lb = probes[probe_bn_key].decision_function(c["win_bn"])
        d_perch = float(np.mean(lp[p_idx]) - np.mean(lp[o_idx]))
        d_bn = float(np.mean(lb[p_idx]) - np.mean(lb[o_idx]))
        d_p_sev = float(
            np.mean([wins[i].get("p_several", 0.5) for i in p_idx])
            - np.mean([wins[i].get("p_several", 0.5) for i in o_idx])
        )
        d_caw = float(
            np.mean([wins[i].get("caw_rate", 0.0) for i in p_idx])
            - np.mean([wins[i].get("caw_rate", 0.0) for i in o_idx])
        )
        d_duty = float(
            np.mean([wins[i].get("duty_cycle", 0.0) for i in p_idx])
            - np.mean([wins[i].get("duty_cycle", 0.0) for i in o_idx])
        )
        rows.append({
            "key": c["key"],
            "channel": c["channel"],
            "predator_group": c["predator_group"],
            "predator_seen": c["predator_seen"],
            "strict": c["strict"],
            "type": ttype,
            "t_s": float(tr["t_s"]),
            "n_perched_w": len(p_idx),
            "n_other_w": len(o_idx),
            "delta_perch": round(d_perch, 4),
            "delta_birdnet": round(d_bn, 4),
            "delta_p_several": round(d_p_sev, 4),
            "delta_caw_rate": round(d_caw, 4),
            "delta_duty": round(d_duty, 4),
        })

    out = {"n_clips": len(rows), "half_window_s": half_window_s, "clips": rows}
    if rows:
        dp = np.array([r["delta_perch"] for r in rows])
        db = np.array([r["delta_birdnet"] for r in rows])
        out["perch_n_pos"] = int((dp > 0).sum())
        out["perch_median_delta"] = round(float(np.median(dp)), 4)
        out["perch_sign_p_one_sided"] = round(float(binomtest(int((dp > 0).sum()), len(dp), 0.5, alternative="greater").pvalue), 4)
        out["birdnet_n_pos"] = int((db > 0).sum())
        out["birdnet_median_delta"] = round(float(np.median(db)), 4)
        out["birdnet_sign_p_one_sided"] = round(float(binomtest(int((db > 0).sum()), len(db), 0.5, alternative="greater").pvalue), 4)
        out["median_delta_p_several"] = round(float(np.median([r["delta_p_several"] for r in rows])), 4)
        out["median_delta_caw_rate"] = round(float(np.median([r["delta_caw_rate"] for r in rows])), 4)
        if len(dp) >= 2 and np.any(dp != 0):
            out["perch_wilcoxon_p_one_sided"] = round(float(wilcoxon(dp, alternative="greater").pvalue), 4)
        else:
            out["perch_wilcoxon_p_one_sided"] = None
        if len(db) >= 2 and np.any(db != 0):
            out["birdnet_wilcoxon_p_one_sided"] = round(float(wilcoxon(db, alternative="greater").pvalue), 4)
        else:
            out["birdnet_wilcoxon_p_one_sided"] = None
    return out


def main():
    prereg_sha = hashlib.sha256((HERE / "README.md").read_bytes()).hexdigest()
    labels_bytes = (HERE / "labels.json").read_bytes()
    labels_sha = hashlib.sha256(labels_bytes).hexdigest()
    labels = json.loads(labels_bytes)

    manifest = {m["key"]: m for m in json.loads((CACHE / "manifest.json").read_text())}
    records_list = json.loads((CACHE / "records.json").read_text())
    records = {r["key"]: r for r in records_list}
    feat = np.load(CACHE / "features.npz", allow_pickle=True)
    fkeys = feat["keys"].tolist()
    fkey_to_idx = {k: i for i, k in enumerate(fkeys)}
    win_offsets = feat["win_offsets"]
    win_embs_bn = feat["win_embs"].astype(np.float32)
    caw_x = feat["caw_x"].astype(np.float64)
    caw_rec = feat["caw_rec"].astype(int)

    perch_npz = np.load(CACHE / "perch.npz", allow_pickle=True)
    perch_map = dict(zip(perch_npz["ids"].tolist(), perch_npz["embeddings"]))

    clips = []
    for k, lbl in sorted(labels.items()):
        m = manifest[k]
        r = records[k]
        fi = fkey_to_idx[k]
        lo, hi = int(win_offsets[fi]), int(win_offsets[fi + 1])
        w_bn = win_embs_bn[lo:hi] if hi > lo else None

        # Perch per-window and bg-window vectors
        nw = len(r.get("windows") or [])
        pw = [perch_map[f"{k}:w:{wi}"].astype(np.float32) for wi in range(nw) if f"{k}:w:{wi}" in perch_map]
        w_perch = np.stack(pw) if len(pw) == nw and nw > 0 else None
        p_mean = w_perch.mean(0) if w_perch is not None else None

        pbg = [perch_map[sid].astype(np.float32) for sid in sorted(perch_map) if sid.startswith(f"{k}:bg:")]
        p_bg_mean = np.mean(pbg, axis=0) if pbg else None

        caw_mask = caw_rec == fi
        caw_44_mean = caw_x[caw_mask].mean(0) if caw_mask.any() else None
        prosody_15_mean = caw_44_mean[:15] if caw_44_mean is not None else None

        clips.append({
            "key": k,
            "channel": m["channel"],
            "channel_overlap_0104": bool(m["channel_overlap_0104"]),
            "clean_wildlife": bool(lbl["clean_wildlife"]),
            "fixed_cam": bool(lbl["fixed_cam"]),
            "predator_seen": lbl["predator_seen"],
            "predator_group": lbl["predator_group"],
            "predator_state": lbl["predator_state"],
            "crow_state": lbl["crow_state"],
            "strict": float(r.get("max_raptor_conf", 1.0)) < 0.05,
            "pure_amecro": int(r.get("n_pure_amecro_w", 0)) > 0,
            "label": lbl,
            "record": r,
            "bn_mean": feat["emb_pure_corvus_mean"][fi].astype(np.float32) if feat["has_pure_corvus"][fi] else None,
            "bn_bg_mean": feat["emb_bg_mean"][fi].astype(np.float32) if feat["has_bg"][fi] else None,
            "win_bn": w_bn,
            "perch_mean": p_mean,
            "perch_bg_mean": p_bg_mean,
            "win_perch": w_perch,
            "p_several": float(r["mean_p_several"]) if r.get("mean_p_several") is not None else 0.5,
            "density_3d": np.array([
                float(r.get("duration_s", 0.0)),
                float(r.get("pure_corvus_frac", 0.0)),
                float(r.get("n_pure_corvus_w", 0)),
            ], dtype=np.float64),
            "prosody_15d": prosody_15_mean,
            "caw_44d": caw_44_mean,
        })

    clean_fc = [c for c in clips if c["clean_wildlife"] and c["fixed_cam"]]
    inventory = {
        "n_labelled": len(clips),
        "n_clean_fixed_cam": len(clean_fc),
        "n_clean_fixed_cam_disjoint_0104": sum(not c["channel_overlap_0104"] for c in clean_fc),
        "clean_fixed_cam_cells": {
            f"{g}:{s}": cnt for (g, s), cnt in sorted(Counter((c["predator_group"], c["predator_state"]) for c in clean_fc).items())
        },
        "clean_fixed_cam_strict_cells": {
            f"{g}:{s}": cnt for (g, s), cnt in sorted(Counter((c["predator_group"], c["predator_state"]) for c in clean_fc if c["strict"]).items())
        },
        "clean_fixed_cam_crow_state_by_pred_state": {
            f"{ps}:{cs}": cnt for (ps, cs), cnt in sorted(Counter((c["predator_state"], c["crow_state"]) for c in clean_fc).items())
        },
        "verified_transitions_by_type": dict(Counter(
            tr["type"] for c in clean_fc for tr in (c["label"].get("transitions") or []) if tr.get("continuous_shot")
        )),
    }

    probes = build_frozen_probes()

    # =========================================================================
    # PRIMARY 1: Within-clip continuous-shot perched <-> flying transitions (±30 s)
    # =========================================================================
    p1_pf_30 = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched"),
        probe_perch_key="0104_hawk_perch",
        probe_bn_key="0104_hawk_birdnet",
        half_window_s=30.0,
    )
    p1_pf_30_arc = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched"),
        probe_perch_key="0116_arc_posture_perch",
        probe_bn_key="0116_arc_posture_birdnet",
        half_window_s=30.0,
    )
    s3_pf_whole = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched"),
        probe_perch_key="0104_hawk_perch",
        probe_bn_key="0104_hawk_birdnet",
        half_window_s=None,
    )
    s3_pf_whole_arc = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched"),
        probe_perch_key="0116_arc_posture_perch",
        probe_bn_key="0116_arc_posture_birdnet",
        half_window_s=None,
    )

    # S3: absent <-> perched arrivals/departures scored by BOTH 0125 perched-vs-nonpred AND 0104 posture
    s3_ap_30_nonpred = eval_transitions(
        clean_fc, probes,
        allowed_types=("absent_to_perched", "perched_to_absent"),
        probe_perch_key="0125_arc_perched_vs_nonpred_perch",
        probe_bn_key="0125_arc_perched_vs_nonpred_birdnet",
        half_window_s=30.0,
    )
    s3_ap_whole_nonpred = eval_transitions(
        clean_fc, probes,
        allowed_types=("absent_to_perched", "perched_to_absent"),
        probe_perch_key="0125_arc_perched_vs_nonpred_perch",
        probe_bn_key="0125_arc_perched_vs_nonpred_birdnet",
        half_window_s=None,
    )
    # Also all perched <-> non-perched (both flying and absent) combined as exploratory diagnostic
    s3_all_trans_30_nonpred = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched", "absent_to_perched", "perched_to_absent"),
        probe_perch_key="0125_arc_perched_vs_nonpred_perch",
        probe_bn_key="0125_arc_perched_vs_nonpred_birdnet",
        half_window_s=30.0,
    )
    s3_all_trans_whole_nonpred = eval_transitions(
        clean_fc, probes,
        allowed_types=("perched_to_flying", "flying_to_perched", "absent_to_perched", "perched_to_absent"),
        probe_perch_key="0125_arc_perched_vs_nonpred_perch",
        probe_bn_key="0125_arc_perched_vs_nonpred_birdnet",
        half_window_s=None,
    )

    # =========================================================================
    # PRIMARY 2 & 3: Between-clip fixed-cam perched vs flying (check evaluability)
    # =========================================================================
    fc_perched_disj = cap_per_channel(
        [c for c in clean_fc if not c["channel_overlap_0104"] and c["predator_group"] in ("eagle", "hawk", "owl", "falcon") and c["predator_state"] == "perched"],
        cap=2,
    )
    fc_flying_disj = cap_per_channel(
        [c for c in clean_fc if not c["channel_overlap_0104"] and c["predator_group"] in ("eagle", "hawk", "owl", "falcon") and c["predator_state"] == "flying"],
        cap=2,
    )
    p2_out = {
        "n_perched_disjoint": len(fc_perched_disj),
        "n_flying_disjoint": len(fc_flying_disj),
        "status": "evaluable" if (len(fc_perched_disj) > 0 and len(fc_flying_disj) > 0) else "not_evaluable_zero_pure_flying_fixed_cam_clips",
        "perch_auc": None,
        "mw_p": None,
    }
    fc_perched_all = cap_per_channel(
        [c for c in clean_fc if c["predator_group"] in ("eagle", "hawk", "owl", "falcon") and c["predator_state"] == "perched"],
        cap=4,
    )
    fc_flying_all = cap_per_channel(
        [c for c in clean_fc if c["predator_group"] in ("eagle", "hawk", "owl", "falcon") and c["predator_state"] == "flying"],
        cap=4,
    )
    p3_out = {
        "n_perched": len(fc_perched_all),
        "n_flying": len(fc_flying_all),
        "status": "evaluable" if (len(fc_perched_all) >= 8 and len(fc_flying_all) >= 8) else "not_evaluable_zero_pure_flying_fixed_cam_clips",
        "perm_p": None,
    }

    # =========================================================================
    # S3 / Fixed-cam PERCHED PREDATOR vs. ABSENT (non-predator) + Background-Leak Audit!
    # =========================================================================
    fc_absent_all = cap_per_channel(
        [c for c in clean_fc if c["predator_state"] == "absent"],
        cap=4,
    )
    pn_clips = [(c, 1) for c in fc_perched_all] + [(c, 0) for c in fc_absent_all]

    def _run_between_suite(pairs: list[tuple[dict, int]], probe_p_key: str, probe_b_key: str) -> dict:
        valid = [(c, y) for c, y in pairs if c["perch_mean"] is not None and c["bn_mean"] is not None]
        Xp = np.stack([c["perch_mean"] for c, _ in valid])
        Xb = np.stack([c["bn_mean"] for c, _ in valid])
        yy = np.array([y for _, y in valid], dtype=int)
        gg = np.array([c["channel"] for c, _ in valid])
        cov = np.array([c["p_several"] for c, _ in valid])
        dens = np.stack([c["density_3d"] for c, _ in valid])

        out = {
            "n_pos": int((yy == 1).sum()),
            "n_neg": int((yy == 0).sum()),
            "groups": int(len(set(gg.tolist()))),
            "zero_shot_perch": zero_shot_auc(probes[probe_p_key].decision_function(Xp), yy, gg),
            "zero_shot_birdnet": zero_shot_auc(probes[probe_b_key].decision_function(Xb), yy, gg),
            "cv_perch_raw": grouped_binary_cv(Xp, yy, gg, C=0.05, n_perm=400),
            "cv_perch_crowd_resid": grouped_binary_cv(Xp, yy, gg, C=0.05, cov=cov, n_perm=400),
            "cv_birdnet_raw": grouped_binary_cv(Xb, yy, gg, C=0.05, n_perm=400),
            "cv_birdnet_crowd_resid": grouped_binary_cv(Xb, yy, gg, C=0.05, cov=cov, n_perm=400),
            "crowd_only_null": grouped_binary_cv(cov.reshape(-1, 1), yy, gg, C=0.5, n_perm=0),
            "density_3d_null": grouped_binary_cv(dens, yy, gg, C=0.5, n_perm=0),
        }

        # Background-leakage audit (exact 0125 protocol!)
        bg_valid = [(c, y) for c, y in valid if c["perch_bg_mean"] is not None and c["bn_bg_mean"] is not None]
        if bg_valid:
            Xp_m = np.stack([c["perch_mean"] for c, _ in bg_valid])
            Xp_bg = np.stack([c["perch_bg_mean"] for c, _ in bg_valid])
            Xb_m = np.stack([c["bn_mean"] for c, _ in bg_valid])
            Xb_bg = np.stack([c["bn_bg_mean"] for c, _ in bg_valid])
            yb = np.array([y for _, y in bg_valid], dtype=int)
            gb = np.array([c["channel"] for c, _ in bg_valid])
            out["bg_audit"] = {
                "n_pos": int((yb == 1).sum()),
                "n_neg": int((yb == 0).sum()),
                "zero_shot_perch_on_bg": zero_shot_auc(probes[probe_p_key].decision_function(Xp_bg), yb, gb),
                "zero_shot_birdnet_on_bg": zero_shot_auc(probes[probe_b_key].decision_function(Xb_bg), yb, gb),
                "cv_perch_bg_only": grouped_binary_cv(Xp_bg, yb, gb, C=0.05, n_perm=400),
                "cv_perch_bg_subtracted": grouped_binary_cv(Xp_m - Xp_bg, yb, gb, C=0.05, n_perm=400),
                "cv_birdnet_bg_only": grouped_binary_cv(Xb_bg, yb, gb, C=0.05, n_perm=400),
                "cv_birdnet_bg_subtracted": grouped_binary_cv(Xb_m - Xb_bg, yb, gb, C=0.05, n_perm=400),
            }

        # Prosody 15d (zero MFCC) & caw 44d
        pr_valid = [(c, y) for c, y in valid if c["prosody_15d"] is not None]
        if pr_valid:
            out["prosody_15d_zero_mfcc"] = grouped_binary_cv(
                np.stack([c["prosody_15d"] for c, _ in pr_valid]),
                np.array([y for _, y in pr_valid], dtype=int),
                np.array([c["channel"] for c, _ in pr_valid]),
                C=0.1,
                n_perm=400,
            )
            out["caw_44d"] = grouped_binary_cv(
                np.stack([c["caw_44d"] for c, _ in pr_valid]),
                np.array([y for _, y in pr_valid], dtype=int),
                np.array([c["channel"] for c, _ in pr_valid]),
                C=0.1,
                n_perm=400,
            )
        return out

    s3_perched_vs_absent = _run_between_suite(
        pn_clips, "0125_arc_perched_vs_nonpred_perch", "0125_arc_perched_vs_nonpred_birdnet"
    )

    # Also test perched_eagle vs perched_owl on fixed cameras (S2 sanity check!)
    fc_pe = cap_per_channel([c for c in clean_fc if c["predator_group"] == "eagle" and c["predator_state"] == "perched"], cap=4)
    fc_po = cap_per_channel([c for c in clean_fc if c["predator_group"] == "owl" and c["predator_state"] == "perched"], cap=4)
    s2_perched_eagle_vs_owl = {
        "n_eagle": len(fc_pe),
        "n_owl": len(fc_po),
        "cv_perch": grouped_binary_cv(
            np.stack([c["perch_mean"] for c in fc_pe + fc_po]),
            np.array([1] * len(fc_pe) + [0] * len(fc_po)),
            np.array([c["channel"] for c in fc_pe + fc_po]),
            C=0.05,
            n_perm=400,
        ),
        "cv_birdnet": grouped_binary_cv(
            np.stack([c["bn_mean"] for c in fc_pe + fc_po]),
            np.array([1] * len(fc_pe) + [0] * len(fc_po)),
            np.array([c["channel"] for c in fc_pe + fc_po]),
            C=0.05,
            n_perm=400,
        ),
    }

    # S4: Crow-state decomposition on fixed-cam perched raptors (crows flying/mixed vs crows perched)
    fc_p_cfly = [c for c in fc_perched_all if c["crow_state"] in ("flying", "mixed") and c["perch_mean"] is not None]
    fc_p_cper = [c for c in fc_perched_all if c["crow_state"] == "perched" and c["perch_mean"] is not None]
    s4_crow_state = {
        "n_pred_perched_crows_flying_or_mixed": len(fc_p_cfly),
        "n_pred_perched_crows_perched": len(fc_p_cper),
        "0104_posture_probe_perch_crows_perched_vs_flying": zero_shot_auc(
            probes["0104_hawk_perch"].decision_function(np.stack([c["perch_mean"] for c in fc_p_cper + fc_p_cfly])),
            np.array([1] * len(fc_p_cper) + [0] * len(fc_p_cfly)),
            np.array([c["channel"] for c in fc_p_cper + fc_p_cfly]),
        ) if (fc_p_cper and fc_p_cfly) else None,
        "0104_posture_probe_birdnet_crows_perched_vs_flying": zero_shot_auc(
            probes["0104_hawk_birdnet"].decision_function(np.stack([c["bn_mean"] for c in fc_p_cper + fc_p_cfly])),
            np.array([1] * len(fc_p_cper) + [0] * len(fc_p_cfly)),
            np.array([c["channel"] for c in fc_p_cper + fc_p_cfly]),
        ) if (fc_p_cper and fc_p_cfly) else None,
    }

    # Same-cam matched check (any channel that has BOTH perched/mixed raptor AND absent clips!)
    by_ch_states: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for c in clean_fc:
        if c["predator_state"] == "absent":
            by_ch_states[c["channel"]]["absent"].append(c)
        elif c["predator_group"] in ("eagle", "hawk", "owl", "falcon") and c["predator_state"] == "perched":
            by_ch_states[c["channel"]]["perched"].append(c)
    same_cam_pairs = []
    for ch, d in sorted(by_ch_states.items()):
        if d["perched"] and d["absent"]:
            sc_p = float(np.mean([probes["0125_arc_perched_vs_nonpred_perch"].decision_function(c["perch_mean"].reshape(1, -1))[0] for c in d["perched"]]))
            sc_a = float(np.mean([probes["0125_arc_perched_vs_nonpred_perch"].decision_function(c["perch_mean"].reshape(1, -1))[0] for c in d["absent"]]))
            same_cam_pairs.append({
                "channel": ch,
                "n_perched": len(d["perched"]),
                "n_absent": len(d["absent"]),
                "perch_logit_perched": round(sc_p, 4),
                "perch_logit_absent": round(sc_a, 4),
                "delta": round(sc_p - sc_a, 4),
            })

    raw_p = {
        "P1_within_clip_perched_flying_30s_perch": p1_pf_30.get("perch_wilcoxon_p_one_sided") if p1_pf_30["n_clips"] >= 8 else None,
        "P2_zero_shot_perched_vs_flying_perch": p2_out.get("mw_p"),
        "P3_within_batch_perched_vs_flying_perch": p3_out.get("perm_p"),
    }

    report = {
        "prereg_readme_sha256": prereg_sha,
        "labels_sha256": labels_sha,
        "inventory": inventory,
        "frozen_probe_train_counts": probes["train_counts"],
        "co_primary_holm": {"raw_p": raw_p, "holm_p": holm_adjust(raw_p)},
        "primary1_transitions_perched_flying_30s_0104_probe": p1_pf_30,
        "s1_transitions_perched_flying_30s_0116_archive_probe": p1_pf_30_arc,
        "s3_transitions_perched_flying_whole_clip_0104_probe": s3_pf_whole,
        "s3_transitions_perched_flying_whole_clip_0116_archive_probe": s3_pf_whole_arc,
        "s3_transitions_absent_perched_30s_0125_nonpred_probe": s3_ap_30_nonpred,
        "s3_transitions_absent_perched_whole_clip_0125_nonpred_probe": s3_ap_whole_nonpred,
        "s3_transitions_all_30s_0125_nonpred_probe": s3_all_trans_30_nonpred,
        "s3_transitions_all_whole_0125_nonpred_probe": s3_all_trans_whole_nonpred,
        "primary2_zero_shot_perched_vs_flying": p2_out,
        "primary3_within_batch_perched_vs_flying": p3_out,
        "s3_fixed_cam_perched_vs_absent_suite": s3_perched_vs_absent,
        "s3_same_cam_matched_perched_vs_absent": same_cam_pairs,
        "s2_fixed_cam_perched_eagle_vs_owl": s2_perched_eagle_vs_owl,
        "s4_crow_state_decomposition": s4_crow_state,
    }
    (HERE / "results.json").write_text(json.dumps(report, indent=2) + "\n")

    print("\n=== 0123 SUMMARY ===")
    print("Inventory:", json.dumps(inventory, indent=2))
    print(f"P1 (±30s perched<->flying, 0104 Perch): n={p1_pf_30['n_clips']}, pos={p1_pf_30.get('perch_n_pos')}, med_d={p1_pf_30.get('perch_median_delta')}, wilcoxon_p={p1_pf_30.get('perch_wilcoxon_p_one_sided')}")
    print(f"S3 (whole perched<->flying, 0104 Perch): n={s3_pf_whole['n_clips']}, pos={s3_pf_whole.get('perch_n_pos')}, med_d={s3_pf_whole.get('perch_median_delta')}, wilcoxon_p={s3_pf_whole.get('perch_wilcoxon_p_one_sided')}")
    print(f"S3 (±30s absent<->perched, 0125 Perch): n={s3_ap_30_nonpred['n_clips']}, pos={s3_ap_30_nonpred.get('perch_n_pos')}, med_d={s3_ap_30_nonpred.get('perch_median_delta')}, wilcoxon_p={s3_ap_30_nonpred.get('perch_wilcoxon_p_one_sided')}")
    print(f"S3 (whole absent<->perched, 0125 Perch): n={s3_ap_whole_nonpred['n_clips']}, pos={s3_ap_whole_nonpred.get('perch_n_pos')}, med_d={s3_ap_whole_nonpred.get('perch_median_delta')}, wilcoxon_p={s3_ap_whole_nonpred.get('perch_wilcoxon_p_one_sided')}")
    print(f"S3 (whole ALL trans, 0125 Perch): n={s3_all_trans_whole_nonpred['n_clips']}, pos={s3_all_trans_whole_nonpred.get('perch_n_pos')}, med_d={s3_all_trans_whole_nonpred.get('perch_median_delta')}, wilcoxon_p={s3_all_trans_whole_nonpred.get('perch_wilcoxon_p_one_sided')}")
    pa = s3_perched_vs_absent
    print(f"Fixed-cam PERCHED ({pa['n_pos']}) vs ABSENT ({pa['n_neg']}): zero-shot Perch={pa['zero_shot_perch']['auc']} (p={pa['zero_shot_perch']['mw_p']}), CV Perch={pa['cv_perch_raw']['auc']} (crowd-resid={pa['cv_perch_crowd_resid']['auc']}, p={pa['cv_perch_crowd_resid']['perm_p']}), BG-only Perch={pa.get('bg_audit',{}).get('cv_perch_bg_only',{}).get('auc')}, BG-sub Perch={pa.get('bg_audit',{}).get('cv_perch_bg_subtracted',{}).get('auc')}")
    print(f"Fixed-cam PERCHED vs ABSENT zero-shot on BG: Perch={pa.get('bg_audit',{}).get('zero_shot_perch_on_bg',{}).get('auc')}, BirdNET={pa.get('bg_audit',{}).get('zero_shot_birdnet_on_bg',{}).get('auc')}")
    print(f"Same-cam matched perched vs absent channels: {len(same_cam_pairs)} -> {same_cam_pairs}")


if __name__ == "__main__":
    main()
