"""Score the matched draws, or reproduce the report from just the saved decisions."""

import argparse
import gzip
import io
import json

import numpy as np

from crowgpt.progress import Run
from region_contrasts import DRAWS, E, W, Experiment, verdict
from study import ARMS, HERE, N_PER_PIN, N_PINS, SPLIT, digest, write

TABLE = HERE / "decisions.csv.gz"
COLUMNS = ("id", "samples", "isolated", "crow", "west", "six", "gap_crow", "west_gap", "gap_model")


def predict(judge, ledger, kind="generated"):
    import joblib
    from calibrate import JUDGES, chances
    from hear import load

    assert judge["split_sha256"] == ledger["split_hash"] == digest(SPLIT)
    assert digest(JUDGES) == judge["judges_sha256"]
    models = joblib.load(JUDGES)
    data = load(kind)
    order = np.argsort(data["ids"])
    assert np.array_equal(data["ids"][order], np.arange(N_PER_PIN * N_PINS * len(ARMS)))
    six = chances(models["six"], data["voice"])
    return np.stack([
        data["ids"], data["lengths"], data["isolated"], data["crow"],
        chances(models["west_east"], data["voice"])[:, 0],
        np.where(np.isfinite(six[:, 0]), six.argmax(1), np.nan),
        data["gap_crow"], chances(models["west_east"], data["gap"])[:, 0],
        chances(models["gaps"], data["gap"])[:, 0],
    ], axis=1)[order]


def save_decisions(table, path=TABLE):
    out = io.StringIO()
    np.savetxt(out, table, delimiter=",", fmt="%.17g", header=",".join(COLUMNS), comments="")
    path.write_bytes(gzip.compress(out.getvalue().encode(), mtime=0))


def grid(table, ledger):
    pins = ledger["pins"]
    assert ledger["arms"] == list(ARMS) and ledger["per_pin"] == N_PER_PIN and len(pins) == N_PINS
    assert np.array_equal(table[:, 0], np.arange(N_PER_PIN * N_PINS * len(ARMS)))
    result = {k: table[:, j].reshape(len(pins), N_PER_PIN, len(ARMS)) for j, k in enumerate(COLUMNS)}
    assert np.array_equal(result["isolated"] > 0, np.isfinite(result["west"]))
    assert np.array_equal(result["isolated"] > 0, np.isfinite(result["six"]))
    assert np.array_equal(np.isfinite(result["west_gap"]), np.isfinite(result["gap_model"]))
    return result


def votes(prob):
    return np.where(np.isfinite(prob), prob >= .5, np.nan)


def totals(raw, j):
    lengths = raw["samples"][:, :, j]
    calls = raw["isolated"][:, :, j]
    scores = raw["crow"][:, :, j]
    gap_crow = raw["gap_crow"][:, :, j]
    return {
        "draws": lengths.size, "empty": int((lengths == 0).sum()),
        "median_seconds": float(np.median(lengths) / 24_000),
        "mean_seconds": float(lengths.mean() / 24_000),
        "isolated": int((calls > 0).sum()), "missing": int((calls == 0).sum()),
        "median_crow": float(np.nanmedian(scores)) if np.isfinite(scores).any() else None,
        "confident": int((scores >= .5).sum()), "gaps": int(np.isfinite(gap_crow).sum()),
        "confident_gaps": int((gap_crow >= .5).sum()),
    }


def report(raw, ledger, judge, memo, progress=None, draws=DRAWS):
    def step(i):
        if progress:
            progress(i, 6)

    call, gap, other = [votes(raw[k]) for k in ("west", "west_gap", "gap_model")]
    plan = Experiment(ledger["pins"], N_PER_PIN, draws)
    result = {
        "requested": list(ARMS), "per_request": {name: totals(raw, j) for j, name in enumerate(ARMS)},
        "draws": call.size, "with_calls": int(np.isfinite(call).sum()),
        "bootstrap_draws": draws, "calls": plan.binary(call),
        "probabilities": plan.binary(raw["west"]),
    }
    step(1)
    result["six"] = plan.six(raw["six"])
    result["verdict"] = verdict(result["calls"], result["six"], judge["judge_pass"], memo["flag"])
    result["missing_at_chance"] = plan.binary(np.nan_to_num(call, nan=.5))
    result["confident"] = plan.binary(np.where(raw["crow"] >= .5, call, np.nan))
    step(2)
    both = np.isfinite(call) & np.isfinite(gap)
    result["background"] = {
        "call_judge_on_gaps": plan.binary(gap), "gap_judge_on_gaps": plan.binary(other),
        "both_scored": int(both.sum()), "calls_on_same": plan.binary(np.where(both, call, np.nan)),
        "gaps_on_same": plan.binary(np.where(both, gap, np.nan)),
        "gap_judge_on_same": plan.binary(np.where(both, other, np.nan)),
        "difference_of_separations": plan.compare(call, gap),
        "difference_from_gap_judge": plan.compare(call, other),
    }
    step(3)
    all_five = np.isfinite(call[..., W + E]).all(-1)
    quiet = raw["gap_crow"] < .02
    result["supplementary"] = {
        "all_five_present": int(all_five.sum()),
        "all_five_scored": plan.binary(np.where(all_five[:, :, None], call, np.nan)),
        "call_judge_on_quiet_gaps_crow_under_002": plan.binary(np.where(quiet, gap, np.nan)),
        "confident_minus_quiet_gap": plan.compare(np.where(raw["crow"] >= .5, call, np.nan),
                                                 np.where(quiet, gap, np.nan)),
    }
    step(4)
    by_batch = Experiment(ledger["pins"], N_PER_PIN, draws, block_size=ledger["batch"])
    result["supplementary"]["resample_whole_seed_batches"] = by_batch.binary(call)["balanced"]
    step(5)
    result["inputs"] = {"model_sha256": ledger["model_hash"], "split_sha256": ledger["split_hash"],
                        "judge_sha256": judge["judges_sha256"]}
    step(6)
    return result


def main(replay):
    with Run("0625 region results", ["score"]).stage("score") as stage:
        judge, ledger, memo = [json.loads((HERE / f"{name}.json").read_text())
                               for name in ("judge", "draws", "memorisation")]
        assert memo["split_hash"] == ledger["split_hash"] == judge["split_sha256"]
        assert memo["model_hash"] == ledger["model_hash"]
        assert memo["generated"] == N_PER_PIN * N_PINS * len(ARMS)
        if not replay:
            save_decisions(predict(judge, ledger))
        data = grid(np.loadtxt(TABLE, delimiter=",", skiprows=1), ledger)
        result = report(data, ledger, judge, memo, stage.update)
        result["inputs"]["decisions_sha256"] = digest(TABLE)
        if replay:
            assert result == json.loads((HERE / "results.json").read_text())
            print("Reproduced results.json from saved decisions")
        else:
            write(HERE / "results.json", result)
        print(result["verdict"])
        for name in ("calls", "six", "missing_at_chance", "confident"):
            print(name, result[name]["balanced"])
        print("Interior minus East", result["calls"]["interior_minus_east"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true", help="check results without models or corpus")
    main(parser.parse_args().replay)
