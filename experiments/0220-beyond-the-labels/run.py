import numpy as np
from archive import HERE, index, save
from reporting import study


def main():
    out = study(index())
    save(HERE / "results.json", out)
    for k, s in list(out.items()) + list(out["species"].items()):
        if not isinstance(s, dict) or s.get("n", 0) < 4:
            continue
        a = s["slowing"]
        print(
            k,
            s["n"],
            s["contributors"],
            np.round(a["difference"], 2),
            round(a["tail"], 5),
            s.get("after_count"),
            s.get("before_count"),
        )


if __name__ == "__main__":
    main()
