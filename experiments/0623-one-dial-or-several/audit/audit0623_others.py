"""Attack 4: the control 0623 did not run. Do sounds that are no crow, cut from the same recordings, show the same dials?

The earlier audit cut up to three other loud sounds from each recording and kept BirdNET's fingerprint of each. A
crow's call and another loud sound in the same twenty seconds share the recorder, the file, the place and its echo.
If the extra dials, the interior West's second dial and its distance off the line are in the no-crow sounds as they
are in the crow calls of the same recordings, they belong to the recording.
"""

import sys

import numpy as np
from audit0623_common import HERE, SIX, THREE, Deal, Regions, Reported, Rows  # isort: skip  puts the earlier audit on the path

from audit0349_others import OtherSounds
from audit0349_species import Head, chance
from audit0623_dials import Contest, Through
from audit0623_where import Apart, Space, Units, interval

C3, I3, E3 = 0, 1, 2
C4, P4, E4 = 0, 2, 3
NO_CROW = 0.02
CROW = 0.5


class Sounds:
    """Each recording's other loud sounds as one fingerprint: the mean of those on one side of a bar for 'crow', as a recording's calls are averaged."""

    def __init__(self, rows):
        items = OtherSounds().items
        assert [item["id"] for item in items] == [int(i) for i in rows.ids]
        head = Head()
        self.count = len(items)
        self.row = np.array([n for n, item in enumerate(items) for _ in item["others"]])
        self.vector = np.stack([o["vector"] for item in items for o in item["others"]]).astype("f8")
        self.crow = chance(head.scores(self.vector)[:, head.crows].max(1))

    def fingerprint(self, pick):
        out = np.full((self.count, self.vector.shape[1]), np.nan)
        for n in np.unique(self.row[pick]):
            out[n] = self.vector[pick & (self.row == n)].mean(0)
        return out

    def no_crow(self, bar=NO_CROW):
        return self.fingerprint(self.crow < bar)

    def crows(self):
        return self.fingerprint(self.crow >= CROW)


class ClassMeans:
    """Averages of a few columns by class, a recordist one vote, with the same averages over recordists drawn again."""

    def __init__(self, values, person, label, draws=1000, seed=3):
        units = Units(values, person, label)
        self.units = units
        self.weights = np.random.default_rng(seed).multinomial(units.people, np.full(units.people, 1 / units.people), draws).astype(float)

    def _means(self, times):
        u = self.units
        out = []
        for c in range(u.classes):
            mine = u.cls == c
            out.append(times[u.who[mine]] @ u.mean[mine] / max(times[u.who[mine]].sum(), 1e-12))
        return np.array(out)

    def read(self, measure):
        """`measure` turns the classes-by-columns table of averages into one number."""
        value = measure(self._means(np.ones(self.units.people)))
        return interval(value, [measure(self._means(w)) for w in self.weights])


class Attack:
    def __init__(self):
        self.r = r = Rows()
        self.regions = Regions(r.lat, r.lng)
        self.sounds = Sounds(r)

    def what_there_is(self):
        r, six, out = self.r, self.regions.six, {}
        for name, x in (
            ("no_crow_every_crow_species_under_0.005", self.sounds.no_crow(0.005)),
            ("no_crow_every_crow_species_under_0.02", self.sounds.no_crow()),
            ("no_crow_every_crow_species_under_0.1", self.sounds.no_crow(0.1)),
            ("other_sounds_birdnet_calls_a_crow", self.sounds.crows()),
        ):
            has = np.isfinite(x).all(1)
            out[name] = {region: [int((has & (six == k)).sum()), len(set(r.person[has & (six == k)]))] for k, region in enumerate(SIX)}
        return out

    def _ways(self, label, classes, others, directions):
        """The same recordings read four ways, each through one dial up to all of them."""
        r = self.r
        has = np.isfinite(others).all(1)
        mine = np.where(has, label, -1)
        most = len(classes) - 1
        routes = {f"dials_{k}": (lambda k=k: Through(k)) for k in sorted({1, 2, most})}
        own = lambda x: Contest(x, mine, classes, r.person, Deal(r.person, mine, seed=0), directions).run(routes)  # noqa: E731
        every = lambda shown: Contest(r.heard, label, classes, r.person, Deal(r.person, label, seed=0), 64, shown).run(routes)  # noqa: E731
        found = {
            "no_crow_sounds_models_taught_on_them": own(others),
            "their_crow_calls_models_taught_on_them": own(r.heard),
            "their_quiet_gaps_models_taught_on_them": own(r.gaps),
            "no_crow_sounds_read_by_models_taught_on_every_crow_call": every(others),
            "their_crow_calls_read_by_models_taught_on_every_crow_call": every(np.where(has[:, None], r.heard, np.nan)),
        }
        last = f"dials_{most}"
        out = {"recordings": int((mine >= 0).sum()), "recordists": len(set(r.person[mine >= 0]))}
        for name, contest in found.items():
            out[name] = contest.balanced() | {"all_over_one": contest.gain(last, "dials_1")}
            if name.endswith("taught_on_them") and "interior" in " ".join(classes).lower():
                truth = mine[mine >= 0]
                k = list(classes).index("Interior West")
                out[name]["interior_told_from_the_rest_one_dial_and_all"] = [
                    contest.judge.ranked(contest.chances[n][:, k], truth == k) for n in ("dials_1", last)
                ]

        def gain(contest):
            (a, many_a), (b, many_b) = contest.values(last), contest.values("dials_1")
            return a - b, many_a - many_b

        for calls, sounds in (
            ("their_crow_calls_models_taught_on_them", "no_crow_sounds_models_taught_on_them"),
            ("their_crow_calls_read_by_models_taught_on_every_crow_call", "no_crow_sounds_read_by_models_taught_on_every_crow_call"),
        ):
            (a, many_a), (b, many_b) = gain(found[calls]), gain(found[sounds])
            out[f"gain_in_calls_less_gain_in_no_crow_sounds__{'taught_on_them' if calls.endswith('them') else 'every_crow_call'}"] = interval(a - b, many_a - many_b)
        return out

    def six_regions(self):
        others = self.sounds.no_crow()
        return {f"{d}_directions": self._ways(self.regions.six, SIX, others, d) for d in (32, 64)}

    def three_classes(self):
        others = self.sounds.no_crow()
        return {f"{d}_directions": self._ways(self.regions.three, THREE, others, d) for d in (32, 64)}

    def the_bar_moved(self):
        out = {}
        for bar in (0.005, 0.1):
            others = self.sounds.no_crow(bar)
            out[f"every_crow_species_under_{bar}"] = {
                "six_regions": self._ways(self.regions.six, SIX, others, 32),
                "california_interior_east": self._ways(self.regions.three, THREE, others, 32),
            }
        return out

    def crow_like(self):
        """The other sounds BirdNET does call a crow: these should show everything the three chosen calls show."""
        others = self.sounds.crows()
        return {
            "six_regions": self._ways(self.regions.six, SIX, others, 64),
            "california_interior_east": self._ways(self.regions.three, THREE, others, 64),
        }

    def _heights(self, label, east, cal, mid, bar=NO_CROW, everywhere=False):
        """Where each kind of sound falls on the calls' own line and in the middle region's own direction.

        The line from the East's average to California's and the direction in which the middle region leaves it are
        taken from the crow calls of the training recordists. Held-out recordings then get a place along the line and a
        height in that direction for their calls, their no-crow sounds, the other sounds BirdNET calls a crow and
        their quiet gaps. All four are reported on the recordings that have a no-crow sound.
        """
        r = self.r
        others = self.sounds.no_crow(bar)
        kinds = {
            "crow_calls": r.heard,
            "no_crow_sounds": others,
            "other_sounds_birdnet_calls_a_crow": self.sounds.crows(),
            "quiet_gaps": r.gaps,
        }
        placed = {kind: np.full((len(label), 2), np.nan) for kind in kinds}
        for train, test in Deal(r.person, label, seed=0):
            space = Space().fit(r.heard[train], label[train])
            z, y = space(r.heard[train]), label[train]
            e, c, m = (z[y == k].mean(0) for k in (east, cal, mid))
            line = c - e
            own = (m - e) - ((m - e) @ line / (line @ line)) * line
            own /= np.linalg.norm(own)
            for kind, x in kinds.items():
                held = test & np.isfinite(x).all(1)
                at = space(x[held]) - e
                placed[kind][held] = np.stack([at @ line / (line @ line), at @ own / np.linalg.norm(line)], 1)
        has = (everywhere | np.isfinite(others).all(1)) & (label >= 0)
        out = {"recordings_east_california_middle": [int((has & (label == k)).sum()) for k in (east, cal, mid)]}
        for kind, at in placed.items():
            rows = has & np.isfinite(at).all(1)
            means = ClassMeans(at[rows], r.person[rows], label[rows])
            out[kind] = {
                "recordings": int(rows.sum()),
                "along_east_california_middle": [means.read(lambda t, k=k: t[k, 0]) for k in (east, cal, mid)],
                "height_east_california_middle": [means.read(lambda t, k=k: t[k, 1]) for k in (east, cal, mid)],
                "california_less_east_along": means.read(lambda t: t[cal, 0] - t[east, 0]),
                "middle_less_the_two_ends_height": means.read(lambda t: t[mid, 1] - (t[east, 1] + t[cal, 1]) / 2),
            }
        return out

    def heights(self):
        return {
            "interior_west": self._heights(self.regions.three, E3, C3, I3),
            "northwest_coast": self._heights(self.regions.four, E4, C4, P4),
            "interior_west_bar_at_0.1": self._heights(self.regions.three, E3, C3, I3, 0.1),
            "northwest_coast_bar_at_0.1": self._heights(self.regions.four, E4, C4, P4, 0.1),
        }

    def heights_on_every_recording(self):
        """The same, on every recording and not only those with a no-crow sound: the calls, the other crow calls and the quiet gaps."""
        out = {}
        for name, label, ends in (("interior_west", self.regions.three, (E3, C3, I3)), ("northwest_coast", self.regions.four, (E4, C4, P4))):
            found = self._heights(label, *ends, everywhere=True)
            out[name] = {kind: found[kind] for kind in ("crow_calls", "other_sounds_birdnet_calls_a_crow", "quiet_gaps")}
        return out

    def own_distances(self):
        """The distances again, each kind of sound in its own space, on the recordings that have a no-crow sound."""
        r, out = self.r, {}
        for bar in (NO_CROW, 0.1):
            others = self.sounds.no_crow(bar)
            has = np.isfinite(others).all(1)
            found = {}
            for name, x in (("no_crow_sounds", others), ("their_crow_calls", r.heard), ("their_quiet_gaps", r.gaps)):
                found[name] = {}
                for region, label, (east, cal, mid) in (("interior_west", self.regions.three, (E3, C3, I3)), ("northwest_coast", self.regions.four, (E4, C4, P4))):
                    mine = np.where(has, label, -1)
                    kept = mine >= 0
                    z = Space(32).fit(x[kept], mine[kept])(x[kept])
                    found[name][region] = Apart(Units(z, r.person[kept], mine[kept])).where(east, cal, mid)
            out[f"every_crow_species_under_{bar}"] = found
        return out


if __name__ == "__main__":
    STEPS = ("what_there_is", "six_regions", "three_classes", "the_bar_moved", "crow_like", "heights", "heights_on_every_recording", "own_distances")
    Reported("0623 audit: sounds that are no crow", HERE / "others.json").run(Attack(), sys.argv[1:] or STEPS)
