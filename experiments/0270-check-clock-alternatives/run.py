"""Cross-check the proposed spans in two decoders and export a local row index."""

import csv
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from audit import ARCHIVE, DATA, HERE, OUT, Run, annotations, by, counts, save

# isort: split
from marked import read

RATE = 16000


def check(item):
    ref, rows = item
    p = ARCHIVE / f"{ref}.mp3"
    y = read({"path": p}, RATE)
    alt = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(p),
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        timeout=90,
        check=False,
    )
    v = np.frombuffer(alt.stdout, dtype="<f4")
    common = min(len(y), len(v))
    checks = {}
    for f in rows:
        match = []
        for r in f["events"]:
            if "full_on" not in r:
                continue
            i = round(RATE * r["full_on"])
            j = round(RATE * r["full_off"])
            if not 0 <= i < j <= common:
                continue
            x = y[i:j].astype(float)
            a = v[i:j].astype(float)
            match.append(
                np.dot(x, a) / max(1e-25, np.linalg.norm(x) * np.linalg.norm(a))
            )
        checks[f["file"]] = min(match) if len(match) == len(f["events"]) else None
    return ref, {
        "hash": hashlib.sha256(p.read_bytes()).hexdigest(),
        "error": bool(alt.returncode or alt.stderr.strip()),
        "difference": (len(v) - len(y)) / RATE,
        "reference": len(y) / RATE,
        "alternative": len(v) / RATE,
        "checks": checks,
    }


def collisions(rows):
    bad = set()
    for g in by(rows, "ref").values():
        x = sorted(
            (r["full_on"], r["full_off"], f["file"]) for f in g for r in f["events"]
        )
        for j, (start, end, k) in enumerate(x):
            for t, _, l in x[j + 1 :]:
                if t >= end:
                    break
                if k != l:
                    bad.update([k, l])
    return bad


def annotate(rows, tests):
    copies = by([{"ref": k, "hash": v["hash"]} for k, v in tests.items()], "hash")
    for r in rows:
        d = tests[r["ref"]]
        c = d["checks"][r["file"]]
        r.update(
            cosine=c,
            duplicate=len(copies[d["hash"]]) > 1,
            decoder_ok=bool(
                not d["error"]
                and abs(d["difference"]) <= 0.5
                and abs(d["reference"] - r["length"]) <= 0.5
                and c is not None
                and c >= 0.93
            ),
        )
    strong = [r for r in rows if r["conservative"] and not r["competitor"]]
    bad = collisions(strong)
    for r in rows:
        r["overlap"] = r["file"] in bad
        r["usable"] = (
            r["conservative"]
            and r["decoder_ok"]
            and not (r["overlap"] or r["duplicate"] or r["competitor"])
        )
        r["strict"] = r["usable"] and r["listed"] and not r["midnight"]
    return rows


def export(rows, tests):
    raw = {r["row"]: r for r in annotations()}
    index = []
    for f in rows:
        ref = f["ref"]
        for v in f["events"]:
            assert all(v[k] == val for k, val in raw[v["row"]].items())
            if f["usable"]:
                assert 0 <= v["full_on"] < v["full_off"] <= tests[ref]["reference"]
                assert abs(v["full_off"] - v["full_on"] - v["dur"]) <= 0.005001
            fields = [
                "ref",
                "who",
                "group",
                "competitor",
                "conservative",
                "decoder_ok",
                "duplicate",
                "overlap",
                "usable",
                "strict",
                "midnight",
                "all_db",
                "next_db",
                "cosine",
            ]
            index.append(
                {k: f[k] for k in fields}
                | {
                    "relative_to_data": str((ARCHIVE / f"{ref}.mp3").relative_to(DATA)),
                    "sha256": tests[ref]["hash"],
                }
                | {
                    k: v.get(k)
                    for k in [
                        "row",
                        "file",
                        "seq",
                        "position",
                        "n",
                        "dur",
                        "full_on",
                        "full_off",
                        "first_on",
                        "first_off",
                    ]
                }
            )
    assert len(index) == len(by(index, "row"))
    for key in ["strict", "usable"]:
        assert not collisions([r for r in rows if r[key]])
    with (OUT / "calls.tsv").open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(index[0]), delimiter="\t")
        w.writeheader()
        w.writerows(sorted(index, key=lambda x: x["row"]))
    save(OUT / "audited.json", rows)


def summarize(rows):
    strong = [r for r in rows if r["conservative"]]
    return {
        "all": counts(rows),
        "conservative": counts(strong),
        "competing": counts([r for r in strong if r["competitor"]]),
        "collisions": counts([r for r in strong if r["overlap"]]),
        "duplicate": counts([r for r in strong if r["duplicate"]]),
        "decoder_flag": counts([r for r in strong if not r["decoder_ok"]]),
        "strict": counts([r for r in rows if r["strict"]]),
        "usable": counts([r for r in rows if r["usable"]]),
    }


def run():
    rows = json.loads((OUT / "candidates.json").read_text())
    groups = by(rows, "ref")
    tests = {}
    with (
        Run("0270 Checking two audio decoders", ["decode"]).stage("decode") as st,
        ThreadPoolExecutor(5) as pool,
    ):
        for i, (ref, d) in enumerate(pool.map(check, groups.items()), 1):
            tests[ref] = d
            st.update(i, len(groups))
    save(OUT / "decoders.json", tests)
    annotate(rows, tests)
    export(rows, tests)
    z = json.loads((OUT / "stats.json").read_text())
    z["decoder_errors"] = sum(d["error"] for d in tests.values())
    z["audit"] = {k: summarize(g) for k, g in by(rows, "group").items()}
    z["combined"] = summarize(rows)
    z["listed_including_midnight"] = counts(
        [r for r in rows if r["listed"] and r["usable"]]
    )
    print(z["combined"], z["listed_including_midnight"])
    save(HERE / "results.json", z)


if __name__ == "__main__":
    run()
