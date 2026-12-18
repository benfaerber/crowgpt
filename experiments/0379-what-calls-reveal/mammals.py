"""Compare the matched audio examples and listener contrasts with the saved scores."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / k) for k in ("0381-who-hears-it", "0382-two-callers-two-listeners")]
from voices import w, OUT, FEATURES  # isort: skip

import base64
import io
import json
import wave

import numpy as np
import quartets
import recipient_model as m
from measure import load_pcm


def result(folder, file="results"):
    return json.loads((HERE.parent / folder / (file + ".json")).read_text())


def tables():
    study = "0381-who-hears-it"
    d = result(study)
    series = [
        result(study, "checks")["timing"],
        d["primary"],
        d["duration"],
        result("0384-often-addressed")["primary"],
    ]
    out = []
    for s in series:
        pairs = [
            dict(pair=k.replace("-", " · "), **{k: v[k] for k in ("wins", "ties", "n", "mean")})
            for k, v in s["by_pair"].items()
        ]
        pairs.sort(key=lambda row: -row["n"])
        assert np.isclose(s["mean"], np.mean([r["mean"] for r in pairs]))
        assert np.isclose(
            s["pooled"], np.average([r["mean"] for r in pairs], weights=[r["n"] for r in pairs])
        )
        out.append({"pairs": pairs, "n": s["n"], "mean": s["mean"], "pooled": s["pooled"]})
    return out


def excerpt(r, ledger):
    name = "audio/" + r.folder + "/" + r.filename
    buf = (OUT / name).read_bytes()
    x = load_pcm(buf, ledger[name])
    return x[r.onset : r.onset + w.WINDOW].astype(float)


def audio(x, gain):
    z = (x - x.mean()) * gain
    ramp = np.linspace(0, 1, 500)
    z[:500] *= ramp
    z[-500:] *= ramp[::-1]
    stream = io.BytesIO()
    with wave.open(stream, "wb") as file:
        file.setparams((1, 2, 31250, 0, "NONE", "not compressed"))
        file.writeframes(np.clip(z, -32767, 32767).astype("<i2").tobytes())
    return "data:audio/wav;base64," + base64.b64encode(stream.getvalue()).decode()


def bat_sounds():
    # The two records in a comparison share gain. Examples are chosen by median gap in each outcome.
    panel = w.setup(w.select(w.eligible(), 17))
    with np.load(FEATURES, allow_pickle=False) as z:
        np.testing.assert_array_equal(z["number"], [r.number for r in panel["files"]])
        timing = z["timing"]
    hits = m.decisions(panel, w.folds(panel), w.difference(panel, timing))[0]
    expected = result("0381-who-hears-it", "checks")["timing"]
    assert np.nansum(hits) == expected["wins"]
    ledger = (OUT / "sha256.txt").read_text().splitlines()
    digests = {name: sha for sha, name in (row.split("  ") for row in ledger)}
    examples = []
    for target in (1, 0):
        ids = sorted(np.flatnonzero(hits == target), key=lambda i: (panel["gap"][i], i))
        i = ids[len(ids) // 2]
        pair = panel["rows"][i]
        signal = [excerpt(v, digests) for v in (pair.x, pair.y)]
        gain = 24000 / max(np.abs(x - x.mean()).max() for x in signal)
        records = [
            {
                "receiver": v.receiver,
                "voice": [[a / 250, b / 250] for a, b in v.short],
                "audio": audio(x, gain),
            }
            for v, x in zip((pair.x, pair.y), signal, strict=True)
        ]
        examples.append({"hit": bool(target), "caller": pair.who, "gap": pair.gap, "calls": records})
    return examples


def lengths():
    calls, _ = quartets.inputs()
    d = quartets.crossed([r for r in calls if r.certain])
    raw = quartets.table("observational")
    rows = [raw[k] for k in sorted(raw)]
    report = result("0382-two-callers-two-listeners")
    data = []
    for entry, trials in zip(report["details"], d.values(), strict=True):
        times = []
        for trial in trials:
            seconds = [float(rows[z.ix]["end"]) - float(rows[z.ix]["start"]) for z in trial]
            assert (seconds[0] - seconds[1]) * (seconds[2] - seconds[3]) > 0
            times.append(seconds)
        data.append(
            {
                "roles": entry["roles"],
                "times": times,
                "contexts": entry["contexts"],
                "cepstral": entry["values"]["cepstral"][0],
                "spectral": entry["values"]["spectral"][0],
            }
        )
    return data


def network():
    rows = {}
    for key, file in [("dev", "results"), ("fresh", "additional")]:
        if not (HERE.parent / "0374-hearing-partners" / (file + ".json")).exists():
            continue
        resultset = result("0374-hearing-partners", file)["pooled"]["graphs"]
        rows[key] = {k: resultset[k]["first"] for k in ("combined", "baseline", "reference", "errors")}
    return rows
