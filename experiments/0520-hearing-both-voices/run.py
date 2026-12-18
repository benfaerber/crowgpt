import weaker

if __name__ == "__main__":
    out = weaker.main()
    for r in out["sessions"]:
        a = r["all"]
        print(a["count"], a["delta_ms"], a["weaker"], a["shift"], a["minimum_rms"], a["ratio_rms"])
    print(out["passes"])
