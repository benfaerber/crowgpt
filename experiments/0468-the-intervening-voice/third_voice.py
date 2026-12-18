"""Independent-date predictions on the two nonoverlapping examples from 0467."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0467-hidden-speaker-changes")]
import hidden_switch as hs  # isort: skip
import json

import numpy as np
import soundfile as sf

nm = hs.nm
voice = nm.voice
sa = hs.qg.un.sa
ex = nm.ex


def excerpts():
    files, groups, nests, match, bad, _ = nm.read()
    actual = json.loads((hs.HERE / "results.json").read_text())["examples"]
    assert len(actual) == 2
    stems = sorted({stem for stem, j in match})
    inv = {(s, i): k for (s, k), i in match.items()}
    for row in actual:
        s = stems[row["file"]]
        y = int(s[:4])
        seq = files[y][s]
        lo = row["start_row"]
        ix = np.arange(inv[s, lo], inv[s, lo + row["n"] - 1] + 1)
        assert len(ix) == len(row["events"])
        assert not any((s, j) in bad for j in ix)
        g = groups[y]
        focal = seq[ix[0]].name
        (partner,) = {seq[j].name for j in ix if seq[j].name != focal}
        assert [g.sex[g.names.index(q)] for q in (focal, partner)] == ["Female", "Male"]
        for k, (a, b, role, selected) in zip(ix, row["events"], strict=True):
            m = seq[k]
            assert (
                m.call
                and abs(m.start - seq[ix[0]].start - 1000 * a) < 1
                and abs(m.end - seq[ix[0]].start - 1000 * b) < 1
            )
            assert (role == "partner") == (m.name == partner)
            assert selected == ((s, k) in match)
            if selected:
                assert m.name == nests[s][match[s, k]].name
        yield g, s, seq, ix, (focal, partner), row


def rank(p, truth, sex):
    candidate = p[np.arange(len(truth)), truth]
    better = p > candidate[:, None]
    same = sex[truth, None] == sex[None, :]
    return (better.sum(1) + 1).tolist(), ((better & same).sum(1) + 1).tolist()


def evaluate(train, test, columns, group, names, isolate=True):
    include = (train["year"] == test["year"][0]) & (train["date"] != test["date"][0])
    if isolate:
        include &= train["margin"] >= sa.SEC
    a = np.flatnonzero(include)
    b = np.arange(len(train["name"]), len(train["name"]) + len(test["name"]))
    assert not set(test["sha"]) & set(train["sha"][a])
    all_names = np.unique(train["name"][a])
    assert set(all_names) == set(group.names)
    sex = np.array([group.sex[group.names.index(k)] for k in all_names])
    labels = np.searchsorted(all_names, np.r_[train["name"], test["name"]])
    d = {k: np.concatenate([train[k], test[v]]) for k, v in columns.items()}
    d["date"] = np.r_[train["date"], test["date"]]
    p = voice.fit_fold(d, labels, a, b, tuple(columns), len(all_names))
    r, s = rank(p, labels[b], sex)
    pair = np.searchsorted(all_names, names)
    x = p[:, pair]
    partner = x[:, 1] / x.sum(1)
    y = test["name"] == names[1]
    return {
        "train": len(a),
        "by_role": [int(np.sum(labels[a] == i)) for i in pair],
        "ranks": r,
        "sex_ranks": s,
        "partner": partner.tolist(),
        "correct": int((p.argmax(1) == labels[b]).sum()),
        "pair_correct": int(((partner > 0.5) == y).sum()),
        "pair_right_partner": int((partner[y] > 0.5).sum()),
        "right_partner": int((p.argmax(1)[y] == labels[b][y]).sum()),
        "choices": [int((sex == sex[i]).sum()) for i in pair],
    }


def passage(train, g, s, seq, ix, names, example):
    with sf.SoundFile(nm.filename(s)) as f:
        assert f.channels == 2 and f.samplerate == ex.SR
        clips = [
            sa.describe(f, sa.Sample(s, seq[j].start, seq[j].end, seq[j].name, j, "example")) for j in ix
        ]
    d = sa.pack(clips)
    assert len(set(d["sha"])) == len(ix)
    mic = int(d["level"][:, :2].min(0).argmax())
    log = np.log((d["end"] - d["start"]) / sa.SEC)
    d["length"] = np.column_stack([log, log**2, log**3])
    d["mic_level"] = np.column_stack([d["level"][:, :4], np.eye(4)[d["channel"]], np.full(len(ix), 2)])
    checks = 0
    for j, k in enumerate(ix):
        idx = np.flatnonzero((train["stem"] == s) & (train["row"] == k))
        if not len(idx):
            continue
        assert len(idx) == 1
        checks += 1
        for key in ("start", "end", "name", "sha"):
            assert train[key][idx[0]] == d[key][j]
        for key in ("ear", "spectrum", "length", "mic_level"):
            np.testing.assert_allclose(train[key][idx[0]], d[key][j], atol=1e-5)
    base = {"ear": "ear", "spectrum": "spectrum"}
    methods = {
        "voice": base,
        "broad": base,
        "length": {"length": "length"},
        "level": {"mic_level": "mic_level"},
        "first": {"ear": "m0_ear", "spectrum": "m0_spectrum"},
        "second": {"ear": "m1_ear", "spectrum": "m1_spectrum"},
    }
    return {
        "labels": [int(z[2] == "partner") for z in example["events"]],
        "channel": mic,
        "n": g.size,
        "duration": ((d["end"] - d["start"]) / 1000).tolist(),
        "gaps": ((d["start"][1:] - d["end"][:-1]) / 1000).tolist(),
        "db": d["level"][:, :2].tolist(),
        "verified": checks,
        "results": {k: evaluate(train, d, v, g, names, k != "broad") for k, v in methods.items()},
    }


def main():
    job = nm.Run("0468 The intervening voice", ["train", "A", "B"])
    with job.stage("train"):
        train = voice.read()
        sa.init()
    out = []
    for i, params in enumerate(excerpts()):
        with job.stage("AB"[i]):
            out.append(passage(train, *params))
    return out
