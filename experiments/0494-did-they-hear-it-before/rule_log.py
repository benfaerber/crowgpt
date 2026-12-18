import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

Run = ll.Run

LABELS = ("learning", "control", "confusing", "return-to-normal")
PHASE = ("4v4", "8v8", "confusing", "return-to-normal")


@dataclass(frozen=True)
class Row:
    time: datetime
    box: str
    phase: str
    sound: str
    caller: str
    stem: str
    interrupt: int
    target: bool
    food: bool
    rt: int
    trained: bool

    @property
    def old_rule(self):
        return self.trained != self.interrupt

    @property
    def changed(self):
        return self.trained != self.target

    @property
    def pair(self):
        return self.sound, self.caller

    @property
    def day(self):
        return self.time.date()


def parse(r, goal):
    p = Path(r["stimulus_name"])
    sound, stim, take, vocal, *detail = p.stem.split("_")
    sound = sound.upper()
    if not detail:
        assert vocal == "norm"
        vocal = ""
    assert sound in {"DC", "TH", "TE"} and stim == "Stim" and 1 <= int(take) <= 10
    assert r["condition_name"] in ("Rewarded", "Unrewarded") and r["max_wait"] == "6.0"
    assert all(r[k] in ("True", "False") for k in ("response", "reward", "correct"))
    target = r["condition_name"] == "Rewarded"
    assert p.parent.name == ("reward" if target else "nonreward")
    interrupt = int(r["response"] == "True")
    food = r["reward"] == "True"
    rt = ll.blank(r["rt"])
    assert (rt != -1) == bool(interrupt)
    assert (r["correct"] == "True") == (target != interrupt)
    assert not food or (target and not interrupt)
    return Row(
        datetime.fromisoformat(r["time"]),
        p.parents[1].name,
        p.parents[2].name,
        sound,
        vocal,
        p.stem,
        interrupt,
        target,
        food,
        rt,
        sound == goal,
    )


@dataclass
class Record:
    code: int
    test: str
    goal: str
    all: list
    selected: dict
    trained: set

    def rows(self, label, earliest=False):
        if not earliest:
            return self.selected.get(label, [])
        phase = PHASE[LABELS.index(label)]
        valid = [q for q in self.all if q.phase == phase]
        return [q for q in valid if q.day == valid[0].day]

    def new(self, q):
        return q.pair not in self.trained

    def added(self, label, earliest=False):
        return [q for q in self.rows(label, earliest) if self.new(q)]


def scan(z):
    root = ll.member(z, "data/confusion/")
    counts = Counter()
    birds = {}
    raw = defaultdict(dict)
    indices = defaultdict(lambda: defaultdict(list))
    names = defaultdict(set)
    for path in z.namelist():
        if not path.startswith(root) or not path.endswith("_trialdata.csv"):
            continue
        test, goal, subject, folder, *tail = path[len(root) :].split("/")
        rows = ll.table(z, path)
        counts["files"] += 1
        counts["rows"] += len(rows)
        if not tail[-1].startswith(subject + "_"):
            counts["mismatch_files"] += 1
            counts["mismatch_rows"] += len(rows)
            continue
        assert birds.setdefault(subject, (test, goal)) == (test, goal)
        label = tail[0] if folder == "day_labels" else ""
        counts["selected_files" if label else "dated_files"] += 1
        counts["selected_rows" if label else "dated_rows"] += len(rows)
        for r in rows:
            t = r["time"]
            if label:
                indices[subject][label].append(t)
            else:
                days = (
                    datetime.fromisoformat(t).date() - datetime.strptime(folder, "%d%m%y").date()
                ).days
                assert days in (0, 1)
                counts["after_midnight"] += days
            assert raw[subject].setdefault(t, r) == r
            names[subject, t].add(bool(label))
    counts["selected_only"] = sum(v == {True} for v in names.values())
    counts["dated_only"] = sum(v == {False} for v in names.values())
    counts["both"] = sum(len(v) == 2 for v in names.values())
    counts["unique"] = len(names)
    assert counts["both"] + counts["selected_only"] == counts["selected_rows"]
    assert counts["both"] + counts["dated_only"] == counts["dated_rows"]
    return birds, raw, indices, dict(counts)


def records(z):
    birds, raw, indices, counts = scan(z)
    training = defaultdict(set)
    out = {}
    for i, (b, (test, goal)) in enumerate(sorted(birds.items()), 1):
        times = {t: parse(r, goal) for t, r in sorted(raw[b].items())}
        selected = {k: [times[t] for t in sorted(v)] for k, v in indices[b].items()}
        for label, phase in zip(LABELS, PHASE, strict=True):
            if label not in selected:
                assert label == "control"
                continue
            assert {q.phase for q in selected[label]} == {phase}
            assert len({q.day for q in selected[label]}) == 1
        assert len(set(times.values())) == len(times)
        if "control" in selected:
            training[test].update(q.pair for q in selected["learning"])
        out[b] = Record(i, test, goal, list(times.values()), selected, training[test])
    assert len(out) == 8 and len(training) == 2 and all(len(v) == 8 for v in training.values())
    for t in out.values():
        for r in t.all:
            if r.phase == "confusing":
                assert r.changed == t.new(r)
            elif r.phase in PHASE:
                assert not r.changed
        if "control" in t.selected:
            assert {q.pair for q in t.rows("learning")} == t.trained
    return out, counts


def validate(z, logs):
    summary = ll.table(z, ll.member(z, "results/resultsConfusionR.csv"))
    total = Counter()
    keys = set()
    for row in summary:
        subject = row["Subject"]
        record = logs[subject]
        assert record.goal == row["trained_reward"] and record.test == row["test"]
        condition = row["Condition"]
        if condition == "Learning":
            examples = record.rows("learning")
        elif condition in ("Normal", "Confusing"):
            examples = [q for q in record.rows("confusing") if q.changed == (condition == "Confusing")]
        else:
            assert condition in ("old_congruant", "new_congruant")
            examples = [
                q for q in record.rows("control") if record.new(q) == condition.startswith("new")
            ]
        mask = [q.interrupt for q in examples if q.target == (row["Re"] == "Y")]
        assert sum(mask) == int(row["Int"]) and len(mask) - sum(mask) == int(row["NoInt"])
        total[condition] += len(mask)
        keys.add((subject, condition, row["Re"]))
    main = {b for b, r in logs.items() if r.rows("control")}
    assert {b for b, _, _ in keys} == main and len(main) == 7 and len(keys) == len(summary) == 70
    assert sum(total.values()) == sum(len(logs[b].rows(k)) for b in main for k in LABELS[:3])
    return {"rows": len(keys), "trials": sum(total.values()), "counts": dict(total)}


def read():
    with ll.archive() as z:
        logs, totals = records(z)
        check = validate(z, logs)
    return list(logs.values()), totals, check


def exposure(r, label, early):
    rows = r.rows(label, early)
    if not rows:
        return None
    d = rows[0].day
    prior = [q for q in r.all if q.day < d]
    additions = r.added(label, early)
    info = {}
    for a, attr in (("files", "stem"), ("pairs", "pair"), ("voices", "caller")):
        current = {getattr(q, attr) for q in additions}
        history = {getattr(q, attr) for q in prior}
        info[a] = [len(current), len(current & history)]
    complete = {(q.stem, q.target) for q in rows}
    return {
        "day": (d - r.rows("learning")[0].day).days,
        "trials": len(rows),
        "added_trials": len(additions),
        **info,
        "prior_same_design": len({q.day for q in prior if q.phase == rows[0].phase}),
        "earlier_same_rule_and_file": len(complete & {(q.stem, q.target) for q in prior}),
        "earlier_opposite_rule_and_file": len(complete & {(q.stem, not q.target) for q in prior}),
        "added_reversed": sum(q.changed for q in additions),
        "eligible_waits": sum(q.target and not q.interrupt for q in rows),
        "logged_rewards": sum(q.food for q in rows),
    }


def audit(r):
    result = {
        "id": r.code,
        "test": r.test[:2],
        "trained": r.goal,
        "included": bool(r.rows("control")),
        "ledger": len(r.all),
    }
    for k in ("control", "confusing"):
        result[k] = exposure(r, k, False)
        result["first_" + k] = exposure(r, k, True)
    change = {q.stem for q in r.added("confusing")}
    back = r.rows("return-to-normal")
    returned = {q.stem for q in back}
    training = {q.stem for q in r.rows("learning")}
    known = {q.stem for q in r.rows("confusing") if not q.changed}
    older = {q.stem for q in r.all if q.day < back[0].day}
    result["return"] = {
        "trials": len(back),
        "files": len(returned),
        "seen_changed": len(returned & change),
        "seen_training": len(returned & training),
        "seen_stable": len(returned & known),
        "not_in_reversal": len(returned - (change | known)),
        "not_previously_present": len(returned - older),
    }
    return result
