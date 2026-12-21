"""Evaluate contact as a possible change point within an ongoing display."""

from profiles import HERE, Run, annotations, controls, events, save

# isort: split
from matched import BASE, matched, summarize


def main():
    g = annotations()
    c = controls(g)
    v = events(g)
    x = matched(v, c)
    d = summarize(x, primary=True, full=True)
    end = controls(g, ending=True)
    print("primary", d["events"], d["groups"], d["strong"], d["by_set"], flush=True)
    z = {
        "primary": d,
        "unmatched": summarize(v, "change", True),
        "raw_end": summarize(end, "change", True),
        "against_end": summarize(matched(v, end), full=True),
    }
    with Run("0253 Comparing apparent insertions", ["controls"]).stage("controls") as s:
        tests = {
            "level": {"level": 4},
            "strong": {"strong": 0.20},
            "all": {},
            "tighter": {"level": 2.0, "strong": 0.12},
            "tighter_db": {"level": 1.0, "strong": 0.2},
            "same_fade": BASE | {"after": 3},
            "same_regular": BASE | {"regular": 2},
            "time_left": BASE | {"end": 0.5},
            "time_left_and_fade": BASE | {"end": 0.5, "after": 3},
            "near_sound_end": BASE | {"offset": 0.12},
            "same_length": BASE | {"start": 0.5, "end": 0.5},
        }
        for i, (k, q) in enumerate(tests.items(), 1):
            z[k] = summarize(matched(v, c, q))
            s.update(i, 16)
        for k, h in {
            "no_earlier": [r for r in x if not r["prior"]],
            "item": [r for r in x if r["item"]],
            "clean": [r for r in x if r["clean"]],
            "loud": [r for r in x if r["snr"] >= 6],
            "sustained": [r for r in x if r["length"] >= 0.4],
            "pre_bands": [r for r in x if r["strong"] >= 0.20],
        }.items():
            z[k] = summarize(h)
        s.update(12, 16)
        z["release"] = summarize(matched(events(g, anchor="off"), c), full=True)
        z["uncertain"] = summarize(matched(events(g, grade="T"), c))
        z["extended_guard"] = summarize(matched(v, controls(g, guard=0.6)))
        s.update(13, 16)
        z["window"] = {
            str(w): summarize(matched(events(g, extent=w), controls(g, extent=w)))
            for w in [0.25, 0.5, 0.7]
        }
        s.update(14, 16)
        z["shift"] = {
            str(k): summarize(matched(events(g, shift=k * 0.1), c))
            for k in range(-10, 11, 2)
        }
        s.update(15, 16)
        z["curve"] = {
            str(k): summarize(
                events(g, shift=k * 0.1, require=False, extent=0.15, hole=0.05), "post"
            )
            for k in range(-15, 16)
        }
        s.update(16, 16)
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
