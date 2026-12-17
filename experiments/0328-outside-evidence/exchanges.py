"""The four questions that need only the labels: who called, when, beside whom."""

from collections import Counter, defaultdict

import numpy as np

from colony import CHORUS, Situation

NEAR, SOON, LATER = 600.0, 2.0, 5.0
COMPANIONS = [("Bashir", "Gigi"), ("Jolene", "Osiris"), ("Jonas", "Merlin"), ("Kafka", "Pomme"),
              ("Elie", "Tom"), ("Leo", "Cassandra"), ("Bussell", "Fry")]
MATE = {a: b for pair in COMPANIONS for a, b in (pair, pair[::-1])}


class Birds:
    """One value per bird; every bird counts once."""

    def __init__(self, values, colony_of, least=3, seed=328):
        self.values = {b: float(np.mean(v)) for b, v in values.items() if len(v) >= least}
        self.cases = {b: len(v) for b, v in values.items() if len(v) >= least}
        self.colony_of, self.seed = colony_of, seed

    def summary(self, centre=0.0, draws=20000):
        rng = np.random.default_rng(self.seed)
        x = np.array(list(self.values.values())) - centre
        boot = x[rng.integers(0, len(x), (draws, len(x)))].mean(1)
        flips = (rng.choice([-1, 1], (draws, len(x))) * x).mean(1)
        by_colony = defaultdict(list)
        for bird, value in self.values.items():
            by_colony[self.colony_of[bird]].append(value)
        low, high = np.percentile(boot, [2.5, 97.5])
        return {"estimate": float(x.mean() + centre), "low": float(low + centre), "high": float(high + centre),
                "p": float((1 + np.sum(np.abs(flips) >= abs(x.mean()) - 1e-12)) / (1 + draws)),
                "birds": len(x), "cases": sum(self.cases.values()),
                "above": int((x > 0).sum()), "by_colony": {c: float(np.mean(v)) for c, v in by_colony.items()},
                "by_bird": {b: [round(v, 3), self.cases[b]] for b, v in self.values.items()}}


def first_after(recording, time, span, bird):
    """Delay to another bird's call if that is the first thing heard, else None."""
    for label in recording.after(time)[:1]:
        if label.start - time <= span and label.is_call_by_other(bird):
            return label.start - time
    return None


def calls_within(recording, bird, start, span, chorus):
    names = {bird, CHORUS} if chorus else {bird}
    for label in recording.after(start + 1e-9):
        if label.start - start > span:
            return False
        if label.who in names and not label.song:
            return True
    return False


class Answers:
    """S1: is an opening followed by another bird more than an equally long quiet gap is?"""

    EDGES = (0, 0.5, 1, 2, 3, 5)

    def __init__(self, colony):
        self.colony = colony

    @staticmethod
    def matched(opening):
        r, length = opening.recording, opening.label.end - opening.label.start
        for begin, end in r.gaps:
            at = begin + opening.quiet
            if end <= at + length or end == opening.label.start or abs(at - opening.label.start) > NEAR:
                continue
            if at + length + LATER <= r.seconds:
                yield at + length

    def pairs(self):
        for o in self.colony.openings:
            if o.label.end + LATER > o.recording.seconds:
                continue
            others = [first_after(o.recording, m, LATER, o.bird) for m in self.matched(o)]
            if others:
                yield o, (o.wait if o.answered else None), others

    def test(self):
        values, curve = defaultdict(list), []
        rates = []
        for o, own, others in self.pairs():
            hit = float(own is not None and own <= SOON)
            base = np.mean([x is not None and x <= SOON for x in others])
            values[o.bird].append(hit - base)
            rates.append((hit, base))
            curve.append([[own is not None and a < own <= b or (a == 0 and own == 0),
                           np.mean([x is not None and a < x <= b for x in others])]
                          for a, b in zip(self.EDGES[:-1], self.EDGES[1:])])
        result = Birds(values, self.colony.colony_of).summary()
        result["after_opening"], result["after_quiet"] = np.mean(rates, axis=0).tolist()
        result["per_second"] = [
            {"from": a, "to": b, "after_opening": float(c[0] / (b - a)), "after_quiet": float(c[1] / (b - a))}
            for a, b, c in zip(self.EDGES[:-1], self.EDGES[1:], np.mean(curve, axis=0))]
        return result


class Openers:
    """S2: is a bird more likely to call again once a named bird has answered it?"""

    def __init__(self, colony):
        self.colony = colony
        self.strata = defaultdict(list)
        for o in colony.openings:
            self.strata[o.bird, o.recording.name].append(o)

    def differences(self, chorus):
        out = defaultdict(list)
        for group in self.strata.values():
            for o in group:
                if not (o.answered and o.next.named) or o.label.end + o.wait + LATER > o.recording.seconds:
                    continue
                rivals = [x for x in group if x is not o and x.wait >= o.wait
                          and x.label.end + o.wait + LATER <= x.recording.seconds
                          and not (x.ending != "nobody" and x.wait == o.wait)]
                if rivals:
                    own = calls_within(o.recording, o.bird, o.label.end + o.wait, LATER, chorus)
                    base = np.mean([calls_within(x.recording, x.bird, x.label.end + o.wait, LATER, chorus)
                                    for x in rivals])
                    out[o.bird].append(own - base)
        return out

    @staticmethod
    def silent(recording, bird, time, span=30.0):
        return not any(x.who == bird and x.end > time - span and x.start < time for x in recording.labels)

    def excitement(self, chorus):
        """Rise in a silent bystander's calling after another bird opens."""
        out = defaultdict(list)
        for o in self.colony.openings:
            r, at = o.recording, o.label.start
            present = sorted({x.who for x in r.labels if x.named and not x.song} - {o.bird})
            moments = [b + o.quiet for b, e in r.gaps
                       if e > b + o.quiet and abs(b + o.quiet - at) <= NEAR and b + o.quiet + LATER <= r.seconds
                       and e != at]
            if at + LATER > r.seconds:
                continue
            for bird in present:
                quiet = [m for m in moments if self.silent(r, bird, m)]
                if quiet and self.silent(r, bird, at):
                    out[bird].append(calls_within(r, bird, at, LATER, chorus)
                                     - np.mean([calls_within(r, bird, m, LATER, chorus) for m in quiet]))
        return out

    def test(self):
        result = {}
        for name, chorus in (("chorus_is_not_a_call", False), ("chorus_is_a_call", True)):
            raw = Birds(self.differences(chorus), self.colony.colony_of)
            general = Birds(self.excitement(chorus), self.colony.colony_of)
            beyond = {b: [v - general.values[b]] for b, v in raw.values.items() if b in general.values}
            result[name] = {"after_answer": raw.summary(), "bystander": general.summary(),
                            "beyond_bystander": Birds(beyond, self.colony.colony_of, least=1).summary()}
        return result


class Companions:
    """S3: does the usual companion answer more than its share?"""

    def __init__(self, colony):
        self.colony = colony

    def test(self):
        values, seen, beside = defaultdict(list), [], Counter()
        for o in self.colony.openings:
            mate = MATE.get(o.bird)
            if mate is None or not (o.answered and o.next.named):
                continue
            windows = [(x.label.end, x.label.end + LATER) for x in self.colony.openings
                       if x.recording is o.recording and x.bird == o.bird]
            calls = [x.who for x in o.recording.labels
                     if x.named and not x.song and x.who != o.bird
                     and not any(a <= x.start <= b for a, b in windows)]
            if mate in calls:
                share = calls.count(mate) / len(calls)
                values[o.bird].append((o.next.who == mate) - share)
                seen.append((o.next.who == mate, share))
                beside["beside companion" if Situation.neighbours(o.label.event) else "not noted beside"] += 1
        result = Birds(values, self.colony.colony_of).summary()
        result["answers_by_companion"], result["share_expected"] = np.mean(seen, axis=0).tolist()
        result["notes"] = dict(beside)
        return result


class Sequences:
    """S4: the slowing of call sequences, when one bird is known to make every call."""

    GAP = 1.0

    def __init__(self, colony):
        self.colony = colony

    def runs(self, recording):
        reached, run = 0.0, []
        for label in recording.labels:
            joins = (run and label.who == run[-1].who and not label.song
                     and label.start - run[-1].end <= self.GAP)
            if not joins:
                if run:
                    yield run
                run = [label] if label.named and not label.song and label.start >= reached else []
            else:
                run.append(label)
            reached = max(reached, label.end)
        if run:
            yield run

    def test(self):
        slower, sizes, restart, steps = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
        for recording in self.colony.recordings:
            last = {}
            for run in self.runs(recording):
                bird, beats = run[0].who, np.diff([x.start for x in run])
                if len(run) >= 4:
                    slower[bird].append(np.sign(beats[-1] - beats[0]) / 2 + 0.5)
                    sizes[bird].append(np.log(beats[-1] / beats[0]))
                    steps[bird].append(np.sign(beats[-1] - beats[-2]) / 2 + 0.5)
                before = last.get(bird)
                if before is not None and len(run) >= 3 and run[0].start - before[0] <= 60:
                    restart[bird].append(np.sign(before[1] - beats[0]) / 2 + 0.5)
                if len(run) >= 3:
                    last[bird] = (run[-1].end, beats[-1])
        owner = self.colony.colony_of
        return {"last_longer_than_first": Birds(slower, owner).summary(0.5),
                "log_ratio_last_to_first": Birds(sizes, owner).summary(),
                "last_longer_than_previous": Birds(steps, owner).summary(0.5),
                "next_run_opens_faster": Birds(restart, owner).summary(0.5)}


def holm(ps):
    order, out, worst = sorted(ps, key=ps.get), {}, 0.0
    for rank, name in enumerate(order):
        worst = max(worst, min(1.0, ps[name] * (len(ps) - rank)))
        out[name] = worst
    return out
