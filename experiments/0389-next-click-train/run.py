"""Predict when a continuing whale starts next."""

import json
from pathlib import Path

import timely as t


def run():
    bouts, _, audit = t.c.load()
    data, flow = t.extract(bouts)
    back, reverse_flow = t.extract([t.reverse(b) for b in bouts])
    return {
        "audit": audit,
        "counts": flow,
        "reverse_counts": reverse_flow,
        "primary": t.summarize(data),
        "fixed": t.summarize(data, fixed=True),
        "duets": t.summarize([r for r in data if r.count == 2]),
        "later": t.summarize([r for r in data if r.lag > 0]),
        "own_history": t.summarize(data, other=False),
        "forward_clock": t.summarize(data, sound=False),
        "reverse_clock": t.summarize(back, sound=False),
    }


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(result["counts"], result["reverse_counts"])
    for key, v in result.items():
        if "main" in v:
            s = v["main"]
            extra = v["additional"]
            print(
                key,
                s["n"],
                s["bouts"],
                s["mean_error"],
                s["positive"],
                s["gain"]["p"],
                s["gain"]["ci"],
                extra["n"],
                extra.get("bouts"),
                extra.get("gain", {}).get("mean"),
            )
