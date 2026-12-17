"""Looks taken after the held-out half was scored. None of it changes the verdict.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/explore.py
"""

from __future__ import annotations

from dataclasses import asdict, replace

import numpy as np

from paths import HERE, save
from reactions import Estimate, Gallery, People, Reading, Reckoning, Settings

FIRST = (0.1, 0.9)


class Afterwards:
    def __init__(self):
        self.rows = Gallery.read()

    def gallery(self, **settings) -> Gallery:
        return Gallery(Settings(**{"after": FIRST, **settings}), self.rows)

    def listeners(self, keep=lambda event: True, **settings) -> dict:
        gallery = self.gallery(**settings)
        calls = [event for event in gallery.events("call") if event.birds == 1 or keep(event)]
        return asdict(Reckoning(calls, gallery.events("quiet")).listeners())

    def same_clip(self) -> dict:
        """All birds at a call less the quiet moments of that very clip."""
        gallery = self.gallery()
        quiet = {}
        for event in gallery.events("quiet"):
            if event.birds >= 2:
                quiet.setdefault(event.clip, []).append(Reading.birds(event))
        paired = [replace(event, responses=event.responses - np.mean(quiet[event.clip]))
                  for event in gallery.events("call") if event.birds >= 2 and len(quiet.get(event.clip, [])) >= 2]
        people = People(paired, lambda event: np.array([Reading.birds(event)]))
        return asdict(Estimate.of(float(people.mean()[0]), people.redraws(10000, np.random.default_rng(1))[:, 0], len(people)))

    def just_before(self) -> dict:
        """Movement in the last 0.3 s before the sound, where no listener could be answering it."""
        gallery = self.gallery(before=(-1.5, -0.5), after=(-0.3, -0.06))
        book = Reckoning(gallery.events("call"), gallery.events("quiet"))
        return {"birds_in_company": asdict(book.change()), "lone_callers": asdict(book.caller())}

    def single_people(self) -> dict:
        gallery = self.gallery()
        calls, quiet = gallery.events("call"), gallery.events("quiet")
        names = sorted({event.person for event in calls if event.birds >= 2})
        values = []
        for name in names:
            book = Reckoning([event for event in calls if event.person != name], quiet)
            book.DRAWS = 50
            values.append(book.listeners().value)
        return {"lowest": round(min(values), 3), "highest": round(max(values), 3), "people": len(names)}


def main():
    look = Afterwards()
    results = {
        "everyone": look.listeners(),
        "three or more birds": look.listeners(lambda event: event.birds >= 3),
        "exactly two birds": look.listeners(lambda event: event.birds == 2),
        "American Crow calls": look.listeners(lambda event: event.heard["species"] == "American Crow"),
        "steadier camera": look.listeners(most_travel=0.1),
        "surer calls": look.listeners(min_corvid_alone=0.5),
        "half to second and a half": look.listeners(after=(0.5, 1.5)),
        "all birds, against the same clip": look.same_clip(),
        "just before the sound": look.just_before(),
        "leaving one person out": look.single_people(),
    }
    save("explore.json", results, HERE)
    for name, value in results.items():
        print(name, value)


if __name__ == "__main__":
    main()
