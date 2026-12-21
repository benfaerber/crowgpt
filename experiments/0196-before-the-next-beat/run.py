from early import HERE, cases, refs, save, series, visual


def main():
    first, extra, _ = series()
    m = list(cases(6))
    visual(m)
    out = {}
    for margin, mean in [(10, False), (6, False), (15, False), (10, True)]:
        g = list(cases(margin, mean))
        details = []
        for q in g:
            z = {
                k: q[k]
                for k in ["name", "k", "pace", "elapsed", "quality", "bird", "next_a"]
            }
            if q["next_a"] is not None:
                z["residual"] = q["next_a"] - q["pace"]
            z["follow_full"] = q["until"] >= 120
            z["same"] = refs(q, first + extra)
            z["same_device_site"] = refs(q, first + extra, hardware=True)
            z["earlier_horizon"] = refs(q, first + extra, h=min(120, q["pace"] + 15))
            z["all_birds"] = refs(q, first + extra, identity=False)
            details.append(z)
        tag = ("mean" if mean else "last") + str(margin)
        out[tag] = {}
        for part in ["clear", "all"]:
            h = [r for r in details if part == "all" or r["quality"] == "clear"]
            n = sum(r["next_a"] is not None and r["next_a"] <= 120 for r in h)
            out[tag][part] = {
                "n": len(h),
                "further_a": n,
                "within100": sum(abs(r.get("residual", 999)) <= 10 for r in h),
                "near_b": sum(abs((r["next_a"] or 999) - r["elapsed"]) <= 6 for r in h),
            }
        out[tag]["cases"] = details
        print(tag, out[tag]["clear"], out[tag]["all"])
        if tag == "last6":
            for z in details:
                print(
                    z["name"],
                    z["quality"],
                    z["pace"],
                    z["elapsed"],
                    z["next_a"],
                    z["follow_full"],
                    z["same"],
                )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
