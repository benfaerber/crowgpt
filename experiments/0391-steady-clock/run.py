"""Check influence, independently recount and randomize around fitted beats."""

from steady import HERE, centre, influence, j, rotate_jitter, simulations  # isort: skip
import json

import audit
from crowgpt.progress import Run


def run():
    progress = Run("0391 Keeping a steady beat", ["audit", "jitter", "centred", "limited"])
    with progress.stage("audit") as stage:
        review = audit.run()
        bouts = [b for b in j.c.load()[0] if b.day]
        result = {"audit": review, "influence": influence(bouts)}
        stage.update(1, 1)
    for i, (label, fn) in enumerate(
        [("jitter", rotate_jitter), ("centred", centre), ("limited", lambda t: centre(t, True))]
    ):
        with progress.stage(label) as stage:
            result[label] = simulations(bouts, review["all"], fn, 3910 + i, stage.update)
            print(label, result[label], flush=True)
    m = result["jitter"]
    s = result["influence"]
    result["passes"] = (
        m["all"]["p"] <= 0.05
        and m["mobile"]["actual"] > 0
        and s["cap"]["mean"] > 0
        and min(s["units"]["delete_one"]) > 0
    )
    return result


if __name__ == "__main__":
    result = run()
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("robust", result["passes"])
