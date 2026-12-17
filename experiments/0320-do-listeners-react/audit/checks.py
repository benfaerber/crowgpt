"""Recomputes the result and tries to break it, from cached numbers only.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/audit/checks.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, replace
from math import exp
from pathlib import Path
from statistics import NormalDist

import numpy as np

from cached import FIRST, USUAL, Account, Cache, beyond_patches, of_birds, of_patches

PLACEBOS = {"-0.9 to -0.4 s, against -1.9 to -1.0": ((-0.9, -0.4), (-1.9, -1.0)),
            "-1.1 to -0.3 s, against -1.9 to -1.2": ((-1.1, -0.3), (-1.9, -1.2)),
            "-0.6 to -0.3 s, against -1.5 to -0.7": ((-0.6, -0.3), (-1.5, -0.7))}
ROUNDS = 300


class Half:
    def __init__(self, moments, keep=lambda m: True):
        self.quiet = [m for m in moments if m.kind == "quiet"]
        self.calls = [m for m in moments if m.kind == "call" and keep(m)]

    def account(self, **how) -> Account:
        return Account(self.calls, self.quiet, **how)


class Audit:
    def __init__(self):
        self.cache = Cache()
        self.moments = self.cache.read()
        self.held = Half(self.moments, lambda m: not m.develops)
        self.all = Half(self.moments)
        self.findings = {}

    def note(self, name: str, value):
        self.findings[name] = asdict(value) if hasattr(value, "low") else value
        print(f"{name:72s} {value}")

    def run(self):
        for check in (self.primary, self.who_is_alone, self.lone_callers, self.placebo_times, self.american_crows,
                      self.power, self.pretend_calls, self.before_or_after):
            print(f"\n{check.__name__.replace('_', ' ')}")
            check()
        (Path(__file__).parent / "checks.json").write_text(json.dumps(self.findings, indent=1) + "\n")

    def primary(self):
        for name, half in (("held out", self.held), ("everyone", self.all)):
            account = half.account()
            self.note(f"{name}: listeners", account.listeners)
            self.note(f"{name}: all birds in company", account.everyone)
            self.note(f"{name}: lone callers", account.lone)
            self.note(f"{name}: listeners beyond patches", half.account(read=beyond_patches).listeners)
        loud = Half(self.moments, lambda m: not m.develops and (len(m.birds) == 1 or m.rise_db >= 15))
        self.note("held out, calls 15 dB or more above the quiet: listeners", loud.account().listeners)

    def who_is_alone(self):
        lone = [m for m in self.all.calls if len(m.birds) == 1]
        company = [m for m in self.all.calls if m.company]
        self.note("lone calls", len(lone))
        self.note("lone calls that began with two or more counted birds", sum(m.counted > 1 for m in lone))
        self.note("lone calls with nothing else detected", sum(m.truly_alone for m in lone))
        self.note("company calls", len(company))
        self.note("company calls that lost a bird at the gates", sum(len(m.birds) < m.counted for m in company))
        for name, half in (("held out", self.held), ("everyone", self.all)):
            self.note(f"{name}: listeners, caller from crows truly alone",
                      half.account(lone=lambda m: m.truly_alone).listeners)
            self.note(f"{name}: listeners, share by birds in view",
                      half.account(lone=lambda m: m.counted == 1, share=lambda m: 1 / m.counted).listeners)

    def lone_callers(self):
        patched = lambda m: np.isfinite(m.patch).any()
        for name, half in (("held out", self.held), ("everyone", self.all)):
            for who, lone in (("lone", lambda m: len(m.birds) == 1), ("truly alone", lambda m: m.truly_alone)):
                self.note(f"{name}, {who}: patches beside them", half.account(read=of_patches, lone=lone).lone)
                self.note(f"{name}, {who}: bird beyond its patch", half.account(read=beyond_patches, lone=lone).lone)
                self.note(f"{name}, {who}: bird, where a patch exists",
                          half.account(lone=lambda m, lone=lone: lone(m) and patched(m)).lone)
                self.note(f"{name}, {who}: bird, where no patch fits",
                          half.account(lone=lambda m, lone=lone: lone(m) and not patched(m)).lone)
        sound = self.cache.read((-0.3, 0.3), (-1.5, -0.5))
        self.note("everyone, lone: bird beyond its patch, 0.3 s either side of the onset",
                  Half(sound).account(read=beyond_patches).lone)
        self.note("held out, lone: the same", Half(sound, lambda m: not m.develops).account(read=beyond_patches).lone)

    def placebo_times(self):
        for name, (after, before) in PLACEBOS.items():
            moments = self.cache.read(after, before)
            held = Half(moments, lambda m: not m.develops).account()
            self.note(f"held out, {name}: listeners", held.listeners)
            self.note(f"held out, {name}: all birds", held.everyone)
            self.note(f"everyone, {name}: listeners", Half(moments).account().listeners)

    def american_crows(self):
        own = lambda m: m.species == "American Crow"
        clips = {m.clip for m in self.all.calls if own(m)}
        self.note("as explored: every quiet moment, every lone caller",
                  Half(self.moments, lambda m: own(m) or len(m.birds) == 1).account().listeners)
        for name, window in (("after the call", (FIRST, USUAL)), ("before the call", next(iter(PLACEBOS.values())))):
            moments = [m for m in self.cache.read(*window) if m.kind == "call" or m.clip in clips]
            self.note(f"their own quiet moments and lone callers, {name}", Half(moments, own).account().listeners)

    def power(self):
        error = self.held.account().listeners.error
        normal = NormalDist()
        smallest = (normal.inv_cdf(0.975) + normal.inv_cdf(0.8)) * error
        self.note("standard error", error)
        self.note("smallest change found 80% of the time", f"{smallest:.3f} log = {100 * (exp(smallest) - 1):.0f}%")
        for change in (0.095, 0.2, 0.3):
            self.note(f"chance of finding {change} log", round(1 - normal.cdf(1.96 - change / error), 2))

    def pretend_calls(self):
        """Quiet moments of other people stand in for the held-out calls, with a
        caller moving 0.15 and listeners moving 0 or 0.2."""
        random = np.random.default_rng(9)
        found, values = {0.0: 0, 0.2: 0}, []
        for seed in range(ROUNDS):
            staged = self._staged(random)
            rest = [m for m in self.held.quiet if m.id not in {s.id for s in staged}]
            for listener in found:
                figure = Account([self._moved(m, listener, random) for m in staged], rest, seed=seed, draws=1000).listeners
                found[listener] += figure.low > 0 or figure.high < 0
                values += [figure.value] * (listener == 0)
        self.note("false alarms", round(found[0.0] / ROUNDS, 3))
        self.note("0.2 log found", round(found[0.2] / ROUNDS, 3))
        self.note("spread of the estimate", round(float(np.std(values)), 3))

    def _staged(self, random) -> list:
        staged = []
        for company in (True, False):
            wanted = self._by_person([m for m in self.held.calls if m.company == company])
            offered = self._by_person([m for m in self.held.quiet if m.company == company])
            for person, real in zip(random.permutation(len(offered)), wanted):
                stand_ins = offered[person]
                staged += [stand_ins[i] for i in random.permutation(len(stand_ins))[:len(real)]]
        return staged

    @staticmethod
    def _by_person(moments) -> list[list]:
        people = defaultdict(list)
        for moment in moments:
            people[moment.person].append(moment)
        return list(people.values())

    @staticmethod
    def _moved(moment, listener: float, random):
        moved = replace(moment)
        moved.bird = moment.bird + (listener if moment.company else 0)
        caller = random.integers(len(moved.bird))
        moved.bird[caller] = moment.bird[caller] + 0.15
        return moved

    def before_or_after(self):
        """Within one clip: were birds quieter than usual before a call, or busier after?"""
        for name, company in (("company", True), ("lone", False)):
            usual, gaps = defaultdict(list), defaultdict(list)
            for m in self.all.quiet:
                if m.company == company:
                    usual[m.clip].append([m.level(USUAL), m.level(FIRST)])
            for m in self.all.calls:
                if m.company == company and len(usual[m.clip]) >= 2:
                    gaps[m.person].append(np.array([m.level(USUAL), m.level(FIRST)]) - np.mean(usual[m.clip], axis=0))
            table = np.array([np.mean(rows, axis=0) for rows in gaps.values()])
            error = table.std(axis=0) / np.sqrt(len(table))
            for side, when in enumerate(("before", "after")):
                self.note(f"{name}, {when} the call against the same clip",
                          f"{table[:, side].mean():+.3f} (se {error[side]:.3f}, {len(table)} people)")


if __name__ == "__main__":
    Audit().run()
