import lasts

if __name__ == "__main__":
    out = lasts.main()
    print(out["passes"], out["n"])
    for key in ("main", "0.06", "0.1", "0.12"):
        print(key, out[key]["groups"], out[key]["pairs"])
        for b, v in out[key].items():
            if not isinstance(v, dict):
                continue
            a = v["change"]
            print(
                b,
                a["positive"],
                *(f"{a[m]['ratio']:.3f}/{a[m]['tail']}" for m in ("mean", "all_pairs", "rotation")),
                *[f"{v[n]['mean']['ratio']:.2f}" for n in ("later", "earlier")],
            )
    for k, y in out["onset"].items():
        print(k, round(y["rank"], 3), y["above"], y["null"]["tail"])
