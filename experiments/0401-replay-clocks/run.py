"""All candidates enter before the documented pairing is revealed."""

import replay_clocks as b  # isort: skip
import json

import numpy as np


def run():
    work = b.audit.c.Run("0401 Identify replayed sequences from one clock", ["register", "directions"])
    b.CACHE.mkdir(exist_ok=True, parents=True)
    mapping = b.audit.replay_map()
    _, labels = b.audit.sd.book()
    originals = {(sid, name): b.only(sid, name) for sid in range(27, 41) for name in labels[sid]}
    rows = {}
    with work.stage("register") as stage:
        for i, (replay, (source, voice, other)) in enumerate(sorted(mapping.items())):
            track = labels[replay][1]
            order = b.choose(originals, b.only(replay, track))
            rank = next(j for j, (_, k) in enumerate(order) if k == (source, voice))
            strength, key = next(v for v in order if v[1] != (source, voice))
            (ii, jj), z = b.build(source, voice, replay, track)
            _, wrong = b.build(*key, replay, track)
            rows[replay] = {
                "source": source,
                "same_listener": other == labels[replay][0],
                "rank": rank + 1,
                "score": order[rank][0],
                "alternative": strength,
                "aligned": z,
                "other": wrong,
            }
            np.savez(b.CACHE / f"index-{replay}.npz", original=ii, playback=jj)
            stage.update(i + 1, len(mapping))
    with work.stage("directions") as stage:
        for i, (replay, (source, voice, other)) in enumerate(sorted(mapping.items())):
            x, y = b.session(source), b.session(replay)
            track = labels[replay][1]
            with np.load(b.CACHE / f"index-{replay}.npz", allow_pickle=False) as f:
                ii, jj = f["original"], f["playback"]
            skip = b.transfer(x, other, rows[replay]["aligned"]["days"])
            rows[replay].update(
                original=b.score(x, voice, ii),
                replayed=b.score(y, track, jj),
                drop_leak=b.score(y, track, jj, skip),
            )
            stage.update(i + 1, len(mapping))
    return {"pooled": b.summary(rows), "sessions": rows}


if __name__ == "__main__":
    data = run()
    (b.HERE / "results.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(data["pooled"])
    for k, v in data["sessions"].items():
        z = v["aligned"]
        print(
            k,
            v["rank"],
            round(v["score"] - v["alternative"], 3),
            z["at_50"],
            z["y"],
            z["held"],
            round(z.get("duration_r", 0), 3),
            *[round(v[name]["difference"], 4) for name in ("replayed", "drop_leak")],
        )
