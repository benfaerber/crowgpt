"""Print diagnostics on development dates only."""

from pulse import OUT, F, analyze, labels, save


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for r in F.corpus():
        q = labels(r)
        if q["half"] or q["category"] != "positive":
            continue
        y = F.load(r)
        g = analyze(y[: 180 * 16000])
        out.append(dict(id=r["id"], date=r["date"], duration=len(y) / 16000, g=g, **q))
    save(OUT / "pilot.json", out)
    for z in sorted(out, key=lambda v: (not v["coo"], v["duration"])):
        print(
            "C" if z["coo"] else "M" if z["mave"] else "L" if z["lc"] else "?",
            round(z["duration"], 1),
            len(z["g"]),
            end=" ",
        )
        if not z["g"]:
            print("-")
            continue
        t = z["g"][0]
        print(
            t["n"],
            round(t["rate_ms"]),
            round(t["strength"], 1),
            round(t["first"] * 0.002, 2),
            [
                round((t[tag] or {}).get("fall", -1), 1)
                for tag in ["after", "before", "inside"]
            ],
            round((t["after"] or {}).get("rise", -1), 1),
        )


if __name__ == "__main__":
    main()
