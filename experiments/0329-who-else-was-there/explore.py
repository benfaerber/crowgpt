"""Looks taken after the planned tests were scored. Nothing here is a test."""

import json

import numpy as np
from checklists import ReportReader
from outings import OutingSounds
from run import HERE, ByObserver, CrowdControl, Sample, held_out
from scipy.stats import spearmanr


class Explorer:
    def __init__(self):
        reader = ReportReader()
        outings = OutingSounds().load()
        reports = [reader.read(outing.checklist) for outing in outings]
        self.everyone = Sample(outings, reports)
        self.held_out = self.everyone.where(lambda o, _: held_out(o.observer))
        self.head = CrowdControl().head

    def crowd(self, sample, part):
        values = np.stack([getattr(outing, part) for outing in sample.outings])
        return self.head.predict_proba(values)[:, 1]

    def count_tracking(self, part):
        """The control again, reading the mean crow window or the mean background."""
        sample = self.held_out.where(lambda _, r: r.crows is not None)
        score, count = self.crowd(sample, part), np.array([r.crows for r in sample.reports])
        values = []
        for observer in np.unique(sample.observers):
            own = sample.observers == observer
            if own.sum() >= 3 and len(set(count[own])) > 1:
                values.append(spearmanr(score[own], count[own]).statistic)
        return np.array(values)

    def one_circumstance(self, name):
        sample = self.held_out.where(lambda _, r: r.complete).with_both_kinds()
        score = np.array([getattr(r, name) for r in sample.reports], dtype=float)
        return ByObserver.summary(np.array(list(ByObserver.auc(sample, score).values())))

    def labels(self):
        out = {}
        for name, keep in (("tight", lambda _, r: r.tight), ("complete", lambda _, r: r.complete)):
            sample = self.everyone.where(keep)
            both = sample.with_both_kinds()
            out[name] = {
                "outings": len(sample.outings),
                "with_raptor": int(sample.raptor.sum()),
                "observers": len(set(sample.observers)),
                "observers_with_both_kinds": len(set(both.observers)),
            }
        return out


def main():
    e = Explorer()
    calls, ground = e.count_tracking("crow_mean"), e.count_tracking("background_mean")
    out = {
        "labels": e.labels(),
        "count_tracking": {
            "calls": ByObserver.summary(calls),
            "background": ByObserver.summary(ground),
            "difference": ByObserver.summary(calls - ground),
        },
        "ranking_by": {k: e.one_circumstance(k) for k in ("species", "hours", "km")},
    }
    (HERE / "exploratory.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
