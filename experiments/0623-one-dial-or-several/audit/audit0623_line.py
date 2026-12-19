"""Attacks 2 and 3: is the interior West off the line from the East to California, and the Northwest coast further off?

The author's `Distances` once, to see results.json is what the code gives. Then my own estimators, a planted blend
that must come out on the line, the space fitted on recordists the distances never use, other spaces, recordings near
the region lines dropped, each archive alone, halves made of map blocks, each part of the interior by itself, and
whether a bend in one dial would look the same.
"""

import sys

import numpy as np
from audit0623_common import FOUR, HERE, STUDY, THREE, Deal, Front, Ground, Regions, Reported, Rows
from audit0623_dials import Contest, Through
from audit0623_where import Apart, Halved, Space, Units, interval, off_the_plane, place  # noqa: F401
from sklearn.linear_model import LinearRegression

C3, I3, E3 = 0, 1, 2
C4, I4, P4, E4 = 0, 1, 2, 3
PLANTED = 20
AREAS = ("Canada", "north of 42", "36 to 42, west of 109", "36 to 42, east of 109", "south of 36")


class Line:
    def __init__(self):
        self.r = r = Rows()
        self.regions = Regions(r.lat, r.lng)
        self.three, self.four = self.regions.three, self.regions.four
        self.z3 = Space().fit(r.heard, self.three)(r.heard)
        self.z4 = Space().fit(r.heard, self.four)(r.heard)

    def _interior(self, x=None, label=None, person=None, space=None, votes="recordists", draws=400):
        """Where the interior West sits, by `Apart`, in a space fitted on the rows given unless one is handed in."""
        x = self.r.heard if x is None else x
        label = self.three if label is None else label
        person = self.r.person if person is None else person
        z = (space or Space().fit(x, label))(x)
        return Apart(Units(z, person, label), votes, draws).where(E3, C3, I3)

    def _coast(self, x=None, label=None, person=None, space=None, votes="recordists", draws=400):
        x = self.r.heard if x is None else x
        label = self.four if label is None else label
        person = self.r.person if person is None else person
        z = (space or Space().fit(x, label))(x)
        return Apart(Units(z, person, label), votes, draws).where(E4, C4, P4)

    def _both(self, **how):
        return {"interior_west": self._interior(**how), "northwest_coast": self._coast(**how)}

    def authors_code(self):
        sys.path.insert(0, str(STUDY))
        from dials import Between, Distances

        r, out = self.r, {}
        for name, rows in (("calls", r.heard), ("quiet_gaps", r.gaps)):
            out[name] = {
                "interior_west": Between(Distances(rows, r.person, self.three, THREE), "East", "California", "Interior West").report(),
                "northwest_coast": Between(Distances(rows, r.person, self.four, FOUR), "East", "California", "Pacific Northwest").report(),
            }
        return out

    def mine(self):
        r = self.r
        both = (len(set(r.person[self.three == a]) & set(r.person[self.three == b])) for a, b in ((C3, I3), (I3, E3), (C3, E3)))
        halved3 = Halved(self.z3, r.person, self.three, np.zeros(len(r.person), int))
        halved4 = Halved(self.z4, r.person, self.four, np.zeros(len(r.person), int))
        return {
            "noise_taken_off_by_formula_a_recordist_one_vote": self._both(),
            "the_same_a_recording_one_vote": self._both(votes="recordings"),
            "my_halves_of_recordists_as_the_author_does": {
                "interior_west": halved3.where(halved3.by_recordist(), E3, C3, I3),
                "northwest_coast": halved4.where(halved4.by_recordist(), E4, C4, P4),
            },
            "recordists_in_two_of_the_three_classes_cal_int__int_east__cal_east": list(both),
        }

    def space_fitted_elsewhere(self):
        """The space (directions, scale, rounding) from half the recordists; the distances from the other half."""
        r, found = self.r, {"interior_west": [], "northwest_coast": []}
        for seed in range(3):
            half = Deal(r.person, self.four, parts=2, seed=seed).of
            for k in (0, 1):
                fit, use = half == k, half != k
                for name, label, where in (("interior_west", self.three, self._interior), ("northwest_coast", self.four, self._coast)):
                    space = Space().fit(r.heard[fit], label[fit])
                    found[name].append(where(x=r.heard[use], label=label[use], person=r.person[use], space=space, draws=200))
        return {
            name: {
                "along_mean_low_high": [np.mean([f["along"][0] for f in rows]), min(f["along"][0] for f in rows), max(f["along"][0] for f in rows)],
                "off_squared_mean_low_high": [np.mean([f["off_squared"][0] for f in rows]), min(f["off_squared"][0] for f in rows), max(f["off_squared"][0] for f in rows)],
                "lowest_end_of_any_interval_for_off_squared": min(f["off_squared"][1] for f in rows),
            }
            for name, rows in found.items()
        }

    def planted_blend(self):
        """A made-up middle that is a blend by construction: recordists taken from California and the East, 41 to 59.

        The real interior is left out. Both estimators must put the made-up middle on the line.
        """
        sys.path.insert(0, str(STUDY))
        from dials import Between, Distances

        r = self.r
        people, who = np.unique(r.person, return_inverse=True)
        tally = np.zeros((len(people), 3))
        kept = self.three >= 0
        np.add.at(tally, (who[kept], self.three[kept]), 1)
        home = np.where(tally.sum(1) > 0, tally.argmax(1), -1)
        size = int((home == I3).sum())
        theirs, mine = [], []
        for seed in range(PLANTED):
            rng = np.random.default_rng(seed)
            taken = np.concatenate(
                [rng.choice(np.flatnonzero(home == c), n, replace=False) for c, n in ((C3, round(0.41 * size)), (E3, size - round(0.41 * size)))]
            )
            label = np.where(self.three == I3, -1, self.three)
            label = np.where(np.isin(who, taken) & (label >= 0), I3, label)
            theirs.append(Between(Distances(r.heard, r.person, label, THREE), "East", "California", "Interior West").report())
            mine.append(self._interior(label=label, draws=200))

        def read(found, along, off):
            return {
                "along_mean": np.mean([f[along][0] for f in found]),
                "off_squared_mean": np.mean([f[off][0] for f in found]),
                "off_squared_low_high": [min(f[off][0] for f in found), max(f[off][0] for f in found)],
                "intervals_wholly_above_zero": int(sum(f[off][1] > 0 for f in found)),
                "intervals_wholly_below_zero": int(sum(f[off][2] < 0 for f in found)),
                "of": len(found),
            }

        return {"the_authors_estimator": read(theirs, "along_the_line", "off_the_line_squared"), "mine": read(mine, "along", "off_squared")}

    def other_spaces(self):
        out = {}
        for directions in (8, 16, 32, 64, 128, 256):
            out[f"{directions}_directions_made_round"] = self._spaced(Space(directions))
        out["64_directions_standardised_not_made_round"] = self._spaced(Space(64, made_round=False))
        out["64_directions_ridge_0.1"] = self._spaced(Space(64, ridge=0.1))
        out["all_1024_numbers_as_they_are"] = self._spaced(Space(0, made_round=False, scaled=False), draws=100)
        return out

    def _spaced(self, space, draws=300):
        r = self.r
        return {
            "interior_west": self._interior(space=space.fit(r.heard, self.three), draws=draws),
            "northwest_coast": self._coast(space=space.fit(r.heard, self.four), draws=draws),
        }

    def _far_from_lines(self, label, margin, coast_margin=1.0):
        """Rows whose class would be the same moved `margin` degrees any way; California, a thin strip, gets a smaller margin."""
        r, same = self.r, np.ones(len(label), bool)
        pooled = "three" if label is self.three else "four"
        for by_lat, by_lng in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for m, mine in ((margin, label != 0), (coast_margin, label == 0)):
                moved = getattr(Regions(r.lat + by_lat * m, r.lng + by_lng * m), pooled)
                same &= ~mine | (moved == label)
        return np.where(same, label, -1)

    def near_the_lines(self):
        out = {}
        for margin in (1.0, 2.0, 4.0):
            three, four = self._far_from_lines(self.three, margin), self._far_from_lines(self.four, margin)
            out[f"interior_and_east_{margin:g}_degrees_from_any_line_california_1"] = {
                "recordings_cal_int_east": [int((three == c).sum()) for c in range(3)],
                "interior_longitudes": [float(self.r.lng[three == I3].min()), float(self.r.lng[three == I3].max())],
                "interior_west": self._interior(label=three),
                "coast_recordings": int((four == P4).sum()),
                "northwest_coast": self._coast(label=four),
            }
        return out

    def each_archive(self):
        r, out = self.r, {}
        for archive in ("A", "B"):
            mine = r.archive == archive
            three, four = np.where(mine, self.three, -1), np.where(mine, self.four, -1)
            out[f"archive_{archive}_alone"] = {
                "recordings_cal_int_coast_east": [int((four == c).sum()) for c in range(4)],
                "interior_west": self._interior(label=three),
                "northwest_coast": self._coast(label=four),
            }
        return out

    def map_halves(self):
        """Halves made of whole map blocks: what is off the line in one set of places must be off it the same way in the other."""
        r, out = self.r, {}
        for high, wide in ((2.0, 2.5), (5.0, 5.0)):
            block = np.floor(r.lat / high).astype(int) * 1000 + np.floor(r.lng / wide).astype(int)
            three, four = Halved(self.z3, r.person, self.three, block), Halved(self.z4, r.person, self.four, block)
            out[f"blocks_{high:g}_by_{wide:g}"] = {
                "blocks_with_interior_recordings": len(set(block[self.three == I3])),
                "blocks_with_coast_recordings": len(set(block[self.four == P4])),
                "interior_west": three.where(three.by_piece(), E3, C3, I3),
                "northwest_coast": four.where(four.by_piece(), E4, C4, P4),
            }
        return out

    def _areas(self):
        r = self.r
        inside = self.three == I3
        code = np.select(
            [r.lat >= 49, r.lat >= 42, (r.lat >= 36) & (r.lng < -109), r.lat >= 36],
            [0, 1, 2, 3],
            4,
        )
        return np.where(inside, code, -1)

    def parts_of_the_interior(self):
        """Each part of the interior West by itself as the middle, then each part against the rest: is it off the line the same way everywhere?"""
        r, area, out = self.r, self._areas(), {}
        space = Space().fit(r.heard, self.three)
        piece = np.where(area >= 0, area, 10 + self.three)
        halved = Halved(self.z3, r.person, self.three, piece)
        for k, name in enumerate(AREAS):
            alone = np.where((self.three == I3) & (area != k), -1, self.three)
            out[name] = {
                "recordings": int((area == k).sum()),
                "recordists": len(set(r.person[area == k])),
                "by_itself": self._interior(label=alone, space=space),
                "against_the_rest_of_the_interior": halved.where(halved.by_recordist_but(I3, [k]), E3, C3, I3),
            }
        return out

    def the_plane(self):
        """Is the interior's own part a lean towards the Northwest coast? Its distance off the flat through the East, California and the coast."""
        apart = Apart(Units(self.z4, self.r.person, self.four))

        def share(squared, middle, others):
            return off_the_plane(squared, E4, others, middle) / squared[E4, C4]

        out = {}
        for name, middle, others in (("interior_west", I4, [C4, P4]), ("northwest_coast", P4, [C4, I4])):
            out[name] = {
                "off_the_line_squared": apart.read(lambda a: place(a, E4, C4, middle)[1]),
                "off_the_flat_through_the_other_three_squared": apart.read(lambda a: share(a, middle, others)),
            }
        return out

    def the_flat_through_every_other_region(self):
        """Is the interior a blend of anything else on the map? Its distance off the flat through all five other regions, and through California and the three eastern ones."""
        r, six = self.r, self.regions.six
        apart = Apart(Units(Space().fit(r.heard, six)(r.heard), r.person, six))
        cal, mid, coast, midwest, south, northeast = range(6)

        def line(a):
            east = (a[cal, midwest] + a[cal, south] + a[cal, northeast]) / 3
            return east

        out = {}
        for name, middle, others in (
            ("interior_west_off_california_and_the_three_eastern_regions", mid, [cal, midwest, south]),
            ("interior_west_off_all_five_other_regions", mid, [cal, coast, midwest, south]),
            ("northwest_coast_off_all_five_other_regions", coast, [cal, mid, midwest, south]),
            ("california_off_all_five_other_regions", cal, [mid, coast, midwest, south]),
        ):
            out[name] = apart.read(lambda a: off_the_plane(a, northeast, others, middle) / line(a))
        for name, end in (("midwest", midwest), ("south", south), ("northeast", northeast)):
            out[f"interior_west_off_the_line_from_the_{name}_to_california"] = apart.read(lambda a: place(a, end, cal, mid)[1])
        return out

    def shares_by_dial(self):
        """Share of the squared distance between regions along each dial, from my distances: six regions, and the East as one."""
        r, out = self.r, {}

        def shares(apart):
            centre = np.eye(len(apart)) - 1 / len(apart)
            size = np.sort(np.linalg.eigvalsh(-0.5 * centre @ apart @ centre))[::-1][: len(apart) - 1]
            return [float(v) for v in size / size.sum()]

        six = self.regions.six
        out["six_regions_each_counting_once"] = shares(Apart(Units(Space().fit(r.heard, six)(r.heard), r.person, six)).squared())
        out["california_interior_coast_and_one_east"] = shares(Apart(Units(self.z4, r.person, self.four)).squared())
        coast = np.where((self.four == P4) & (r.lat < 46), -1, self.four)
        out["the_same_with_the_coast_north_of_46_only"] = shares(Apart(Units(Space().fit(r.heard, coast)(r.heard), r.person, coast)).squared())
        return out

    def parts_of_the_coast(self):
        """The Northwest coast by latitude: is it one thing from Oregon to Alaska?"""
        r, out = self.r, {}
        space = Space().fit(r.heard, self.four)
        coast = self.four == P4
        for name, inside in (
            ("Oregon, 42 to 46", coast & (r.lat < 46)),
            ("Washington, 46 to 49", coast & (r.lat >= 46) & (r.lat < 49)),
            ("British Columbia and Alaska, 49 and north", coast & (r.lat >= 49)),
        ):
            alone = np.where(coast & ~inside, -1, self.four)
            out[name] = {"recordings": int(inside.sum()), "recordists": len(set(r.person[inside]))} | self._coast(label=alone, space=space)
        return out

    def blend_or_mix(self):
        """Along the one dial, is the interior a shifted crowd or a mix of western and eastern recordings?

        A chance is a squashed score, so chances pile up at the two ends whatever the crowd is. Here the place along
        the line itself, held out, for every recording. A mix of California's and the East's recordings would spread
        as wide as the two ends are apart; a crowd that is in between would spread as wide as either end does.
        """
        r = self.r
        along = np.full(len(r.person), np.nan)
        for train, test in Deal(r.person, self.three, seed=0):
            space = Space().fit(r.heard[train], self.three[train])
            z, y = space(r.heard[train]), self.three[train]
            east, cal = z[y == E3].mean(0), z[y == C3].mean(0)
            along[test] = (space(r.heard[test]) - east) @ (cal - east) / ((cal - east) @ (cal - east))
        e, c, m = (along[self.three == k] for k in (E3, C3, I3))
        share = (m.mean() - e.mean()) / (c.mean() - e.mean())
        rng = np.random.default_rng(9)
        mixed = np.concatenate([rng.choice(c, int(round(share * 20000))), rng.choice(e, int(round((1 - share) * 20000)))])
        as_east, as_california = e - e.mean() + m.mean(), c - c.mean() + m.mean()

        def middle(values):
            return float(((values >= 0.2) & (values < 0.8)).mean())

        def ends(values):
            return [float((values < 0.2).mean()), float((values >= 0.8).mean())]

        return {
            "mean_along_east_california_interior": [float(v.mean()) for v in (e, c, m)],
            "spread_along_east_california_interior": [float(v.std()) for v in (e, c, m)],
            "spread_a_mix_of_the_two_ends_would_have": float(mixed.std()),
            "interior_share_between_0.2_and_0.8": middle(m),
            "a_mix_would_have": middle(mixed),
            "the_easts_crowd_moved_to_the_interiors_mean_would_have": middle(as_east),
            "californias_crowd_moved_there_would_have": middle(as_california),
            "interior_share_below_0.2_and_above_0.8": ends(m),
            "a_mix_below_and_above": ends(mixed),
            "the_easts_crowd_moved_below_and_above": ends(as_east),
            "californias_crowd_moved_below_and_above": ends(as_california),
        }

    def by_season_and_calls(self):
        """A different mix of seasons, or of how many calls were averaged, in the interior could look like a feature of its own. Each slice alone."""
        r, out = self.r, {}
        calls = np.isfinite(r.span_frames).sum(1)
        slices = {
            "winter_dec_to_feb": np.isin(r.month, (12, 1, 2)),
            "spring_mar_to_may": np.isin(r.month, (3, 4, 5)),
            "summer_jun_to_aug": np.isin(r.month, (6, 7, 8)),
            "autumn_sep_to_nov": np.isin(r.month, (9, 10, 11)),
            "three_calls_averaged": calls == 3,
            "one_or_two_calls": calls < 3,
        }
        for name, mine in slices.items():
            three, four = np.where(mine, self.three, -1), np.where(mine, self.four, -1)
            out[name] = {
                "recordings_cal_int_coast_east": [int((four == c).sum()) for c in range(4)],
                "interior_west": self._interior(label=three, draws=300),
                "northwest_coast": self._coast(label=four, draws=300),
            }
        share = {name: [float(mine[self.four == c].mean()) for c in range(4)] for name, mine in slices.items()}
        return out | {"share_of_each_class_in_the_slice_cal_int_coast_east": share}

    def second_dial(self):
        """California, the interior West and the East through one dial and two, however the held-out rows are chosen."""
        r, out = self.r, {}

        def score(folds, label=None):
            label = self.three if label is None else label
            found = Contest(r.heard, label, THREE, r.person, folds).run({"dials_1": lambda: Through(1), "dials_2": lambda: Through(2)})
            truth = label[found.scored]
            return found.balanced() | {
                "two_over_one": found.gain("dials_2", "dials_1"),
                "interior_told_from_the_other_two": [found.judge.ranked(found.chances[n][:, I3], truth == I3) for n in ("dials_1", "dials_2")],
                "share_right_by_class_one_dial": found.by_class("dials_1"),
                "share_right_by_class_two_dials": found.by_class("dials_2"),
            }

        runs = [score(Deal(r.person, self.three, seed=seed)) for seed in range(6)]
        out["my_folds_first_dealing"] = runs[0]
        out["across_six_dealings_two_over_one_mean_low_high"] = [
            np.mean([f["two_over_one"][0] for f in runs]), min(f["two_over_one"][0] for f in runs), max(f["two_over_one"][0] for f in runs)
        ]
        for high, wide in ((2.0, 2.5), (5.0, 5.0)):
            runs = [score(Ground.blocks(r.lat, r.lng, r.person, self.three, high, wide, seed=seed)) for seed in range(6)]
            out[f"map_blocks_{high:g}_by_{wide:g}_held_out_whole"] = runs[0] | {
                "across_six_dealings_of_blocks_mean_low_high": {
                    key: [np.mean([f[key][0] for f in runs]), min(f[key][0] for f in runs), max(f[key][0] for f in runs)]
                    for key in ("dials_1", "dials_2", "two_over_one")
                },
                "dealings_with_the_interval_clear_of_zero": int(sum(f["two_over_one"][1] > 0 for f in runs)),
                "interior_told_from_the_other_two_mean": [float(np.mean([f["interior_told_from_the_other_two"][k] for f in runs])) for k in (0, 1)],
            }
        out["states_held_out_whole_one_at_a_time"] = score(Ground.each(np.where(r.state == "", "none", r.state), r.person, self.three))
        for archive in ("A", "B"):
            label = np.where(r.archive == archive, self.three, -1)
            out[f"archive_{archive}_alone"] = score(Deal(r.person, label, seed=0), label)
        far = self._far_from_lines(self.three, 2.0)
        out["2_degrees_from_any_line"] = score(Deal(r.person, far, seed=0), far)
        return out

    def a_bend(self):
        """Would one dial that bends look like a second dial?

        In each fold: the line from the East's average to California's, and the direction in which the interior's
        average leaves it, from the training rows. Held-out rows get a place along the line and a height in the
        interior's direction. If recordings of the East and California that happen to fall mid-way along the line
        rise in that direction too, the interior's own part is a bend of the one dial and not a feature of its own.
        """
        r = self.r
        along, height = np.full(len(r.person), np.nan), np.full(len(r.person), np.nan)
        for train, test in Deal(r.person, self.three, seed=0):
            space = Space().fit(r.heard[train], self.three[train])
            z, y = space(r.heard[train]), self.three[train]
            east, cal, mid = (z[y == c].mean(0) for c in (E3, C3, I3))
            line = cal - east
            own = (mid - east) - ((mid - east) @ line / (line @ line)) * line
            own /= np.linalg.norm(own)
            held = space(r.heard[test]) - east
            along[test] = held @ line / (line @ line)
            height[test] = held @ own / np.linalg.norm(line)
        kept = self.three >= 0
        edges = [-np.inf, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0, np.inf]
        table = {}
        for low, high in zip(edges, edges[1:]):
            inside = kept & (along >= low) & (along < high)
            table[f"along_{low:g}_to_{high:g}"] = {
                name: [int((inside & (self.three == c)).sum()), float(height[inside & (self.three == c)].mean()) if (inside & (self.three == c)).sum() >= 15 else None]
                for name, c in (("east", E3), ("california", C3), ("interior", I3))
            }
        ends, mid = kept & (self.three != I3), self.three == I3
        people, who = np.unique(r.person, return_inverse=True)
        rng, shares = np.random.default_rng(5), []

        def explained(times):
            w = times[who]
            curve = np.polyfit(along[ends], height[ends], 2, w=np.sqrt(w[ends]))
            return np.average(np.polyval(curve, along[mid]), weights=w[mid]) / np.average(height[mid], weights=w[mid])

        value = explained(np.ones(len(people)))
        for _ in range(300):
            shares.append(explained(rng.multinomial(len(people), np.full(len(people), 1 / len(people))).astype(float) + 1e-9))
        return {
            "mean_height_east_california_interior": [float(height[self.three == c].mean()) for c in (E3, C3, I3)],
            "rows_and_mean_height_by_place_along_the_line": table,
            "share_of_the_interiors_height_a_bend_fitted_on_the_two_ends_explains": interval(value, shares),
        }

    def other_views(self):
        """The same distances in the seven measures, in the quiet gaps, and in the calls less what conditions and gaps predict."""
        r, out = self.r, {}
        have = np.isfinite(r.measures).all(1)
        seven = Space(0)
        out["seven_measures"] = {
            "recordings": int(have.sum()),
            "interior_west": self._interior(x=r.measures[have], label=self.three[have], person=r.person[have], space=seven.fit(r.measures[have], self.three[have])),
            "northwest_coast": self._coast(x=r.measures[have], label=self.four[have], person=r.person[have], space=seven.fit(r.measures[have], self.four[have])),
        }
        out["quiet_gaps"] = self._both(x=r.gaps)
        calls = Front(64).fit(r.heard)(r.heard)
        known = np.hstack([r.conditions, Front(32).fit(r.gaps)(r.gaps)])
        left = calls - LinearRegression().fit(known, calls).predict(known)
        out["calls_less_what_conditions_and_gaps_predict"] = {
            "interior_west": self._interior(x=left, label=self.three, space=Space(0).fit(left, self.three)),
            "northwest_coast": self._coast(x=left, label=self.four, space=Space(0).fit(left, self.four)),
        }
        return out


if __name__ == "__main__":
    STEPS = (
        "authors_code", "mine", "space_fitted_elsewhere", "planted_blend", "other_spaces", "near_the_lines", "each_archive",
        "map_halves", "parts_of_the_interior", "the_plane", "the_flat_through_every_other_region", "shares_by_dial", "parts_of_the_coast",
        "blend_or_mix", "by_season_and_calls", "second_dial", "a_bend", "other_views",
    )
    Reported("0623 audit: on the line or off it", HERE / "line.json").run(Line(), sys.argv[1:] or STEPS)
