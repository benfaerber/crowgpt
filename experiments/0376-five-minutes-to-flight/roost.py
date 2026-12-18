"""Prior power at fixed solar ticks. Use whole minutes as reported."""

import csv
import hashlib
import io
import os
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-jackdaw-roost-departure"

DIGEST = {
    "allpsde": "643f1f372ff7d2a17fabeef2ea3bf3b3afff4efee749bb12a9bcf552f209c235",
    "deptime2": "33f24339fb7fb61c71c09c43f0782396e56a6888e67c46000c533b521553436f",
    "deptime2first": "28c32bebf073171dea29bbb61d0c945a955a33aa26e30029d53ce67ac0807d19",
    "departure.types": "a1866c54e0808047523134c20210ab760e0a24c907f4f1236ff9f3a4d794e183",
}


def table(name):
    buf = (SOURCE / (name + ".txt")).read_bytes()
    if hashlib.sha256(buf).hexdigest() != DIGEST[name]:
        raise ValueError("Unexpected source " + name)
    yield from csv.DictReader(io.StringIO(buf.decode()), delimiter="\t")


def stamp(s):
    return datetime.strptime(s, "%d/%m/%Y").strftime("%d.%m.%y")


@dataclass(frozen=True)
class Session:
    day: str
    roost: str
    rain: bool
    largest: int
    first: int
    decline: float
    db: np.ndarray

    @property
    def site(self):
        return "CR" if self.roost.startswith("CR ") else self.roost


@dataclass(frozen=True)
class Tick:
    day: str
    roost: str
    site: str
    lead: int
    clock: int
    rain: bool
    intact: bool
    level: float
    rise: float
    previous: float
    median: float


def signals(db):
    """The final two minutes and a disjoint ten-minute reference."""
    if db.shape != (900,) or not np.all(np.isfinite(db)):
        raise ValueError("Missing samples")
    previous = float(np.mean(db[:600]))
    recent = float(np.mean(db[-120:]))
    return recent, recent - previous, previous, float(np.median(db[-120:]))


def ticks(day, step=5, minimum=2):
    minute = day.largest - 45
    for clock in range(minute, day.first - minimum + 1):
        if clock % step:
            continue
        j = (clock - day.largest + 60) * 60
        assert 900 <= j <= 3600
        past = day.db[j - 900 : j]
        if not np.all(np.isfinite(past)):
            continue
        yield Tick(
            day.day,
            day.roost,
            day.site,
            day.first - clock,
            clock,
            day.rain,
            day.decline > clock and abs(day.decline - day.first) <= 1.000001,
            *signals(past),
        )


def read():
    peaks = {stamp(r["date"]): r for r in table("deptime2")}
    first = {stamp(r["date"]): r for r in table("deptime2first")}
    by_date = defaultdict(list)
    for r in table("allpsde"):
        by_date[r["date"].split("_")[0]].append(r)
    curves = defaultdict(list)
    for r in table("departure.types"):
        curves[r["date"].split("_")[-1]].append((float(r["time.sun"]), float(r["prop.dep"])))
    assert len(peaks) == len(first) == len(by_date) == 30 and set(first) == set(peaks) == set(by_date)
    assert set(first) <= set(curves)
    sessions = []
    for day, values in sorted(by_date.items()):
        a, b = peaks[day], first[day]
        largest, early = int(a["dtime"]), int(b["fdtime"])
        assert early <= largest and a["rain"] == b["rain"] and a["roost"] == b["roost"]
        roost = "CR B" if a["roost"] == "CR2019" else a["roost"]
        assert {v["roost"] for v in values} == {roost}
        sec = np.array([int(v["time"]) for v in values])
        solar = np.array([float(v["time.sun"]) for v in values])
        np.testing.assert_array_equal(sec, np.arange(1, 3601))
        np.testing.assert_allclose(solar, (largest - 60) + sec / 60, rtol=0, atol=1e-6)
        db = np.array([float(v["psd"]) if v["psd"] != "NA" else np.nan for v in values])
        occupancy = sorted(curves[day])
        assert occupancy[0][1] == 1 and occupancy[-1][1] == 0
        decline = next(s for s, frac in occupancy if frac < 1)
        sessions.append(Session(day, roost, a["rain"] == "Yes", largest, early, decline, db))
    return sessions
