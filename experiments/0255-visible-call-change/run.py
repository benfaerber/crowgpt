"""Locked check of the score on silent directed displays."""

from sounds import HERE, Run, audio_ok, by, save, spectra

# isort: split
from compare import augment, summary, timing


def main():
    g = spectra()
    w = augment(g)
    with Run("0255 Matching within video", ["compare"]).stage("compare") as stage:
        a = summary(g, primary=True)
        d = {k: summary(v) for k, v in by(g, "deck").items()}
        a["passes"] = bool(
            a["uploaders"] >= 30
            and a["strong"]["rank"] > 0.5
            and a["strong"]["stats"]["p"] < 0.05
            and all(v["strong"]["rank"] > 0.5 for v in d.values())
        )
        print(
            a["uploaders"],
            a["passes"],
            a["strong"],
            {k: v["strong"]["rank"] for k, v in d.items()},
            flush=True,
        )
        stage.update(1, 3)
        limits = {
            "all": {},
            "half": {"db": 0.5},
            "quarter": {"db": 0.25},
            "generic": {"db": 1, "generic": 0.5},
            "reviewed": {"db": 1, "reviewed": 0.5},
            "main": {"db": 1, "regular": 2},
            "width": {"db": 1, "width": 50},
            "main_width": {"db": 1, "regular": 2, "width": 50},
            "main_width_generic": {"db": 1, "regular": 2, "width": 50, "generic": 0.5},
        }
        z = {
            "primary": a,
            "decks": d,
            "sample_check": max(r["check"] for r in g),
            "weights": w,
            "limits": {k: summary(g, limits=v) for k, v in limits.items()},
        }
        stage.update(2, 3)
        z["checks"] = {
            "aligned": summary(g, align=True),
            "buffer": summary(g, margin=0.25),
            "audio": summary([r for r in g if audio_ok(r)]),
            "no_contact": summary([r for r in g if not r["contacts"]]),
            "contact": summary([r for r in g if r["contacts"]]),
            "nonoverlap": [summary(g, thin=k) for k in range(5)],
            "lag_steps_of_100ms": timing(g),
        }
        stage.update(3, 3)
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
