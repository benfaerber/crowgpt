"""Exploratory follow-up for 0628: diagnose 2x octave-doubling in European crow pitch
and test octave-folded (all 1,000 people) + core <650 Hz fundamental pitch across
species, archives, longitude, and UK vs. France vs. Germany.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MEASURED = ROOT / "data" / "experiments" / HERE.name / "measured.json"
RNG_SEED = 6280
BOOT = 5000


def boot_diff(a, b, rng):
    a, b = np.asarray(a, float), np.asarray(b, float)
    diff = float(b.mean() - a.mean())
    ia = rng.integers(0, len(a), size=(BOOT, len(a)))
    ib = rng.integers(0, len(b), size=(BOOT, len(b)))
    boots = b[ib].mean(1) - a[ia].mean(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    pooled = np.concatenate([a, b])
    na = len(a)
    ge = sum(abs(rng.permutation(pooled)[na:].mean() - rng.permutation(pooled)[:na].mean()) >= abs(diff) for _ in range(2000))
    # Proper single permutation per draw
    ge = 0
    for _ in range(BOOT):
        perm = rng.permutation(pooled)
        if abs(perm[na:].mean() - perm[:na].mean()) >= abs(diff):
            ge += 1
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "hz_a": round(float(440.0 * 2 ** (a.mean() / 12.0)), 1),
        "hz_b": round(float(440.0 * 2 ** (b.mean() / 12.0)), 1),
        "diff_st": round(diff, 4),
        "ci": [round(float(lo), 4), round(float(hi), 4)],
        "p": round(float((ge + 1) / (BOOT + 1)), 5),
    }


def boot_slope(x, y, rng):
    x, y = np.asarray(x, float), np.asarray(y, float)
    xc = x - x.mean()
    slope = float(np.dot(xc, y - y.mean()) / np.dot(xc, xc))
    r = float(np.corrcoef(x, y)[0, 1])
    idx = rng.integers(0, len(x), size=(BOOT, len(x)))
    xb, yb = x[idx], y[idx]
    xbc = xb - xb.mean(1, keepdims=True)
    ybc = yb - yb.mean(1, keepdims=True)
    slopes = (xbc * ybc).sum(1) / (xbc**2).sum(1)
    lo, hi = np.percentile(slopes, [2.5, 97.5])
    ge = 0
    for _ in range(BOOT):
        yp = rng.permutation(y)
        s = float(np.dot(xc, yp - yp.mean()) / np.dot(xc, xc))
        if abs(s) >= abs(slope):
            ge += 1
    return {
        "n": int(len(x)),
        "r": round(r, 4),
        "slope_per_10deg_east": round(slope * 10.0, 4),
        "ci": [round(float(lo * 10.0), 4), round(float(hi * 10.0), 4)],
        "p": round(float((ge + 1) / (BOOT + 1)), 5),
    }


def main():
    m = json.loads(MEASURED.read_text())
    rng = np.random.default_rng(RNG_SEED)

    # Diagnostic: share of recordings hitting >=650 Hz 2x octave ceiling
    diag = {}
    for sp in ("carrion-crow", "hooded-crow"):
        hz = np.array([r["pitch_cep_hz"] for r in m if r["species"] == sp])
        diag[sp] = {
            "n_recordings": int(len(hz)),
            "share_ge_650hz": round(float((hz >= 650.0).mean()), 4),
            "median_hz": round(float(np.median(hz)), 1),
        }

    # Aggregate person-level octave-folded (f0 = hz/2 if hz >= 650 else hz)
    g_all = defaultdict(list)
    g_core = defaultdict(list)
    for r in m:
        hz = r["pitch_cep_hz"]
        f0 = hz / 2.0 if hz >= 650.0 else hz
        r2 = dict(r, f0_st=float(12.0 * np.log2(f0 / 440.0)))
        g_all[r["person"]].append(r2)
        if hz < 650.0:
            g_core[r["person"]].append(r2)

    def to_people(groups):
        out = []
        for rs in groups.values():
            out.append(
                {
                    "species": rs[0]["species"],
                    "archive": rs[0]["archive"],
                    "lat": float(np.median([r["lat"] for r in rs])),
                    "lng": float(np.median([r["lng"] for r in rs])),
                    "dist": float(np.median([r["dist_hybrid_km"] for r in rs])),
                    "f0_st": float(np.median([r["f0_st"] for r in rs])),
                }
            )
        return out

    ppl_all = to_people(g_all)
    ppl_core = to_people(g_core)

    def species_checks(ppl):
        return {
            "all": boot_diff([p["f0_st"] for p in ppl if p["species"] == "carrion-crow"], [p["f0_st"] for p in ppl if p["species"] == "hooded-crow"], rng),
            "xeno_canto": boot_diff([p["f0_st"] for p in ppl if p["species"] == "carrion-crow" and p["archive"] == "xeno-canto"], [p["f0_st"] for p in ppl if p["species"] == "hooded-crow" and p["archive"] == "xeno-canto"], rng),
            "other_archives": boot_diff([p["f0_st"] for p in ppl if p["species"] == "carrion-crow" and p["archive"] != "xeno-canto"], [p["f0_st"] for p in ppl if p["species"] == "hooded-crow" and p["archive"] != "xeno-canto"], rng),
        }

    # Within-species geography on octave-folded pitch (all 1,000 people)
    cont = [p for p in ppl_all if not (p["lng"] < 2.0 and p["lat"] > 49.5)]
    c_cont = [p for p in cont if p["species"] == "carrion-crow"]
    h_cont = [p for p in cont if p["species"] == "hooded-crow"]
    c_uk = [p for p in ppl_all if p["species"] == "carrion-crow" and p["lng"] < 2.0 and p["lat"] > 49.5]
    c_fr = [p for p in c_cont if p["lng"] < 6.0]
    c_de = [p for p in c_cont if p["lng"] >= 6.0]

    # Joint OLS: f0_st ~ species + lng + lat (continental)
    X = np.column_stack(
        [
            np.ones(len(cont)),
            [1.0 if p["species"] == "hooded-crow" else 0.0 for p in cont],
            [p["lng"] / 10.0 for p in cont],
            [p["lat"] / 10.0 for p in cont],
        ]
    )
    y = np.array([p["f0_st"] for p in cont])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    # Bootstrap OLS coefficients
    idx = rng.integers(0, len(cont), size=(BOOT, len(cont)))
    betas = np.empty((BOOT, 4))
    for i in range(BOOT):
        betas[i] = np.linalg.lstsq(X[idx[i]], y[idx[i]], rcond=None)[0]
    ols = {}
    for j, name in enumerate(["intercept", "hooded_effect_st", "per_10deg_east_st", "per_10deg_north_st"]):
        lo, hi = np.percentile(betas[:, j], [2.5, 97.5])
        ols[name] = {"est": round(float(beta[j]), 4), "ci": [round(float(lo), 4), round(float(hi), 4)]}

    out = {
        "octave_doubling_diagnostic": diag,
        "octave_folded_all_1000": species_checks(ppl_all),
        "unfolded_core_under_650hz": species_checks(ppl_core),
        "longitude_slope_continental_folded": {
            "carrion_crow": boot_slope([p["lng"] for p in c_cont], [p["f0_st"] for p in c_cont], rng),
            "hooded_crow": boot_slope([p["lng"] for p in h_cont], [p["f0_st"] for p in h_cont], rng),
        },
        "carrion_regions_folded": {
            "uk_minus_germany": boot_diff([p["f0_st"] for p in c_de], [p["f0_st"] for p in c_uk], rng),
            "france_iberia_minus_germany": boot_diff([p["f0_st"] for p in c_de], [p["f0_st"] for p in c_fr], rng),
            "uk_minus_france_iberia": boot_diff([p["f0_st"] for p in c_fr], [p["f0_st"] for p in c_uk], rng),
        },
        "continental_ols_folded": ols,
    }
    (HERE / "exploratory.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
