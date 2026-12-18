import numpy as np
import vibration as vib

if __name__ == "__main__":
    r = vib.main()
    print("clipping", r["clips"])
    for half in r["signed"]:
        print([(k, np.round(v["r"], 3)) for k, v in half["test"].items()])
    for k, s in r["events"].items():
        d = r["durations"][k]["mean"]
        print(
            k,
            *(np.round(r["correlations"][k][b], 3) for b in ("away", "flight", "other", "marked")),
            round(s["rank"], 3),
            s["null"]["tail"],
            round(d["ratio"], 3),
            d["tail"],
        )
