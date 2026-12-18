import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

sys.path.insert(0, str(HERE.parent / "0532-correcting-arrival-times"))
import array_fit as fit  # isort: skip

tr = fit.tr
OUT = co.ROOT.parent.parent / "experiments" / HERE.name


def independent(x, birds, mics, clocks):
    # Direct sum over positive frequencies. No lag table, interpolation or inverse FFT.
    n = tr.fft.next_fast_len(len(x) + 256, real=True)
    freq = np.fft.rfftfreq(n, d=1 / 24414)
    ok = (freq > 500) & (freq <= 5000)
    bins = np.flatnonzero(ok)
    spectrum = np.fft.rfft((x - x.mean(axis=0)).T, n=n)[:, ok]
    out = []
    for p in birds:
        times = np.sqrt(np.sum((mics - p) ** 2, axis=1)) * 24414 / 343000 + clocks
        pair = []
        for i in range(5):
            for j in range(i + 1, 5):
                lag = round(times[i] - times[j])
                phi = np.angle(spectrum[i]) - np.angle(spectrum[j])
                dt = np.arange(lag - 2, lag + 3)
                value = np.cos(phi + 2 * np.pi / n * dt[:, None] * bins)
                pair.append(float(value.mean(1).max()))
        out.append(np.mean(pair))
    return np.array(out)


def solve(z, rows, settings, verify=True):
    from collections import defaultdict

    methods = defaultdict(lambda: np.zeros_like(z["valid"], dtype=float))
    diagnostics = []
    pos = z["poses"][:, :, 0]
    for g, cfg in zip(np.unique(z["groups"]), settings, strict=True):
        ok = z["groups"] == g
        c = z["voice"][ok]
        for name in ["fixed", "shift", "both"]:
            x = cfg[name]
            m, clk = np.asarray(x["mics"]), np.asarray(x["clock"])
            t = fit.loc(pos[ok], m, clk)
            v = tr.lookup(c, t, half=2)
            methods[name][ok] = v.mean(2)
            if name == "both":
                if verify:
                    for j in np.where(ok)[0][::64]:
                        alt = independent(tr.load_audio(rows[j]), pos[j, z["valid"][j]], m, clk)
                        err = float(np.max(abs(alt - methods["both"][j, z["valid"][j]])))
                        assert err < 1.0e-8
                        diagnostics.append(err)
                methods["side"][ok] = v[:, :, (fit.I == 1) & (fit.J == 3)].mean(2)
                methods["wide"][ok] = tr.lookup(c, t, half=20).mean(2)
                methods["point"][ok] = tr.lookup(c, t).mean(2)
    rng = np.random.default_rng(533)
    for i, v in enumerate(z["valid"]):
        methods["scrambled"][i, v] = rng.permutation(methods["both"][i, v])
    loud = tr.MICS[z["levels"].argmax(1)]
    methods["loud"] = -np.linalg.norm(pos - loud[:, None], axis=2)
    methods["chance"] = np.zeros_like(z["valid"], dtype=float)
    return methods, diagnostics


def paired_diff(z, rows, score):
    q = tr.wins(z, score["both"])
    p = tr.wins(z, score["fixed"])
    date = np.array([r["date"] for r in rows])
    out = []
    for g in np.unique(z["groups"]):
        use = z["groups"] == g
        days = np.unique(date[use])
        by_day = []
        for d in days:
            mask = use & (date == d)
            other = use & ~mask
            by_day.append(
                {
                    "n": int(mask.sum()),
                    "new": float(q[mask].mean()),
                    "base": float(p[mask].mean()),
                    "gain_omit": float((q[other] - p[other]).mean()),
                    "accuracy_omit": float(q[other].mean()),
                }
            )
        out.append({"n": int(use.sum()), "gain": float((q[use] - p[use]).mean()), "days": by_day})
    return out


def power_agreement(rows, z, primary, other):
    ids = {r["id"]: i for i, r in enumerate(rows)}
    ok = np.zeros(len(rows), bool)
    confirmed = np.zeros_like(ok)
    for q in other:
        if q["id"] not in ids:
            continue
        k = ids[q["id"]]
        ok[k] = True
        confirmed[k] = q["both"][0][0] > 0
    assert np.all(z["shared"][ok] >= 0.02)
    scores = tr.wins(z, primary)
    return {
        label: {"n": int(m.sum()), "correct": float(scores[m].sum())}
        for label, m in [("checked", ok), ("both_high", confirmed), ("unclear", ok & ~confirmed)]
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    job = Run("0533 Unfamiliar birds", ["prepare", "score", "audit"])
    with job.stage("prepare") as stage:
        rows, marks = tr.subset("remaining")
        assert len(rows) == 2304
        z = tr.prepare(rows, marks, stage, bands={"voice": (500, 5000, 1.0)})
        with np.load(tr.OUT / "development.npz") as t:
            assert not set(t["event"]) & set(z["event"])
            assert np.array_equal(np.unique(t["groups"]), np.unique(z["groups"]))
        np.savez(OUT / "held.npz", **z)
    with job.stage("score"):
        settings = json.loads((fit.HERE / "results.json").read_text())["settings"]
        methods, check = solve(z, rows, settings)
        np.savez(OUT / "scores.npz", event=z["event"], **methods)
        reports = {k: tr.summaries(z, v) for k, v in methods.items()}
    with job.stage("audit"):
        group = paired_diff(z, rows, methods)
        refs = json.loads((OUT.parent / "0526-the-same-waveform" / "individual.json").read_text())
        report = {
            "scores": reports,
            "day_check": group,
            "verification": {"n": len(check), "max_error": max(check)},
            "sensors": power_agreement(rows, z, methods["both"], refs),
        }
        report["passes"] = all(
            v["all"]["accuracy"] >= 0.7 and u["gain"] >= 0.10
            for v, u in zip(reports["both"]["groups"], group, strict=True)
        )
        (HERE / "results.json").write_text(json.dumps(report, allow_nan=False, indent=1) + "\n")
    return report
