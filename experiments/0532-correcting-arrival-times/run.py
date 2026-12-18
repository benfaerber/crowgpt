import array_fit as fit

if __name__ == "__main__":
    out = fit.main()
    for k in ("fixed", "shift", "clock", "array", "both"):
        scores = out["report"]
        q = sorted(
            (v["all"]["accuracy"], name) for name, v in scores.items() if name.startswith(k + "_")
        )
        print(
            k,
            [
                (label, round(scores[k + "_" + label]["all"]["accuracy"], 3))
                for label in ["wide", "wide_range", "partial", "voice", "upper", "all"]
            ],
            q[-1],
        )
    for v in out["settings"]:
        print(
            [round(s, 2) for s in v["clock"]["clock"]],
            fit.np.round(v["both"]["mics"], 1),
            fit.np.round(v["both"]["clock"], 1),
        )
