"""Frame review of potential events, without loading audio."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from screen import HZ as SCAN
from screen import OUT, Run, digest, library, remainder

# isort: split
from landmarks import HZ, PER, H, W, render

HERE = Path(__file__).resolve().parent
PAGE = 4


def sections():
    rows = remainder()
    assert (
        digest(rows)
        == "7606293f07d6ecba82dec0cd85fa7c8310480f19dfafa685b84847c3388fce3e"
    )
    return {v["seq"]: v for v in rows}


def events(tag):
    table = sections()
    with (HERE / f"{tag.lower()}.tsv").open() as f:
        z = list(csv.DictReader(f, delimiter="\t"))
    g = []
    for i, row in enumerate(z, 1):
        s = table[int(row["section"])]
        assert s["kind"] == tag
        t = float(row["center"])
        a, b = s["a"], s["a"] + s["n"] / SCAN
        assert a <= t <= b, (tag, i, t, a, b)
        n = min(PER, round((b - a) * HZ))
        center = max(a, min(b - n / HZ, round((t - PER / (2 * HZ)) * HZ) / HZ))
        g.append(
            s
            | {
                "section": s["seq"],
                "seq": i,
                "a": center,
                "n": n,
                "t": t,
                "lo": a,
                "hi": b,
            }
        )
    return g


def main(tag):
    library()
    rows = events(tag)
    print(tag, len(rows), digest(rows), flush=True)
    root = OUT / (tag + "8")
    root.mkdir(exist_ok=True, parents=True)
    with (
        Run(f"0266 Silent detail {tag}", ["review"]).stage("review") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        for i in range(0, len(rows), PAGE):
            v = list(pool.map(render, rows[i : i + PAGE]))
            img = Image.new("RGB", (8 * W, len(v) * (3 * (H + 14) + 5)), "#4aacab")
            for j, u in enumerate(v):
                img.paste(u, (0, j * (u.height + 5)))
            img.save(root / f"{i // PAGE + 1:02}.jpg", quality=94)
            stage.update(min(len(rows), i + PAGE), len(rows))


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        main(tag)
