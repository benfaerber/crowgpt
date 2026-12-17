"""An independent rebuild of 0326: cached measurements in, near-minus-far out.

Shares no code with the experiment. Only the cached measurement files, the
database and the block-to-half hash are common to both.
"""

import datetime
import glob
import hashlib
import json
import pickle
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
DATA = ROOT / "data"
CACHE = DATA / "experiments" / FOLDER.name
MEASURES = ["duration", "peak_position", "pitch", "pitch_rise", "pitch_fall", "harmonic_contrast", "onset_spacing"]
CORVIDS = {"Fish Crow", "Common Raven", "Chihuahuan Raven", "Rook", "Carrion Crow", "Hooded Crow",
           "Tamaulipas Crow", "Sinaloa Crow", "Eurasian Jackdaw", "Northwestern Crow"}


def km(lat, lng, lats, lngs):
    a, b = np.radians(lat), np.radians(lats)
    dl = np.radians(np.asarray(lngs) - lng)
    c = np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(dl)
    return 6371.0 * np.arccos(np.clip(c, -1, 1))


def cached(kind):
    out = {}
    for path in sorted(glob.glob(str(CACHE / kind / "*.pkl"))):
        for row in pickle.loads(Path(path).read_bytes()):
            if not row["refused"]:
                out[row["id"]] = row
    return out


def flat(name):
    name = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    return "" if name in ("unknown", "anonymous", "anon") else name


class People:
    def __init__(self):
        self.up = {}

    def root(self, x):
        while self.up.setdefault(x, x) != x:
            x = self.up[x]
        return x

    def same(self, x, y):
        self.up[self.root(x)] = self.root(y)


class Recordings:
    """Everything known about each measured recording, with people merged."""

    def __init__(self, strict=False):
        settings = json.loads((CACHE / "archives.json").read_text())
        self.letters = settings["letters"]
        self.details = {}
        for line in (DATA / settings["details"]).open():
            row = json.loads(line)
            self.details[str(row["id"])] = row
        self.rows = self._read()
        self._merge(strict)

    def _read(self):
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        marks = ",".join("?" * len(self.letters))
        query = f"""select id, source, source_ref, file_path, lat, lng, date, raw, recordist, recordist_id,
                    call_type, content_sha256 from recordings where slug='american-crow' and downloaded=1
                    and source in ({marks})"""
        out = []
        for rid, source, ref, path, lat, lng, date, raw, who, whoid, kind, sha in db.execute(query, list(self.letters)):
            letter, hour = self.letters[source], None
            names = [flat(who)]
            if letter == "C":
                continue
            if letter == "B":
                d = self.details.get(ref.split("/")[0])
                if d is None or d.get("obscured") or d.get("geoprivacy"):
                    continue
                if d.get("positional_accuracy") is None or d["positional_accuracy"] > 2000:
                    continue
                user = d.get("user") or {}
                names += [flat(user.get("name")), flat(user.get("login"))]
                stamp = (d.get("time_observed_at") or "")[11:16]
            else:
                raw = json.loads(raw or "{}")
                stamp = (raw.get("obsDt") or "")[11:16] if raw.get("obsTime") is not None else ""
            if re.fullmatch(r"\d\d:\d\d", stamp):
                hour = int(stamp[:2]) + int(stamp[3:]) / 60
            if lat is None or lng is None or not (24 < lat < 72 and -170 < lng < -50) or not date:
                continue
            try:
                day = datetime.date.fromisoformat(date[:10])
            except ValueError:
                continue
            names = {n for n in names if n}
            if day.year < 1950 or not names:
                continue
            ext = Path(path).suffix.lower().lstrip(".")
            out.append(dict(id=rid, archive=letter, lat=lat, lng=lng, day=day, hour=hour, names=names,
                            account=f"{source}:{whoid or who}", kind=kind,
                            format={"mpga": "mp3", "3gp": "m4a"}.get(ext, ext)))
        db.close()
        return out

    def _merge(self, strict):
        people = People()
        for r in self.rows:
            for n in sorted(r["names"]):
                people.same(r["account"], "n:" + n)
        days = defaultdict(list)
        for r in self.rows:
            days[r["day"]].append(r)
        met = defaultdict(set)
        for day, group in days.items():
            lat, lng = (np.array([g[k] for g in group]) for k in ("lat", "lng"))
            for i, r in enumerate(group):
                for j in np.flatnonzero(km(r["lat"], r["lng"], lat, lng) < 1):
                    if group[j]["account"] > r["account"]:
                        met[r["account"], group[j]["account"]].add(day)
        self.met = met
        for (a, b), when in met.items():
            if len(when) >= (1 if strict else 2):
                people.same(a, b)
        if strict:
            self._merge_lookalikes(people)
        for r in self.rows:
            r["root"] = people.root(r["account"])
        label = {}
        for r in sorted(self.rows, key=lambda r: r["id"]):
            r["person"] = label.setdefault(r["root"], f"p{len(label):05d}")

    def _merge_lookalikes(self, people):
        """Accounts within 25 km whose names contain one another or share a surname and initial."""
        cells = defaultdict(set)
        for r in self.rows:
            for n in r["names"]:
                if len(n) >= 5:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            cells[round(r["lat"] * 4) + dx, round(r["lng"] * 3) + dy].add((n, r["account"]))
        self.lookalikes = 0
        for group in cells.values():
            group = sorted(group)
            for i, (n, a) in enumerate(group):
                for m, b in group[i + 1:]:
                    if a == b or people.root(a) == people.root(b):
                        continue
                    short, long = sorted((n, m), key=len)
                    if short in long or (len(short) >= 6 and short[1:] in long and short[0] == long[0]) or short[-6:] == long[-6:] and short[0] == long[0]:
                        people.same(a, b)
                        self.lookalikes += 1


def block(lat, lng):
    return f"{int(np.floor(lat / 2))}:{int(np.floor(lng / 2.5))}"


def development(cell):
    return int(hashlib.sha256(f"0326|{cell}".encode()).hexdigest()[:8], 16) / 2**32 < 0.35


class Sample:
    """Arrays for one half (or both), residualised and averaged to nodes."""

    def __init__(self, half="held-out", strict=False, recordings=None, only=None, conditions=True, seed=0, twins=True):
        self.rng = np.random.default_rng(seed)
        self.half, self.use_conditions = half, conditions
        done, cut = cached("measured"), cached("parts")
        rows = (recordings or Recordings(strict)).rows
        rows = [r for r in rows if r["id"] in done and (only is None or r["id"] in only)]
        rows = self._settle(rows)
        rows = self._unique(rows, cut)
        self.rows, self.items = rows, [done[r["id"]] for r in rows]
        self.cut = cut
        self.person = np.array([r["person"] for r in rows])
        self.archive = np.array([r["archive"] for r in rows])
        self.format = np.array([r["format"] for r in rows])
        self.lat, self.lng = (np.array([r[k] for r in rows], float) for k in ("lat", "lng"))
        self.day = np.array([r["day"].toordinal() for r in rows])
        self.quarter = np.array([(r["day"].month % 12) // 3 for r in rows])
        self.x = self._conditions()
        with np.errstate(all="ignore"):
            self.raw = np.array([np.nanmedian(i["measures"], 0) for i in self.items])
        self.values = self.residual(self.raw)
        self._nodes()
        self.z = self.node_means(self.values)
        if twins:
            self.lent = [self.node_means(self.residual(self._twin(k))) for k in range(3)]

    def _settle(self, rows):
        tally = defaultdict(Counter)
        for r in rows:
            r["block"] = block(r["lat"], r["lng"])
            tally[r["person"]][r["block"]] += 1
        self.home = {p: max(sorted(t), key=t.get) for p, t in tally.items()}
        if self.half == "both":
            return rows
        want = self.half == "development"
        return [r for r in rows if development(self.home[r["person"]]) == want and development(r["block"]) == want]

    def _unique(self, rows, cut):
        seen, out = set(), []
        for r in sorted(rows, key=lambda r: r["id"]):
            if cut[r["id"]]["sha"] not in seen:
                seen.add(cut[r["id"]]["sha"])
                out.append(r)
        return out

    def _conditions(self):
        bed = np.array([i["bed"] for i in self.items])
        bed = np.where(np.isnan(bed), np.nanmean(bed, 0), bed)
        snr = np.array([i["snr"] for i in self.items])
        noise = np.array([np.percentile(self.cut[r["id"]]["trace"], 20) for r in self.rows])
        yearly = np.array([r["day"].timetuple().tm_yday for r in self.rows]) / 365.25 * 2 * np.pi
        hour = np.array([np.nan if r["hour"] is None else r["hour"] for r in self.rows]) / 24 * 2 * np.pi
        known = ~np.isnan(hour)
        cont = np.column_stack([bed - bed.mean(1, keepdims=True), noise, snr])
        return np.column_stack([cont, cont**2, np.sin(yearly), np.cos(yearly), np.sin(2 * yearly), np.cos(2 * yearly),
                                known, np.where(known, np.sin(hour), 0), np.where(known, np.cos(hour), 0),
                                *[self.format == f for f in ("mp3", "m4a", "wav")]]).astype(float)

    def _twin(self, k):
        blank = np.full(7, np.nan)
        with np.errstate(all="ignore"):
            return np.array([np.nanmedian(i["twins"][k]["measures"], 0) if len(i["twins"]) > k else blank for i in self.items])

    def residual(self, values, penalty=300.0, folds=10):
        out = np.full(values.shape, np.nan)
        people = np.unique(self.person)
        fold = dict(zip(people, self.rng.permutation(len(people)) % folds))
        fold = np.array([fold[p] for p in self.person])
        for a in np.unique(self.archive):
            mine = self.archive == a
            with np.errstate(all="ignore"):
                y = np.clip((values[mine] - np.nanmean(values[mine], 0)) / np.nanstd(values[mine], 0), -3, 3)
            if not self.use_conditions:
                out[mine] = y
                continue
            x = self.x[mine]
            x = (x - x.mean(0)) / (x.std(0) + 1e-9)
            got = np.full(y.shape, np.nan)
            for k in range(y.shape[1]):
                ok = np.isfinite(y[:, k])
                for f in range(folds):
                    train, test = ok & (fold[mine] != f), ok & (fold[mine] == f)
                    xm, ym = x[train].mean(0), y[train, k].mean()
                    xc = x[train] - xm
                    w = np.linalg.solve(xc.T @ xc + penalty * np.eye(x.shape[1]), xc.T @ (y[train, k] - ym))
                    got[test, k] = y[test, k] - ym - (x[test] - xm) @ w
            out[mine] = got
        return out

    def _nodes(self, most=6):
        groups = defaultdict(list)
        for i in range(len(self.rows)):
            key = (self.person[i], self.archive[i], self.quarter[i])
            for head in groups[key]:
                if km(self.lat[head[0]], self.lng[head[0]], self.lat[i], self.lng[i]) <= 2:
                    head.append(i)
                    break
            else:
                groups[key].append([i])
        each = defaultdict(list)
        for (person, _, _), found in groups.items():
            each[person] += found
        self.members = []
        for person in sorted(each):
            found = each[person]
            self.members += [found[i] for i in self.rng.permutation(len(found))[:most]]
        first = np.array([m[0] for m in self.members])
        self.nperson, self.narchive, self.nquarter = self.person[first], self.archive[first], self.quarter[first]
        self.nlat = np.array([self.lat[m].mean() for m in self.members])
        self.nlng = np.array([self.lng[m].mean() for m in self.members])
        self.nformat = np.array([Counter(self.format[m]).most_common(1)[0][0] for m in self.members])
        self.nblock = np.array([self.home[p] for p in self.nperson])

    def node_means(self, values):
        with np.errstate(all="ignore"):
            out = np.array([np.nanmean(values[m], 0) for m in self.members])
            for a in np.unique(self.narchive):
                mine = self.narchive == a
                out[mine] = (out[mine] - np.nanmean(out[mine], 0)) / np.nanstd(out[mine], 0)
        return np.nan_to_num(out)


class NearFar:
    """Each near partner against the exact average of every far stand-in of its kind."""

    def __init__(self, sample, near=(0, 5), far=(500, 20000), keep=None, pair_ok=None):
        s = self.sample = sample
        n = len(s.members)
        keep = np.ones(n, bool) if keep is None else keep
        self.rows = []
        pairs = []
        for a in np.flatnonzero(keep):
            d = km(s.nlat[a], s.nlng[a], s.nlat, s.nlng)
            turn = np.abs(s.nquarter - s.nquarter[a])
            ok = keep & (d >= near[0]) & (d < near[1]) & (np.minimum(turn, 4 - turn) <= 1) & (s.nperson != s.nperson[a])
            for b in np.flatnonzero(ok):
                gap = np.abs(s.day[s.members[a]][:, None] - s.day[s.members[b]][None]).min()
                if gap > 2 and (pair_ok is None or pair_ok(a, b)):
                    pairs.append((a, b))
        self.pairs = pairs
        eligible = np.zeros(n, bool)
        for a, b in pairs:
            eligible[[a, b]] = True
        self.pools = []
        cache = {}
        for a, b in pairs:
            key = (a, s.narchive[b], s.nquarter[b], s.nformat[b])
            if key not in cache:
                d = km(s.nlat[a], s.nlng[a], s.nlat, s.nlng)
                cache[key] = np.flatnonzero(eligible & (s.narchive == key[1]) & (s.nquarter == key[2]) & (s.nformat == key[3])
                                            & (d >= far[0]) & (d < far[1]) & (s.nperson != s.nperson[a]))
            self.pools.append(cache[key])
        self._weights()

    def _weights(self):
        s = self.sample
        tree = defaultdict(lambda: defaultdict(list))
        for i, (a, b) in enumerate(self.pairs):
            if len(self.pools[i]):
                tree[s.nperson[a]][s.nperson[b]].append(i)
        self.anchors = list(tree)
        rows, left, right, weight = [], [], [], []
        for k, p in enumerate(self.anchors):
            others = tree[p]
            for found in others.values():
                for i in found:
                    a, b = self.pairs[i]
                    w = 1 / len(others) / len(found)
                    pool = self.pools[i]
                    rows += [k] * (1 + len(pool))
                    left += [a] * (1 + len(pool))
                    right += [b, *pool]
                    weight += [w, *[-w / len(pool)] * len(pool)]
        self.k, self.a, self.b, self.w = np.array(rows), np.array(left), np.array(right), np.array(weight)
        home = {p: b for p, b in zip(s.nperson, s.nblock)}
        self.block = np.array([home[p] for p in self.anchors])
        self.person_pairs = len({frozenset((p, q)) for p in tree for q in tree[p]})

    def each(self, z):
        return np.column_stack([np.bincount(self.k, self.w * z[self.a, m] * z[self.b, m], len(self.anchors)) for m in range(z.shape[1])])

    def interval(self, per, widen=1, draws=4000, seed=1):
        cell = self.block if widen == 1 else np.array([f"{int(b.split(':')[0]) // widen}:{int(b.split(':')[1]) // widen}" for b in self.block])
        _, code = np.unique(cell, return_inverse=True)
        total, size = np.bincount(code, per), np.bincount(code)
        pick = np.random.default_rng(seed).integers(0, len(total), (draws, len(total)))
        means = total[pick].sum(1) / size[pick].sum(1)
        return round(float(per.mean()), 4), *(round(float(v), 4) for v in np.percentile(means, [2.5, 97.5]))

    def shuffle(self, z, draws=500, seed=2):
        """People swapped with others holding the same set of archive and format nodes."""
        s, rng = self.sample, np.random.default_rng(seed)
        mine = defaultdict(list)
        for i, p in enumerate(s.nperson):
            mine[p].append(i)
        strata = defaultdict(list)
        for nodes in mine.values():
            nodes = sorted(nodes, key=lambda i: (s.narchive[i], s.nformat[i]))
            strata[tuple((s.narchive[i], s.nformat[i]) for i in nodes)].append(nodes)
        w = self.w / len(self.anchors) / z.shape[1]
        null = []
        for _ in range(draws):
            order = np.arange(len(z))
            for g in strata.values():
                g = np.array(g)
                order[g] = g[rng.permutation(len(g))]
            y = z[order]
            null.append(float(w @ (y[self.a] * y[self.b]).sum(1)))
        return np.array(null)
