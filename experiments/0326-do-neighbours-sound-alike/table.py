"""One row per recording: who, where, when, conditions, and every view of its calls."""

import hashlib
import warnings
from collections import defaultdict

import numpy as np
from calls import NAMES
from catalogue import OUT, Catalogue, kilometres
from measure import EMBEDDED, MEASURED, extracted, stored
from scipy.fft import irfft, rfft
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold

warnings.filterwarnings("ignore", "All-NaN slice|Mean of empty slice", RuntimeWarning)

NEAR_KM = 5
SAME_PLACE_KM = 2
APART_DAYS = 2
MAX_NODES = 6
COPY = 0.9
RIDGE = 300.0
QUARTERS = {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 3}


def block_of(lat, lng):
    return f"{int(np.floor(lat / 2))}:{int(np.floor(lng / 2.5))}"


def half_of(block):
    digest = hashlib.sha256(f"0326|{block}".encode()).hexdigest()
    return "development" if int(digest[:8], 16) / 2**32 < 0.35 else "held-out"


class Copies:
    """Recordings whose loudness traces match somewhere, whatever was posted."""

    SHORTEST = 500
    RATE = 2

    @classmethod
    def match(cls, a, b):
        a, b = (np.asarray(v, dtype="f8")[:: cls.RATE] for v in sorted((a, b), key=len))
        need = min(len(a), cls.SHORTEST)
        a = a[: max(need, min(len(a), 1500))]
        if len(a) < 100:
            return 0.0
        a = (a - a.mean()) / (a.std() + 1e-9)
        size = len(a) + len(b)
        cross = irfft(np.conj(rfft(a, size)) * rfft(b, size), size)[: len(b) - len(a) + 1]
        total = np.r_[0, np.cumsum(b)]
        square = np.r_[0, np.cumsum(b**2)]
        n = len(a)
        mean = (total[n:] - total[:-n]) / n
        spread = np.sqrt(np.maximum((square[n:] - square[:-n]) / n - mean**2, 1e-6))
        return float(np.max(cross / (n * spread)))


class Table:
    """Recordings of one half, with copies and wanderers removed."""

    def __init__(self, half, fewest_calls=1):
        self.counts = {}
        cut, done = extracted(), stored(MEASURED)
        done = {i: m for i, m in done.items() if len(m["measures"]) >= fewest_calls}
        rows = [r for r in Catalogue().recordings if r.id in done and r.archive in "AB"]
        self.counts["measured"] = len(rows)
        rows = self._at_home(rows, half)
        self.counts["in this half"] = len(rows)
        rows = self._without_copies(rows, cut)
        self.counts["without copies"] = len(rows)
        self.rows = rows
        self.items = [done[r.id] for r in rows]
        self.archive = np.array([r.archive for r in rows])
        self.person = np.array([r.person for r in rows])
        self.format = np.array([r.format for r in rows])
        self.lat = np.array([r.lat for r in rows])
        self.lng = np.array([r.lng for r in rows])
        self.day = np.array([r.day.toordinal() for r in rows])
        self.quarter = np.array([QUARTERS[r.day.month] for r in rows])
        self.block = np.array([self.home[r.person] for r in rows])
        self.conditions = self._conditions(cut)

    def _at_home(self, rows, half):
        tally = defaultdict(lambda: defaultdict(int))
        for r in rows:
            tally[r.person][block_of(r.lat, r.lng)] += 1
        self.home = {p: max(sorted(t), key=t.get) for p, t in tally.items()}
        return [
            r
            for r in rows
            if half_of(self.home[r.person]) == half
            and half_of(block_of(r.lat, r.lng)) == half
        ]

    def _without_copies(self, rows, cut):
        seen, kept = set(), []
        for r in rows:
            if cut[r.id]["sha"] not in seen:
                seen.add(cut[r.id]["sha"])
                kept.append(r)
        lat, lng = (np.array([getattr(r, k) for r in kept]) for k in ("lat", "lng"))
        day = np.array([r.day.toordinal() for r in kept])
        dead = set()
        for i, r in enumerate(kept):
            away = kilometres(lat[i], lng[i], lat[i + 1 :], lng[i + 1 :])
            apart = np.abs(day[i + 1 :] - day[i])
            close = (away < NEAR_KM) | ((away < 50) & (apart <= APART_DAYS))
            for j in np.flatnonzero(close) + i + 1:
                if kept[j].person == r.person or j in dead or i in dead:
                    continue
                if Copies.match(cut[r.id]["trace"], cut[kept[j].id]["trace"]) > COPY:
                    dead.add(int(j))
        self.counts["copies under another name"] = len(dead)
        return [r for i, r in enumerate(kept) if i not in dead]

    def _conditions(self, cut):
        season = 2 * np.pi * np.array([r.season for r in self.rows]) / 365.25
        hour = np.array([np.nan if r.hour is None else r.hour for r in self.rows])
        known = ~np.isnan(hour)
        angle = 2 * np.pi * np.where(known, hour, 12) / 24
        noise = [np.percentile(cut[r.id]["trace"], 20) for r in self.rows]
        bed = np.stack([m["bed"] for m in self.items])
        bed = np.where(np.isnan(bed), np.nanmean(bed, 0), bed)
        level = bed.mean(1, keepdims=True)
        columns = [
            bed - level,
            np.array(noise)[:, None],
            np.array([m["snr"] for m in self.items])[:, None],
            np.stack([f(k * season) for k in (1, 2) for f in (np.sin, np.cos)], 1),
            np.stack([known, known * np.sin(angle), known * np.cos(angle)], 1),
            np.stack([self.format == f for f in ("mp3", "m4a", "wav")], 1),
        ]
        x = np.hstack(columns).astype(float)
        squares = x[:, : bed.shape[1] + 2] ** 2
        return np.hstack([x, squares])

    def measures(self):
        return np.stack([np.nanmedian(m["measures"], 0) for m in self.items])

    def borrowed(self, n):
        blank = np.full(len(NAMES), np.nan)
        return np.stack(
            [
                np.nanmedian(m["twins"][n]["measures"], 0)
                if len(m["twins"]) > n
                else blank
                for m in self.items
            ]
        )

    def crow_scores(self):
        heard = stored(EMBEDDED)
        return np.array([heard.get(r.id, {}).get("crow", np.nan) for r in self.rows])

    def vectors(self, key):
        heard, blank = stored(EMBEDDED), np.full(1024, np.nan)
        rows = [heard.get(r.id, {}).get(key) for r in self.rows]
        return np.stack([blank if v is None else v for v in rows])

    def standardise(self, values):
        """Common scale within each archive, with outliers held at three."""
        out = np.full(values.shape, np.nan)
        for archive in np.unique(self.archive):
            mine = self.archive == archive
            part = values[mine]
            centre, scale = np.nanmean(part, 0), np.nanstd(part, 0) + 1e-9
            out[mine] = np.clip((part - centre) / scale, -3, 3)
        return out

    def without_conditions(self, values, extra=None, alpha=RIDGE):
        """What other people's recordings cannot predict from conditions alone."""
        x = self.conditions if extra is None else np.hstack([self.conditions, extra])
        out = np.full(values.shape, np.nan)
        for archive in np.unique(self.archive):
            mine = np.flatnonzero(self.archive == archive)
            z = (x[mine] - x[mine].mean(0)) / (x[mine].std(0) + 1e-9)
            for k in range(values.shape[1]):
                have = ~np.isnan(values[mine, k])
                a, y = z[have], values[mine[have], k]
                groups = self.person[mine[have]]
                for train, test in GroupKFold(10).split(a, y, groups):
                    model = Ridge(alpha=alpha).fit(a[train], y[train])
                    out[mine[have][test], k] = y[test] - model.predict(a[test])
        return out


class Nodes:
    """One person at one place in one quarter of the year."""

    def __init__(self, table, seed=326):
        self.table = table
        members = []
        for person in np.unique(table.person):
            mine = np.flatnonzero(table.person == person)
            found = []
            for archive in "AB":
                for quarter in range(4):
                    pick = (table.quarter[mine] == quarter) & (table.archive[mine] == archive)
                    found += self._places(table, list(mine[pick]))
            rng = np.random.default_rng([seed, int(person, 16) % 2**32])
            members += [found[i] for i in rng.permutation(len(found))[:MAX_NODES]]
        self.members = members
        first = np.array([m[0] for m in members])
        self.person = table.person[first]
        self.archive = table.archive[first]
        self.quarter = table.quarter[first]
        self.block = table.block[first]
        self.lat = np.array([table.lat[m].mean() for m in members])
        self.lng = np.array([table.lng[m].mean() for m in members])
        self.format = np.array([self._commonest(table.format[m]) for m in members])
        self.days = [table.day[m] for m in members]

    @staticmethod
    def _places(table, left):
        found = []
        while left:
            away = kilometres(
                table.lat[left[0]], table.lng[left[0]], table.lat[left], table.lng[left]
            )
            here = [i for i, d in zip(left, away) if d <= SAME_PLACE_KM]
            found.append(here)
            left = [i for i in left if i not in here]
        return found

    @staticmethod
    def _commonest(values):
        names, counts = np.unique(values, return_counts=True)
        return names[counts.argmax()]

    def __len__(self):
        return len(self.members)

    def average(self, values):
        with np.errstate(all="ignore"):
            out = np.stack([np.nanmean(values[m], 0) for m in self.members])
        scaled = np.zeros(out.shape)
        for archive in np.unique(self.archive):
            mine = self.archive == archive
            part = out[mine]
            scaled[mine] = (part - np.nanmean(part, 0)) / (np.nanstd(part, 0) + 1e-9)
        return np.nan_to_num(scaled)

    def together(self, a, b):
        """Whether any two recordings of these nodes were made within two days."""
        return bool(
            (np.abs(self.days[a][:, None] - self.days[b][None]) <= APART_DAYS).any()
        )
