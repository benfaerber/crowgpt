import spatial

if __name__ == "__main__":
    out = spatial.main()
    for r in out["sessions"]:
        for n, s in r.items():
            q = s["all"]
            print(
                n, q["n"], q.get("residual"), [q[k]["hits"] for k in ("two", "entropy", "rms") if k in q]
            )
    print(out["passes"])
