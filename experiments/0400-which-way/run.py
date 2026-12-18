import json

import arrow_audit as a


def run():
    progress = a.c.Run("0400 Check reply orientation from raw onset tables", ["read"])
    raw = json.loads((a.HERE.parent / "0397-which-side-listens" / "results.json").read_text())
    with progress.stage("read") as stage:
        a.c.check()
        return a.calculate(raw, stage)


if __name__ == "__main__":
    out = run()
    (a.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(out["recounted"], out["source"])
    for name, x in out["controls"].items():
        print(name, {k: v for k, v in x.items() if k != "sessions"})
    for name, x in out["direction"].items():
        print(name, x["respondent_first"], x["correct"])
