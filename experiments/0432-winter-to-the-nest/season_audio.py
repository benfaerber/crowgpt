"""Identical feature measurements in the winter and nest recordings."""

import hashlib
from collections import defaultdict
from dataclasses import dataclass

import nest_marks as nm
import numpy as np
import soundfile as sf

ex = nm.ex
ro = nm.ro
SEC = ro.SECOND
YEAR = (2020, 2022)
PARTS = nm.OUT / "parts"
CACHE = nm.OUT / "features.npz"
EAR = None


@dataclass(frozen=True)
class Sample:
    stem: str
    start: int
    end: int
    name: str
    row: int
    kind: str
    margin: int = -1
    quiet: int = -1
    channel: int = -1
    disputed: bool = False
    shared: bool = False
    sha: str = ""


def winter(mark):
    text = (mark.event + " " + mark.comment).lower()
    return not any(q in text for q in ("beg", "nest", "bouin"))


def design(files, groups, nests, match, bad):
    past = nm.voice.read()
    jobs = defaultdict(list)
    for i, stem in enumerate(past["stem"]):
        year = int(stem[:4])
        if int(stem[4:6]) > 2:
            continue
        g = groups[year]
        j = int(past["row"][i])
        m = files[year][stem][j]
        assert m.name == past["name"][i] and m.call and m.start == past["start"][i]
        if g.sex[g.names.index(m.name)] != "Female" or not winter(m):
            continue
        assert stem not in nests
        jobs[stem].append(
            Sample(
                str(stem),
                m.start,
                m.end,
                m.name,
                j,
                "winter",
                int(past["margin"][i]),
                int(past["quiet"][i]),
                sha=str(past["sha"][i]),
            )
        )
    flagged = {(stem, match[stem, j]) for stem, j in bad}
    for stem, calls in nests.items():
        for j, n in enumerate(calls):
            jobs[stem].append(
                Sample(
                    stem,
                    n.start,
                    n.end,
                    n.name,
                    j,
                    "nest",
                    channel=n.channel,
                    disputed=(stem, j) in flagged,
                    shared=stem in files[n.year],
                )
            )
    return jobs


def nearest(bounds, start):
    if not len(bounds):
        return -1
    times = np.clip(start, bounds[:, 0], bounds[:, 1])
    t = int(times[np.argmin(np.abs(times - start))])
    return t if abs(t - start) <= 15 * SEC else -1


def background_times(files, nests, stem):
    marks = list(files[int(stem[:4])].get(stem, [])) + list(nests.get(stem, []))
    length = int(sf.info(nm.filename(stem)).duration * SEC)
    assert len(marks) > 0 and max(m.end for m in marks) <= length + 20
    return ex.unmarked(sorted(marks, key=lambda m: m.start), length)


def center(clip):
    size = ex.SR // 5
    if len(clip) < size:
        return None
    left = (len(clip) - size) // 2
    return clip[left : left + size]


def describe(tape, m, bounds=None):
    """Measure before attaching a name. Do not read the annotated channel as a selector."""
    w = ex.clip(tape, m.start, m.end)
    assert tape.samplerate == ex.SR and w.shape[1] in (2, 4, 6)
    level = ex.levels(w)
    ch = int(np.argmax(level))
    assert level[ch] > -110
    y = w[:, ch].copy()
    sha = hashlib.sha256(y.tobytes()).hexdigest()
    if m.sha:
        assert sha == m.sha
    gap = m.quiet if m.quiet >= 0 or bounds is None else nearest(bounds, m.start)
    bg = ex.clip(tape, gap, gap + 160000)[:, ch].copy() if gap >= 0 else None
    log = np.log((m.end - m.start) / SEC)
    mid = center(y)
    result = {
        "stem": m.stem,
        "date": m.stem[:8],
        "year": int(m.stem[:4]),
        "row": m.row,
        "start": m.start,
        "end": m.end,
        "name": m.name,
        "kind": m.kind,
        "shared": m.shared,
        "disputed": m.disputed,
        "margin": m.margin,
        "gap": gap,
        "sha": sha,
        "channel": ch,
        "annotated": m.channel,
        "centered": mid is not None,
        "level": np.r_[np.pad(level, (0, 6 - tape.channels)), np.eye(6)[ch], tape.channels],
        "length": np.array([log, log**2, log**3]),
    }
    pieces = {"": y, "m0_": w[:, 0], "m1_": w[:, 1], "background_": bg, "center_": mid}
    for k, clip in pieces.items():
        if clip is None:
            result[k + "ear"] = np.zeros_like(result["ear"])
            result[k + "spectrum"] = np.zeros_like(result["spectrum"])
        elif k == f"m{ch}_":
            result[k + "ear"] = result["ear"]
            result[k + "spectrum"] = result["spectrum"]
        else:
            result[k + "ear"] = EAR.embed(clip)
            result[k + "spectrum"] = ex.spectral(clip)
    return result


def alignment(tape, m, ch):
    """Hold the microphone fixed at the chosen one and shift the same time window."""
    levels = []
    for dt in (-500000, -250000, 0, 250000, 500000):
        if m.start + dt < 0 or m.end + dt > tape.frames * SEC / ex.SR:
            return np.zeros(5), False
        raw = ex.clip(tape, m.start + dt, m.end + dt)
        levels.append(float(ex.levels(raw[:, ch, None])[0]))
    return np.array(levels), True


def init():
    global EAR
    EAR = ex.Ear()


def pack(rows):
    result = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    assert all(np.isfinite(v).all() for v in result.values() if v.dtype.kind == "f")
    return result


def read_part(path):
    with np.load(path, allow_pickle=False) as z:
        return dict(z)


def write(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".part.npz")
    np.savez_compressed(tmp, **rows)
    tmp.replace(path)


def part(stem, rows, bounds):
    path = PARTS / f"{stem}-{rows[0].row}.npz"
    if not path.exists():
        records = []
        with sf.SoundFile(nm.filename(stem)) as tape:
            for m in rows:
                z = describe(tape, m, bounds)
                z["alignment"], z["aligned"] = alignment(tape, m, z["channel"])
                records.append(z)
        write(path, pack(records))
    return path


def read():
    d = read_part(CACHE)
    assert len(set(d["sha"])) == len(d["row"])
    winter = d["kind"] == "winter"
    assert not np.intersect1d(d["date"][winter], d["date"][~winter]).size
    assert not np.intersect1d(d["stem"][winter], d["stem"][~winter]).size
    assert (~winter).sum() == 710 and d["disputed"].sum() == 6 and d["shared"].sum() == 356
    return d
