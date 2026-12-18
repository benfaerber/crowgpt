import same_voice as sv


def display(x):
    if x is None:
        return "—"
    return f"{x['delta']:+.3f} ({x['positive']}/{len(x['listeners'])})"


if __name__ == "__main__":
    r = sv.main()
    for k in ("never", "require_target", "time"):
        print(k, display(r[k]))
    for k, x in r["directions"].items():
        print(k, *[display(x[m]) for m in ("all", "matched", "never", "adjusted")])
