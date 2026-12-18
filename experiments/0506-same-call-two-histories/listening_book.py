import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "0503-two-older-rules"),
    str(HERE.parent / "0496-an-exception-overnight"),
]
import older as o  # isort: skip
import rule_return as ex  # isort: skip

import base64
import io
import json
import zipfile
from collections import defaultdict
from urllib.parse import urlsplit

import numpy as np
import soundfile as sf
from PIL import Image
from scipy.fft import rfft

tw = o.tw
uv = o.uv
sic = o.sic
ak = sic.ak
ll = o.ll
OUT = ll.DATA / "experiments" / HERE.name
Run = ll.Run

RATE = 44100
DURATION = 0.65
LIMIT = round(DURATION * RATE)


def result(folder):
    return json.loads((HERE.parent / folder / "results.json").read_text())


def reconcile(group):
    return np.asarray(
        [
            [sum(r["choices"][k][1] < 0 for r in g["rows"]) / len(g["rows"]) for k in (0, 1)]
            for g in group
        ]
    )


def delta(group):
    m = reconcile(group)
    return 0.5 * (m[0, 0] + m[1, 1] - m[1, 0] - m[0, 1])


def shared(a, sw, h, mask):
    tests = defaultdict(dict)
    use = mask & (a["call"] != a["goal"]) & np.isin(a["session"], sw.index)
    for t in np.flatnonzero(use):
        files = tests[a["session"][t], a["call"][t]]
        n = str(a["stem"][t])
        assert n not in files and not a["food"][t]
        files[n] = [int(a["index"][t]) + 1, int(a["rt"][t])]
        assert (files[n][1] >= 0) == bool(a["peck"][t])

    def get(i, j, x, y):
        g = []
        for c in (x, y):
            one, two = [tests[sw.index[u], c] for u in (i, j)]
            names = sorted(one.keys() & two.keys())
            if not names:
                return None
            rows = [{"name": n, "choices": [one[n], two[n]]} for n in names]
            assert all(n.split("_")[0].upper() == ll.CLASSES[c] for n in names)
            g.append({"call": ll.CLASSES[c], "lag": h.lag[[i, j], c].tolist(), "rows": rows})
        return {
            "listeners": (sw.bird[[i, j]] + 1).tolist(),
            "task": ll.CLASSES[sw.today[i]],
            "gap": abs(int(h.day[i] - h.day[j])),
            "groups": g,
            "contrast": float(delta(g)),
        }

    return get


def collect():
    a = ll.cached()
    sw = o.ov.calendar(a)
    h = o.histories(a, sw)
    q = a["keep"] & a["first"]
    voice = uv.restrictions(a, sic.load())["voice"]
    p = tw.compare(sw, tw.collect(a, sw, q, a["stem"]))
    unfiltered = shared(a, sw, h, q)
    filtered = shared(a, sw, h, q & voice)
    pairs = []
    restricted = []
    for i, j in zip(p.left, p.right, strict=True):
        x, y = sw.old[[i, j]]
        if x == y:
            continue
        for where, get in ((pairs, unfiltered), (restricted, filtered)):
            if (entry := get(i, j, x, y)) is not None:
                where.append(entry)
    primary = result(tw.HERE.name)
    assert len(pairs) == len(primary["comparisons"]) == 15
    for m, r in zip(pairs, primary["comparisons"], strict=True):
        assert (
            m["listeners"] == r["ids"] and m["task"] == r["target"] and m["gap"] == r["day_difference"]
        )
        assert abs(m["contrast"] - r["delta"]) < 1.0e-10
        for s, key, kind in zip(m["groups"], ["old_left", "old_right"], r["previous"], strict=True):
            assert s["call"] == kind and len(s["rows"]) == r[key]["n"]
            for k, field in enumerate(("left_waits", "right_waits")):
                assert sum(row["choices"][k][1] < 0 for row in s["rows"]) == r[key][field]
    older = []
    c = o.crossed(p)
    ok, direction = o.compare(c, h.lag)
    for u in np.flatnonzero(ok & (direction != 0)):
        x, y = c.x[u], c.y[u]
        if direction[u] < 0:
            x, y = y, x
        item = unfiltered(c.i[u], c.j[u], x, y)
        assert item and abs(item["contrast"] - direction[u] * c.effect[u]) < 1e-12
        older.append(item)
    rows = {"main": pairs, "voice": restricted, "older": older}
    for mode, ref in [
        ("main", primary["main"]),
        ("voice", result("0502-transfer-across-voices")["matched"]["voice"]["filename"]),
        ("older", result(o.HERE.name)["filename"]),
    ]:
        ds = rows[mode]
        assert len(ds) == ref["n"] and sum(float(x["contrast"]) > 1e-12 for x in ds) == ref.get(
            "correct", ref.get("wins")
        )
        by = defaultdict(list)
        for trial in ds:
            by[tuple(trial["listeners"])].append(trial["contrast"])
        mean = (
            np.mean([np.mean(v) for v in by.values()])
            if mode == "older"
            else np.mean([d["contrast"] for d in ds])
        )
        assert abs(mean - ref["mean"]) < 1.0e-12
    return rows


def reversals():
    records, _, _ = ex.rl.read()
    r = records[4]
    study = result("0497-the-missed-reward")
    assert r.code == 5
    before = r.rows("confusing")
    after = r.rows("return-to-normal")
    assert r.rows("confusing", True) == before
    labels = study["paired"][4]
    assert labels["id"] == 5
    groups = defaultdict(list)
    for q in ex.first(before):
        if q.trained:
            groups[not q.changed, q.caller].append(q.stem)
    out = []
    table = {n: [[], []] for files in groups.values() for n in files}
    for d, series in enumerate((before, after)):
        for k, q in enumerate(series, 1):
            if q.trained:
                assert q.sound == "DC"
                assert bool(q.interrupt) == (q.rt >= 0)
                assert not q.food or (q.target and not q.interrupt)
                table[q.stem][d].append([k, q.rt, int(q.food)])
    assert len(table) == 80
    for ix, ((stable, voice), names) in enumerate(sorted(groups.items())):
        ref = labels["voices"][ix]
        assert len(names) == 10 and stable == (ref["label"] == "stable")
        rows = []
        for n in sorted(names, key=lambda n: int(n.split("_")[2])):
            events = table[n]
            for d, seq in enumerate(events):
                assert seq and all(not e[2] or (e[1] < 0 and (d == 1 or stable)) for e in seq)
            rows.append({"name": n, "events": events})
        for tag, day, k in [
            ("first", 0, 0),
            ("last", 0, -1),
            ("return_first", 1, 0),
            ("return_last", 1, -1),
        ]:
            assert sum(t["events"][day][k][1] >= 0 for t in rows) == ref["errors"][tag]
        out.append({"unknown": voice.startswith("Unknown"), "stable": stable, "rows": rows})
    for d, day in enumerate(("reversal", "return")):
        for stable, key in enumerate(("exception", "stable")):
            items = [
                q for v in out if v["stable"] == bool(stable) for t in v["rows"] for q in t["events"][d]
            ]
            ref = study["listener_5"]["groups"][key][day]
            assert len(items) == ref["n"] and sum(t[1] >= 0 for t in items) == ref["interrupt"]
            assert sum(t[2] for t in items) == ref["rewards"]
    return out


def flattened(modes, overnight):
    return [r for xs in modes.values() for a in xs for g in a["groups"] for r in g["rows"]] + [
        r for g in overnight for r in g["rows"]
    ]


def pack(data):
    return base64.b64encode(data).decode("ascii")


def encode(signal):
    sample = signal[:LIMIT].copy()
    if (
        sample.ndim != 1
        or not np.isfinite(sample).all()
        or len(sample) < 256
        or np.max(np.abs(sample)) == 0
    ):
        raise ValueError("Invalid opening")
    sample *= 0.5 / np.max(np.abs(sample))
    fade = np.sin(np.linspace(0, np.pi / 2, 110)) ** 2
    sample[:110] *= fade
    sample[-110:] *= fade[::-1]
    buf = io.BytesIO()
    sf.write(buf, sample, RATE, format="WAV", subtype="PCM_16")
    data = buf.getvalue()
    check, rate = sf.read(io.BytesIO(data))
    assert rate == RATE and np.max(np.abs(check - sample)) <= 1 / 32768
    return data, check


def spectrum(x):
    """Use a 12 ms spectrogram. Show time left to right and frequency increasing upwards."""
    width = round(0.012 * RATE)
    step = max(8, len(x) // 480)
    w = np.hanning(width)
    p = np.pad(x, (width // 2, width // 2))
    frames = np.lib.stride_tricks.sliding_window_view(p, width)[::step]
    mag = np.abs(rfft(frames * w, n=1024)[:, :233])
    level = 20 * np.log10(np.maximum(mag / mag.max(), 1e-6))
    b = np.uint8(np.clip(255 * (level + 55) / 55, 0, 255)).T[::-1]
    colors = np.array(
        [[11, 30, 39], [22, 51, 64], [50, 126, 125], [123, 206, 172], [246, 224, 138], [255, 255, 237]]
    )
    palette = np.column_stack(
        [np.interp(np.arange(256), np.linspace(0, 255, len(c)), c) for c in colors.T]
    )
    img = Image.fromarray(b)
    img.putpalette(np.uint8(palette).ravel())
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="WEBP", quality=84, method=3)
    return buf.getvalue()


def load_audio(adult, young, k):
    z = adult if k in adult.NameToInfo else young
    x, rate = sf.read(io.BytesIO(z.read(k)), always_2d=True)
    assert rate == RATE and x.shape[1] in (1, 2) and np.isfinite(x).all()
    return x.mean(axis=1)


def verify(z, book, k, ref, cache):
    pos = 0
    samples = []
    for names in book[k.pair].values():
        for name in names:
            if name not in cache:
                cache[name] = ak.positive(ak.spec(ak.samples(z, name).mean(1)))
            if name == k.start:
                pos = len(samples)
            samples.append(cache[name])
    assert k.start in cache
    values = ak.similarities(ak.reference(ref)[0][None], np.stack(samples))[0]
    score, runner = np.sort(values)[-1:-3:-1]
    assert score == values[pos] and score > 0.9 and score - runner > 0.03
    return [round(float(x), 4) for x in (score, runner)]


def sounds(rows, st):
    library = sic.library()
    with np.load(ak.OUT / "spectra.npz", allow_pickle=False) as a:
        reference = dict(zip(a["name"], a["spectrum"], strict=True))
    table = {}
    files = {}
    lookup = {}
    cache = {}
    records = sorted({q["name"] for q in rows})
    with ak.archive() as adult, zipfile.ZipFile(ak.SOURCE / "young.zip") as young:
        for i, name in enumerate(records):
            k = sic.decode(name, library)
            file = {"name": name, "clip": None, "check": None}
            if k.start:
                if k.start not in lookup:
                    x = load_audio(adult, young, k.start)
                    data, check = encode(x)
                    lookup[k.start] = len(lookup)
                    table[lookup[k.start]] = {
                        "name": Path(k.start).name,
                        "length": len(x),
                        "frames": len(check),
                        "audio": pack(data),
                        "spec": pack(spectrum(check)),
                    }
                file["clip"] = lookup[k.start]
            if name in reference:
                assert k.start
                file["check"] = verify(adult, library, k, reference[name], cache)
            files[name] = file
            if i % 20 == 0 or i + 1 == len(records):
                st.update(i + 1, len(records))
    for row in rows:
        row["file"] = files[row.pop("name")]
    return list(table.values())


def credit():
    path = OUT / "credits.json"
    if not path.is_file():
        return []
    rows = json.loads(path.read_text())
    for title, url in rows:
        p = urlsplit(url)
        if not title or p.scheme != "https" or not p.hostname:
            raise ValueError("Bad link")
    return rows


def build(data):
    text = (HERE / "page.html").read_text()
    values = {
        "css": (HERE.parent / "0359-social-notebook" / "sheet.css").read_text()
        + "\n"
        + (HERE / "notes.css").read_text(),
        "js": (HERE / "notes.js").read_text(),
        "data": json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    for key, val in values.items():
        slot = "<!-- " + key + " -->"
        if text.count(slot) != 1:
            raise ValueError("Bad template for " + key)
        text = text.replace(slot, val)
    return text


def summary(modes, overnight, clips):
    out = {}
    for mode, rows in {
        **{k: flattened({k: v}, []) for k, v in modes.items()},
        "overnight": flattened({}, overnight),
    }.items():
        files = {r["file"]["name"]: r["file"] for r in rows}
        present = [r for r in files.values() if r["clip"] is not None]
        tested = [r["check"] for r in present if r["check"]]
        out[mode] = {
            "uses": len(rows),
            "files": len(files),
            "openings": len(present),
            "sounds": len({r["clip"] for r in present}),
            "checked": len(tested),
        }
    assert list(out["main"].values()) == [488, 466, 414, 320, 0]
    assert list(out["overnight"].values()) == [80, 80, 80, 67, 40]
    out["clips"] = len(clips)
    out["partial"] = sum(t["frames"] < t["length"] for t in clips)
    return out


def main():
    job = Run("0506 The same call, two histories", ["match", "sounds", "build"])
    with job.stage("match"):
        OUT.mkdir(exist_ok=True, parents=True)
        modes = collect()
        overnight = reversals()
        rows = flattened(modes, overnight)
    with job.stage("sounds") as st:
        clips = sounds(rows, st)
        report = summary(modes, overnight, clips)
    with job.stage("build"):
        data = {"modes": modes, "night": overnight, "clips": clips, "rate": RATE, "credits": credit()}
        html = build(data)
        path = OUT / "index.html"
        path.write_text(html)
        (HERE / "results.json").write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
        return path
