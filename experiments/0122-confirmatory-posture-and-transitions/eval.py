"""Experiment 0122 step 3: evaluate frozen blind visual labels against pre-registered
co-primary and secondary hypotheses.

Reads experiments/0122-confirmatory-posture-and-transitions/labels.json (frozen before
first run) and data/experiments/0122-confirmatory-posture/{records.json,features.npz}.
Writes results.json next to this file.

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0122-confirmatory-posture-and-transitions/eval.py
"""

from __future__ import annotations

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
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA_DIR / "experiments" / "0122-confirmatory-posture"
EXP104 = REPO / "experiments" / "0104-does-owl-vs-hawk-survive-perched"
EXP112 = REPO / "experiments" / "0112-does-crowgpt-hear-what-birdnet-misses"
EXP116 = REPO / "experiments" / "0116-sibling-checklist-posture-recovery"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(EXP112))
from crowgpt.progress import Run  # noqa: E402
import sets as sets112  # noqa: E402

N_PERM = 400
N_BOOT = 1000
MAX_PER_CHANNEL = 2


def load_module(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


exp104 = load_module("exp104_0122", EXP104 / "eval.py")


def holm_adjust(p_map: dict[str, float | None]) -> dict[str, float | None]:
    valid = {k: v for k, v in p_map.items() if v is not None}
    ordered = sorted(valid, key=valid.get)
    running = 0.0
    out: dict[str, float | None] = {k: None for k in p_map}
    for rank, k in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * valid[k]))
        out[k] = round(running, 4)
    return out


def bootstrap_auc_ci(y: np.ndarray, scores: np.ndarray, seed: int = 42) -> list[float] | None:
    if len(set(y.tolist())) < 2 or len(y) < 4:
        return None
    rng = np.random.default_rng(seed)
    vals = []
    n = len(y)
    for _ in range(N_BOOT):
        idx = rng.integers(0, n, size=n)
        if len(set(y[idx].tolist())) < 2:
            continue
        vals.append(float(roc_auc_score(y[idx], scores[idx])))
    if not vals:
        return None
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


class Clip0122:
    def __init__(self, label: dict, record: dict, row: int, win_embs: np.ndarray):
        self.key = label["key"]
        self.channel = label["channel"]
        self.channel_overlap_0104 = bool(label.get("channel_overlap_0104", False))
        self.predator_seen = label["predator_seen"]
        self.predator_group = label["predator_group"]
        self.state = label["predator_state"]
        self.region = label.get("region", "unknown")
        self.clean = bool(label["clean_wildlife"])
        self.transitions = label.get("transitions") or []
        self.record = record
        self.row = row
        self.win_embs = win_embs  # (n_pure_corvus_w, 1024)

    @property
    def eligible_corvus(self) -> bool:
        return (
            self.clean
            and self.predator_group in ("owl", "hawk", "eagle", "falcon")
            and self.record["n_pure_corvus_w"] >= 1
        )

    @property
    def eligible_amecro(self) -> bool:
        return self.eligible_corvus and self.region == "north_america" and self.record["n_pure_amecro_w"] >= 1

    @property
    def strict(self) -> bool:
        return float(self.record["max_raptor_conf"]) < 0.05

    def density(self) -> list[float]:
        return [
            float(self.record["duration_s"]),
            float(self.record["pure_corvus_frac"]),
            float(self.record["n_pure_corvus_w"]),
        ]

    def p_several(self) -> float:
        v = self.record.get("p_several_mean")
        return 0.5 if v is None else float(v)

    def single_bird_mean_emb(self, threshold: float = 0.5) -> np.ndarray | None:
        wins = self.record.get("windows") or []
        idx = [i for i, w in enumerate(wins) if float(w.get("p_several", 1.0)) < threshold]
        if not idx or len(self.win_embs) != len(wins):
            return None
        return np.mean(self.win_embs[idx], axis=0).astype(np.float32)


class ClipSet0122:
    def __init__(self):
        labels = json.loads((HERE / "labels.json").read_text())
        records = {r["key"]: r for r in json.loads((CACHE / "records.json").read_text())}
        npz = np.load(CACHE / "features.npz")
        row_of = {k: i for i, k in enumerate(npz["keys"].tolist())}
        self.emb_corvus = npz["emb_pure_corvus_mean"]
        self.emb_amecro = npz["emb_pure_amecro_mean"]
        win_embs_all = npz["win_embs"]
        win_rec = npz["win_rec"]

        by_rec = defaultdict(list)
        for wi, ri in enumerate(win_rec.tolist()):
            by_rec[ri].append(wi)

        self.clips: list[Clip0122] = []
        for lb in labels:
            k = lb["key"]
            if k not in records or k not in row_of:
                continue
            r_idx = row_of[k]
            w_idx = by_rec.get(r_idx, [])
            w_mat = win_embs_all[w_idx] if w_idx else np.zeros((0, 1024), dtype=np.float32)
            self.clips.append(Clip0122(lb, records[k], r_idx, w_mat))

    @staticmethod
    def cap_per_channel(clips: list[Clip0122], max_per: int = MAX_PER_CHANNEL) -> list[Clip0122]:
        taken = defaultdict(int)
        kept = []
        for c in sorted(clips, key=lambda x: x.key):
            if taken[c.channel] < max_per:
                taken[c.channel] += 1
                kept.append(c)
        return kept

    def select(
        self,
        group: str,
        state: str,
        *,
        disjoint_0104: bool = True,
        amecro_only: bool = False,
        region: str | None = None,
        strict: bool = False,
        cap: bool = True,
    ) -> list[Clip0122]:
        out = []
        for c in self.clips:
            if amecro_only:
                if not c.eligible_amecro:
                    continue
            else:
                if not c.eligible_corvus:
                    continue
            if disjoint_0104 and c.channel_overlap_0104:
                continue
            if c.predator_group != group or c.state != state:
                continue
            if region is not None and c.region != region:
                continue
            if strict and not c.strict:
                continue
            out.append(c)
        return self.cap_per_channel(out) if cap else out

    def inventory(self) -> dict:
        out = {
            "labelled_total": len(self.clips),
            "excluded_not_clean": sum(not c.clean for c in self.clips),
            "excluded_predator_not_visible_or_none": sum(
                c.clean and c.predator_group not in ("owl", "hawk", "eagle", "falcon") for c in self.clips
            ),
            "clean_confirmed_corvus": sum(c.eligible_corvus for c in self.clips),
            "clean_confirmed_corvus_disjoint_0104": sum(
                c.eligible_corvus and not c.channel_overlap_0104 for c in self.clips
            ),
            "clean_confirmed_amecro_disjoint_0104": sum(
                c.eligible_amecro and not c.channel_overlap_0104 for c in self.clips
            ),
        }
        for tag, pred_fn in [
            ("all_corvus_disjoint", lambda c: c.eligible_corvus and not c.channel_overlap_0104),
            ("strict_corvus_disjoint", lambda c: c.eligible_corvus and not c.channel_overlap_0104 and c.strict),
            ("all_amecro_disjoint", lambda c: c.eligible_amecro and not c.channel_overlap_0104),
            ("strict_amecro_disjoint", lambda c: c.eligible_amecro and not c.channel_overlap_0104 and c.strict),
            ("all_corvus_including_0104ch", lambda c: c.eligible_corvus),
        ]:
            cnt = Counter((c.predator_group, c.state) for c in self.clips if pred_fn(c))
            out[tag] = {f"{p}_{s}": n for (p, s), n in sorted(cnt.items())}
        return out


def train_frozen_0104_posture_probe():
    """Train frozen 0104 within-hawk perched (1) vs flying (0) BirdNET probe (27 vs 21)."""
    cs0104 = exp104.ClipSet()
    hp = cs0104.cap_per_channel(cs0104.cell("hawk", "perched", strict=False))
    hf = cs0104.cap_per_channel(cs0104.cell("hawk", "flying", strict=False))
    X = cs0104.emb[[c.row for c in hp + hf]]
    y = np.array([1] * len(hp) + [0] * len(hf))
    clf = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced", max_iter=2000),
    ).fit(X, y)
    return clf, len(hp), len(hf)


def score_frozen_probe(
    clf,
    emb_mat: np.ndarray,
    pos: list[Clip0122],
    neg: list[Clip0122],
    null_test: exp104.GroupedTest,
    pos_label: str = "perched",
    neg_label: str = "flying",
) -> dict:
    out = {
        "n": len(pos) + len(neg),
        f"n_{pos_label}": len(pos),
        f"n_{neg_label}": len(neg),
        "channels": len({c.channel for c in pos + neg}),
    }
    if len(pos) < 3 or len(neg) < 3:
        out["auc"] = None
        out["mw_p"] = None
        return out
    sp = clf.predict_proba(emb_mat[[c.row for c in pos]])[:, 1]
    sn = clf.predict_proba(emb_mat[[c.row for c in neg]])[:, 1]
    y = np.array([1] * len(pos) + [0] * len(neg))
    scores = np.concatenate([sp, sn])
    auc = float(roc_auc_score(y, scores))
    mw_p = float(mannwhitneyu(sp, sn, alternative="two-sided")[1])
    out["auc"] = round(auc, 4)
    out["ci_95"] = bootstrap_auc_ci(y, scores)
    out["mw_p"] = round(mw_p, 6)
    out[f"median_p_{pos_label}"] = round(float(np.median(sp)), 4)
    out[f"median_p_{neg_label}"] = round(float(np.median(sn)), 4)

    # Crowd-count null (0109 P(several)) directly as a 1-D score
    cp = np.array([c.p_several() for c in pos])
    cn = np.array([c.p_several() for c in neg])
    c_scores = np.concatenate([cp, cn])
    c_auc = float(roc_auc_score(y, c_scores))
    out["crowd_0109_null_auc"] = round(c_auc, 4)
    out["crowd_0109_median_pos"] = round(float(np.median(cp)), 4)
    out["crowd_0109_median_neg"] = round(float(np.median(cn)), 4)

    # 3-feature density null via channel-grouped CV
    D = np.array([c.density() for c in pos + neg], dtype=np.float64)
    g = np.array([c.channel for c in pos + neg])
    out["density_null"] = null_test.run(D, y, g, permute=False)
    return out


def eval_transitions(clf, cs: ClipSet0122) -> dict:
    """Primary 2: within-clip continuous-shot transitions (perched <-> flying)."""
    rows = []
    for c in cs.clips:
        if not c.eligible_corvus or not c.transitions:
            continue
        wins = c.record.get("windows") or []
        if len(wins) != len(c.win_embs) or not len(wins):
            continue
        logits = clf.decision_function(c.win_embs).astype(float)
        probs = clf.predict_proba(c.win_embs)[:, 1].astype(float)

        # Pick first valid continuous-shot transition by timestamp
        for tr in sorted(c.transitions, key=lambda x: float(x["t_s"])):
            if not tr.get("continuous_shot", True):
                continue
            t_s = float(tr["t_s"])
            ttype = tr["type"]
            if ttype not in ("perched_to_flying", "flying_to_perched"):
                continue
            pre_idx = [
                i for i, w in enumerate(wins)
                if w["start_s"] >= t_s - 18.0 and w["end_s"] <= t_s + 0.5
            ]
            post_idx = [
                i for i, w in enumerate(wins)
                if w["start_s"] >= t_s - 0.5 and w["end_s"] <= t_s + 18.0
            ]
            if not pre_idx or not post_idx:
                continue

            if ttype == "perched_to_flying":
                perched_idx, flying_idx = pre_idx, post_idx
            else:
                perched_idx, flying_idx = post_idx, pre_idx

            d_logit = float(np.mean(logits[perched_idx]) - np.mean(logits[flying_idx]))
            d_prob = float(np.mean(probs[perched_idx]) - np.mean(probs[flying_idx]))
            d_p_sev = float(
                np.mean([wins[i].get("p_several", 0.5) for i in perched_idx])
                - np.mean([wins[i].get("p_several", 0.5) for i in flying_idx])
            )
            d_caw_rate = float(
                np.mean([wins[i].get("caw_rate", 0.0) for i in perched_idx])
                - np.mean([wins[i].get("caw_rate", 0.0) for i in flying_idx])
            )
            d_duty = float(
                np.mean([wins[i].get("duty_cycle", 0.0) for i in perched_idx])
                - np.mean([wins[i].get("duty_cycle", 0.0) for i in flying_idx])
            )
            rows.append(
                {
                    "key": c.key,
                    "channel": c.channel,
                    "predator_group": c.predator_group,
                    "predator_seen": c.predator_seen,
                    "region": c.region,
                    "type": ttype,
                    "t_s": t_s,
                    "n_perched_w": len(perched_idx),
                    "n_flying_w": len(flying_idx),
                    "delta_logit_perched_minus_flying": round(d_logit, 4),
                    "delta_prob": round(d_prob, 4),
                    "delta_p_several": round(d_p_sev, 4),
                    "delta_caw_rate": round(d_caw_rate, 4),
                    "delta_duty_cycle": round(d_duty, 4),
                }
            )
            break

    n = len(rows)
    out = {
        "n_clips": n,
        "channels": len({r["channel"] for r in rows}),
        "power_status": "underpowered (<8 clips)" if n < 8 else "interpretable (>=8 clips)",
        "by_type": dict(Counter(r["type"] for r in rows)),
        "by_predator": dict(Counter(r["predator_group"] for r in rows)),
    }
    if n >= 1:
        dl = np.array([r["delta_logit_perched_minus_flying"] for r in rows])
        dp = np.array([r["delta_prob"] for r in rows])
        ds = np.array([r["delta_p_several"] for r in rows])
        dr = np.array([r["delta_caw_rate"] for r in rows])
        dd = np.array([r["delta_duty_cycle"] for r in rows])
        n_pos = int(np.sum(dl > 0))
        out["n_positive_delta"] = n_pos
        out["frac_positive"] = round(n_pos / n, 4)
        out["median_delta_logit"] = round(float(np.median(dl)), 4)
        out["mean_delta_logit"] = round(float(np.mean(dl)), 4)
        out["median_delta_prob"] = round(float(np.median(dp)), 4)
        out["median_delta_p_several"] = round(float(np.median(ds)), 4)
        out["median_delta_caw_rate"] = round(float(np.median(dr)), 4)
        out["median_delta_duty_cycle"] = round(float(np.median(dd)), 4)
        out["sign_test_p_one_sided"] = round(float(binomtest(n_pos, n, 0.5, alternative="greater").pvalue), 6)
        if n >= 5 and np.any(dl != 0):
            out["wilcoxon_p_one_sided"] = round(float(wilcoxon(dl, alternative="greater").pvalue), 6)
        else:
            out["wilcoxon_p_one_sided"] = None
    else:
        out["wilcoxon_p_one_sided"] = None
        out["sign_test_p_one_sided"] = None
    out["clips"] = rows
    return out


class ResidualisedGroupedTest:
    """5-fold channel-grouped ROC-AUC with nuisance matrix Z regressed out inside each fold."""

    def __init__(self, C: float = 0.05, n_perm: int = N_PERM):
        self.C = C
        self.n_perm = n_perm

    def _auc(self, X: np.ndarray, Z: np.ndarray, y: np.ndarray, groups: np.ndarray) -> float | None:
        n_splits = min(5, int(y.sum()), int((1 - y).sum()), len(set(groups)))
        if n_splits < 2:
            return None
        probs = np.zeros(len(y))
        Z1 = np.column_stack([np.ones(len(X)), Z])
        for tr, te in StratifiedGroupKFold(n_splits=n_splits).split(X, y, groups):
            if len(set(y[tr])) < 2:
                return None
            beta, *_ = np.linalg.lstsq(Z1[tr], X[tr], rcond=None)
            Xr = X - Z1 @ beta
            clf = make_pipeline(
                StandardScaler(),
                LogisticRegression(C=self.C, solver="liblinear", class_weight="balanced", max_iter=2000),
            ).fit(Xr[tr], y[tr])
            probs[te] = clf.predict_proba(Xr[te])[:, 1]
        return float(roc_auc_score(y, probs))

    def run(
        self,
        X: np.ndarray,
        Z: np.ndarray,
        y: np.ndarray,
        groups: np.ndarray,
        strata: np.ndarray | None = None,
    ) -> dict:
        obs = self._auc(X, Z, y, groups)
        out = {"n": int(len(y)), "pos": int(y.sum()), "neg": int((1 - y).sum()), "groups": int(len(set(groups)))}
        out["auc"] = None if obs is None else round(obs, 4)
        if obs is None:
            return out
        rng = np.random.default_rng(42)
        if strata is None:
            strata = np.zeros(len(y), dtype=int)
        dom_groups = {}
        for d_val in sorted(set(strata.tolist())):
            m = strata == d_val
            ug = np.array(sorted(set(groups[m])))
            gy = np.array([int(round(float(np.mean(y[(groups == g) & m])))) for g in ug])
            dom_groups[d_val] = (ug, gy)
        vals = []
        for _ in range(self.n_perm):
            mp = {}
            for d_val, (ug, gy) in dom_groups.items():
                mp.update(zip(ug, rng.permutation(gy)))
            py = np.array([mp[g] for g in groups])
            a = self._auc(X, Z, py, groups)
            if a is not None:
                vals.append(a)
        out["perm_p"] = round((sum(v >= obs for v in vals) + 1) / (len(vals) + 1), 4)
        out["perm_mean"] = round(float(np.mean(vals)), 4) if vals else None
        return out


def eval_pooled_perched_owl_vs_hawk(cs0122: ClipSet0122) -> dict:
    """S3: Zero-shot transfer of 0104+0116 perched owl vs hawk onto 0122, plus 3-domain
    pooled strict perched owl vs hawk (0104 + 0116 + 0122)."""
    # 1. Load 0104 strict perched owl & hawk
    cs0104 = exp104.ClipSet()
    o04 = cs0104.cap_per_channel(cs0104.cell("owl", "perched", strict=True))
    h04 = cs0104.cap_per_channel(cs0104.cell("hawk", "perched", strict=True))
    X04 = cs0104.emb[[c.row for c in o04 + h04]]
    y04 = np.array([1] * len(o04) + [0] * len(h04))
    g04 = np.array([f"v04:{c.channel}" for c in o04 + h04])

    # 2. Load 0116 strict archive perched owl & hawk
    coded = json.loads((EXP116 / "checklist_posture_labels.json").read_text())
    meta_102 = {r["id"]: r for r in json.loads((sets112.ARCHIVE_CACHE / "records.json").read_text())}
    labs_102 = {r["id"]: r for r in json.loads((sets112.EXP102 / "labels.json").read_text())}
    import sqlite3

    con = sqlite3.connect(f"file:{sets112.DB}?mode=ro", uri=True)
    rec_map = {
        rid: (rec or f"rec:{rid}").strip().lower()
        for rid, rec in con.execute("SELECT id, recordist FROM recordings").fetchall()
    }
    con.close()

    exp112_eval = load_module("exp112_0122", EXP112 / "evaluate.py")
    reps = exp112_eval.Representations()
    X16_list, y16_list, g16_list = [], [], []
    for c in coded["labels"]:
        rid = c["id"]
        if c["posture"] != "perched":
            continue
        m102 = meta_102.get(rid, {})
        l102 = labs_102.get(rid, {})
        if l102.get("pred_vocal") or c.get("pred_vocal_checklist") or float(m102.get("max_raptor_conf", 0.0)) >= 0.05:
            continue
        key = f"a{rid}"
        if not sets112.WindowTable.exists(key):
            continue
        tbl = sets112.WindowTable(key)
        if float(tbl.raptor.max()) >= 0.05:
            continue
        pure = tbl.pure() & (tbl.raptor < 0.05)
        if not pure.any():
            continue
        vec = reps.window_mean("birdnet", tbl, pure)
        if vec is None:
            continue
        X16_list.append(vec)
        y16_list.append(1 if c["context"] == "owl_mobbing" else 0)
        g16_list.append(f"a16:{rec_map.get(rid, f'rec:{rid}')}")

    X16 = np.stack(X16_list)
    y16 = np.array(y16_list)
    g16 = np.array(g16_list)

    # Fit frozen 0104+0116 probe (domain residualized)
    X_tr = np.vstack([X16, X04])
    y_tr = np.concatenate([y16, y04])
    d_tr = np.array([0] * len(y16) + [1] * len(y04))
    z_tr = np.column_stack([np.ones(len(X_tr)), d_tr])
    beta_tr, *_ = np.linalg.lstsq(z_tr, X_tr, rcond=None)
    X_tr_r = X_tr - z_tr @ beta_tr
    frozen_probe = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced", max_iter=2000),
    ).fit(X_tr_r, y_tr)

    # New 0122 strict perched owl vs hawk (channel-disjoint from 0104)
    o22_am = cs0122.select("owl", "perched", disjoint_0104=True, amecro_only=True, strict=True)
    h22_am = cs0122.select("hawk", "perched", disjoint_0104=True, amecro_only=True, strict=True)
    o22_cv = cs0122.select("owl", "perched", disjoint_0104=True, amecro_only=False, strict=True)
    h22_cv = cs0122.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=True)

    null_test = exp104.GroupedTest(C=0.5)
    out = {
        "zero_shot_0104_0116_to_0122_amecro_strict": score_frozen_probe(
            frozen_probe, cs0122.emb_amecro, o22_am, h22_am, null_test, "owl", "hawk"
        ),
        "zero_shot_0104_0116_to_0122_allcorvus_strict": score_frozen_probe(
            frozen_probe, cs0122.emb_corvus, o22_cv, h22_cv, null_test, "owl", "hawk"
        ),
    }

    # 3-domain pooled strict perched owl vs hawk
    res_test = ResidualisedGroupedTest(C=0.05, n_perm=N_PERM)
    for tag, o22, h22, emb22 in [
        ("pooled_0104_0116_0122_amecro_strict", o22_am, h22_am, cs0122.emb_amecro),
        ("pooled_0104_0116_0122_allcorvus_strict", o22_cv, h22_cv, cs0122.emb_corvus),
    ]:
        X22 = emb22[[c.row for c in o22 + h22]] if (o22 or h22) else np.zeros((0, 1024), dtype=np.float32)
        y22 = np.array([1] * len(o22) + [0] * len(h22), dtype=int)
        g22 = np.array([f"v22:{c.channel}" for c in o22 + h22])
        X_all = np.vstack([X16, X04, X22])
        y_all = np.concatenate([y16, y04, y22])
        g_all = np.concatenate([g16, g04, g22])
        dom = np.array([0] * len(y16) + [1] * len(y04) + [2] * len(y22))
        ohe = OneHotEncoder(sparse_output=False).fit_transform(dom.reshape(-1, 1))[:, 1:]
        r = res_test.run(X_all, ohe, y_all, g_all, strata=dom)
        r["counts_by_domain"] = {
            "0116_archive": {"owl": int(y16.sum()), "hawk": int((1 - y16).sum())},
            "0104_video": {"owl": int(y04.sum()), "hawk": int((1 - y04).sum())},
            "0122_video": {"owl": int(y22.sum()), "hawk": int((1 - y22).sum())},
        }
        out[tag] = r
    return out


def main():
    cs = ClipSet0122()
    run = Run("0122 confirmatory posture, transitions, and perched predator eval", ["primaries", "secondaries"])
    emb_test = exp104.GroupedTest(C=0.05)
    null_test = exp104.GroupedTest(C=0.5)
    res_test = ResidualisedGroupedTest(C=0.05, n_perm=N_PERM)

    clf_0104, n04_p, n04_f = train_frozen_0104_posture_probe()

    report = {
        "inventory": cs.inventory(),
        "frozen_0104_hawk_posture_probe_train": {"n_perched": n04_p, "n_flying": n04_f},
    }

    with run.stage("primaries") as st:
        # Primary 1: Frozen 0104 hawk posture probe -> new channel-disjoint clean hawks (all Corvus)
        hp_cv = cs.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=False)
        hf_cv = cs.select("hawk", "flying", disjoint_0104=True, amecro_only=False, strict=False)
        p1 = score_frozen_probe(clf_0104, cs.emb_corvus, hp_cv, hf_cv, null_test)

        # Subgroup diagnostics beside Primary 1
        hp_na = cs.select("hawk", "perched", disjoint_0104=True, amecro_only=True, strict=False)
        hf_na = cs.select("hawk", "flying", disjoint_0104=True, amecro_only=True, strict=False)
        hp_eu = cs.select("hawk", "perched", disjoint_0104=True, region="eurasia", strict=False)
        hf_eu = cs.select("hawk", "flying", disjoint_0104=True, region="eurasia", strict=False)
        hp_st = cs.select("hawk", "perched", disjoint_0104=True, amecro_only=False, strict=True)
        hf_st = cs.select("hawk", "flying", disjoint_0104=True, amecro_only=False, strict=True)
        p1["subgroups"] = {
            "na_amecro_only": score_frozen_probe(clf_0104, cs.emb_amecro, hp_na, hf_na, null_test),
            "eurasia_corvus_only": score_frozen_probe(clf_0104, cs.emb_corvus, hp_eu, hf_eu, null_test),
            "strict_zero_raptor_all_corvus": score_frozen_probe(clf_0104, cs.emb_corvus, hp_st, hf_st, null_test),
        }
        st.update(1, 3)

        # Primary 2: Within-clip continuous-shot transitions
        p2 = eval_transitions(clf_0104, cs)
        st.update(2, 3)

        # Primary 3: Frozen 0104 hawk posture probe -> new channel-disjoint clean eagles
        ep_cv = cs.select("eagle", "perched", disjoint_0104=True, amecro_only=False, strict=False)
        ef_cv = cs.select("eagle", "flying", disjoint_0104=True, amecro_only=False, strict=False)
        p3 = score_frozen_probe(clf_0104, cs.emb_corvus, ep_cv, ef_cv, null_test)
        ep_st = cs.select("eagle", "perched", disjoint_0104=True, amecro_only=False, strict=True)
        ef_st = cs.select("eagle", "flying", disjoint_0104=True, amecro_only=False, strict=True)
        p3["strict_zero_raptor"] = score_frozen_probe(clf_0104, cs.emb_corvus, ep_st, ef_st, null_test)
        st.update(3, 3)

        holm_prim = holm_adjust(
            {
                "P1_hawk_posture_zeroshot": p1.get("mw_p"),
                "P2_within_clip_transitions": p2.get("wilcoxon_p_one_sided")
                if p2.get("n_clips", 0) >= 8
                else None,
                "P3_eagle_posture_zeroshot": p3.get("mw_p"),
            }
        )
        report["PRIMARY_1_within_hawk_posture_zeroshot"] = p1
        report["PRIMARY_2_within_clip_transitions"] = p2
        report["PRIMARY_3_within_eagle_posture_zeroshot"] = p3
        report["PRIMARY_HOLM_P"] = holm_prim

    with run.stage("secondaries") as st:
        # S1: Fresh within-batch CV (no 0104 training data)
        def run_cv(pos_c: list[Clip0122], neg_c: list[Clip0122], emb_mat: np.ndarray) -> dict:
            if len(pos_c) < 3 or len(neg_c) < 3:
                return {"n": len(pos_c) + len(neg_c), "pos": len(pos_c), "neg": len(neg_c), "auc": None}
            all_c = pos_c + neg_c
            X = emb_mat[[c.row for c in all_c]]
            D = np.array([c.density() for c in all_c], dtype=np.float64)
            y = np.array([1] * len(pos_c) + [0] * len(neg_c))
            g = np.array([c.channel for c in all_c])
            r = emb_test.run(X, y, g, permute=True)
            r["density_null"] = null_test.run(D, y, g, permute=False)
            return r

        s1 = {
            "hawk_all_corvus_cv": run_cv(hp_cv, hf_cv, cs.emb_corvus),
            "hawk_na_amecro_cv": run_cv(hp_na, hf_na, cs.emb_amecro),
            "hawk_eurasia_cv": run_cv(hp_eu, hf_eu, cs.emb_corvus),
            "hawk_strict_cv": run_cv(hp_st, hf_st, cs.emb_corvus),
            "eagle_all_corvus_cv": run_cv(ep_cv, ef_cv, cs.emb_corvus),
        }
        st.update(1, 3)

        # S2: Crowd-size controlled posture
        s2 = {}
        for name, pos_c, neg_c in [("hawk", hp_cv, hf_cv), ("eagle", ep_cv, ef_cv)]:
            if len(pos_c) >= 4 and len(neg_c) >= 4:
                all_c = pos_c + neg_c
                X = cs.emb_corvus[[c.row for c in all_c]]
                Z = np.array([c.density() + [c.p_several()] for c in all_c], dtype=np.float64)
                y = np.array([1] * len(pos_c) + [0] * len(neg_c))
                g = np.array([c.channel for c in all_c])
                s2[f"{name}_residualised_density_and_crowd_cv"] = res_test.run(X, Z, y, g)

            # Single-bird-only windows (P(several) < 0.5)
            sb_p = [(c, c.single_bird_mean_emb(0.5)) for c in pos_c]
            sb_n = [(c, c.single_bird_mean_emb(0.5)) for c in neg_c]
            sb_p = [(c, v) for c, v in sb_p if v is not None]
            sb_n = [(c, v) for c, v in sb_n if v is not None]
            if len(sb_p) >= 3 and len(sb_n) >= 3:
                sp = clf_0104.predict_proba(np.stack([v for _, v in sb_p]))[:, 1]
                sn = clf_0104.predict_proba(np.stack([v for _, v in sb_n]))[:, 1]
                ysb = np.array([1] * len(sb_p) + [0] * len(sb_n))
                sc = np.concatenate([sp, sn])
                s2[f"{name}_single_bird_windows_zeroshot"] = {
                    "n_perched": len(sb_p),
                    "n_flying": len(sb_n),
                    "auc": round(float(roc_auc_score(ysb, sc)), 4),
                    "ci_95": bootstrap_auc_ci(ysb, sc),
                    "mw_p": round(float(mannwhitneyu(sp, sn, alternative="two-sided")[1]), 6),
                }
        st.update(2, 3)

        # S3: Pooled strict perched owl vs hawk + perched eagle vs hawk/owl
        s3 = eval_pooled_perched_owl_vs_hawk(cs)
        op_cv = cs.select("owl", "perched", disjoint_0104=True, amecro_only=False, strict=False)
        op_st = cs.select("owl", "perched", disjoint_0104=True, amecro_only=False, strict=True)
        s3["perched_eagle_vs_perched_hawk_nonstrict_cv"] = run_cv(ep_cv, hp_cv, cs.emb_corvus)
        s3["perched_eagle_vs_perched_hawk_strict_cv"] = run_cv(ep_st, hp_st, cs.emb_corvus)
        s3["perched_eagle_vs_perched_owl_nonstrict_cv"] = run_cv(ep_cv, op_cv, cs.emb_corvus)
        s3["perched_eagle_vs_perched_owl_strict_cv"] = run_cv(ep_st, op_st, cs.emb_corvus)
        s3["perched_owl_vs_perched_hawk_0122_only_nonstrict_cv"] = run_cv(op_cv, hp_cv, cs.emb_corvus)
        s3["perched_owl_vs_perched_hawk_0122_only_strict_cv"] = run_cv(op_st, hp_st, cs.emb_corvus)
        st.update(3, 3)

        report["S1_fresh_within_batch_cv"] = s1
        report["S2_crowd_controlled_posture"] = s2
        report["S3_perched_predator_identity"] = s3

    (HERE / "results.json").write_text(json.dumps(report, indent=2))
    p1 = report["PRIMARY_1_within_hawk_posture_zeroshot"]
    p2 = report["PRIMARY_2_within_clip_transitions"]
    p3 = report["PRIMARY_3_within_eagle_posture_zeroshot"]
    run.note(
        f"P1 hawk posture ZS={p1.get('auc')} (p={p1.get('mw_p')}); "
        f"P2 transitions n={p2.get('n_clips')} pos={p2.get('n_positive_delta')}/{p2.get('n_clips')} (p={p2.get('wilcoxon_p_one_sided')}); "
        f"P3 eagle posture ZS={p3.get('auc')} (p={p3.get('mw_p')})"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
