"""How small a reaction could this have seen? Quiet moments stand in for calls,
with a known movement added to one bird (the caller) and to the rest. The
staged flocks copy the real ones: the same people, moments and bird counts.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/rehearse.py
"""

from __future__ import annotations

import numpy as np

from paths import HERE, in_development, load, save
from reactions import Event, Gallery, Reading, Reckoning, Settings

ROUNDS = 400
CALLER = 0.3
WINDOWS = ((0.1, 0.9), (0.1, 1.6), (0.3, 2.3))


class Rehearsal:
    def __init__(self, after: tuple[float, float]):
        self.after = after
        gallery = Gallery(Settings(after=after))
        self.quiet = gallery.events("quiet")
        self.passing = len(self.quiet) / sum(row["status"] != "" for row in gallery.rows.values())
        heard = gallery.heard
        self.calls = [moment for moment in load("moments.json") if moment["kind"] == "call"
                      and not in_development(moment["uploader"])
                      and heard[moment["id"]]["corvid_alone"] >= gallery.settings.min_corvid_alone]
        self.company = self._by_person([event for event in self.quiet if event.birds >= 2])
        self.alone = self._by_person([event for event in self.quiet if event.birds == 1])
        self.random = np.random.default_rng(320)

    @staticmethod
    def _by_person(events):
        people = {}
        for event in events:
            people.setdefault(event.person, []).append(event)
        return list(people.values())

    def power(self, listener: float) -> dict:
        tally = {"found": 0, "second_bird_naive": 0, "second_bird_safe": 0}
        values, people = [], []
        for _ in range(ROUNDS):
            book = Reckoning(self._staged(listener), self.quiet)
            book.DRAWS = 600
            estimate = book.listeners()
            values.append(estimate.value)
            people.append(estimate.people)
            tally["found"] += estimate.clear
            tally["second_bird_naive"] += book.change(Reading.without_top).low > 0
            tally["second_bird_safe"] += book.change(Reading.without_top, against=Reading.birds).low > 0
        return {"listeners_move": listener, "after": self.after, "people": int(np.median(people)),
                **{name: round(count / ROUNDS, 3) for name, count in tally.items()},
                "mean_estimate": round(float(np.mean(values)), 3), "spread": round(float(np.std(values)), 3)}

    def _staged(self, listener: float) -> list[Event]:
        staged = []
        for moment in self.calls:
            if self.random.random() > self.passing:
                continue
            values = self._still(len(moment["birds"])) + listener
            values[self.random.integers(len(values))] += CALLER - listener
            staged.append(Event(moment["id"], moment["uploader"], moment["clip"], "call", values, values * 0, {}, {}))
        return staged

    def _still(self, birds: int) -> np.ndarray:
        values = np.zeros(0)
        while len(values) < birds:
            person = (self.alone if birds == 1 else self.company)
            moments = person[self.random.integers(len(person))]
            values = np.append(values, self.random.permutation(moments[self.random.integers(len(moments))].responses))
        return values[:birds].copy()


def main():
    table = []
    for after in WINDOWS:
        rehearsal = Rehearsal(after)
        for listener in (0.0, 0.1, 0.2, 0.3):
            table.append(rehearsal.power(listener))
            print(table[-1], flush=True)
    save("rehearsal.json", table, HERE)


if __name__ == "__main__":
    main()
