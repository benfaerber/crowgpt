import chaffinch_audience

if __name__ == "__main__":
    r = chaffinch_audience.main()
    for tag, a in [
        ("playback", r["playback"]["all"]),
        ("observation", r["observation"]["all"]),
        ("territory", r["territory"]),
    ]:
        print(tag)
        for k, v in a.items():
            if isinstance(v, dict):
                print(k, v["observed"], round(v["mean"], 2), v["tail"])
