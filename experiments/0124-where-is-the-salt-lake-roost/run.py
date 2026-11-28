"""0124: where do Salt Lake's crows sleep?

Following them fails, so ask the people who were already standing there:
every eBird checklist in the valley that ran near sunset or sunrise, with its
American Crow count. A roost shows as one place with hundreds at dusk and at
dawn; a staging area shows as hundreds an hour earlier, somewhere else.

    python3 experiments/0124-where-is-the-salt-lake-roost/run.py [--days 30]

Key: EBIRD_API_KEY in the environment, fieldserver/instance/secrets.env or
.env. Feeds and checklists are cached under data/, so a rerun fetches only
the new days. eBird allows 500 requests an hour, which is what paces a first
run: 45 days of two counties is about three hours.
"""
import argparse
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA_DIR / "experiments" / "0124-roost"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

REGIONS = {"US-UT-035": "Salt Lake", "US-UT-011": "Davis"}
CENTER = (40.76, -111.89)
ZONE = ZoneInfo("America/Denver")
CROW = "amecro"
FEED_LIMIT = 200
HOURLY_QUOTA = 500
PAUSE_S = 3600 / HOURLY_QUOTA * 1.05
ATTEMPTS = 12
THROTTLED_WAIT_S = 120
CELL_DEG = 0.01
FLOCK = 50
PERSONAL = "(personal location)"
MOVEMENT_WORDS = ("roost", "stream", "flying", "flew", "flyover", "fly over",
                  "heading", "flock", "hundreds", "thousand")


class ApiKey:
    NAME = "EBIRD_API_KEY"
    FILES = (REPO / "fieldserver" / "instance" / "secrets.env", REPO / ".env")

    def read(self):
        if os.environ.get(self.NAME):
            return os.environ[self.NAME].strip()
        for path in self.FILES:
            if not path.exists():
                continue
            for line in path.read_text().splitlines():
                line = line.strip().removeprefix("export ")
                if line.startswith(self.NAME + "="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
        raise SystemExit(f"{self.NAME} not in the environment, secrets.env or .env")


class NotCached(Exception):
    pass


class Ebird:
    BASE = "https://api.ebird.org/v2"

    def __init__(self, key, cache, cached_only=False):
        self.key = key
        self.cached_only = cached_only
        self.on_throttle = lambda: None
        self.feeds = cache / "feeds"
        self.checklists = cache / "checklists"
        self.feeds.mkdir(parents=True, exist_ok=True)
        self.checklists.mkdir(parents=True, exist_ok=True)

    def _get(self, path):
        if self.cached_only:
            raise NotCached(path)
        request = urllib.request.Request(self.BASE + path,
                                         headers={"X-eBirdApiToken": self.key})
        for attempt in range(ATTEMPTS):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    payload = json.load(response)
                time.sleep(PAUSE_S)
                return payload
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == ATTEMPTS - 1:
                    raise
                self.on_throttle()
                time.sleep(int(error.headers.get("Retry-After") or THROTTLED_WAIT_S))
            except (urllib.error.URLError, TimeoutError):
                if attempt == ATTEMPTS - 1:
                    raise
                time.sleep(2 ** attempt)

    def feed(self, region, day):
        cached = self.feeds / f"{region}-{day.isoformat()}.json"
        if cached.exists():
            return json.loads(cached.read_text())
        payload = self._get(f"/product/lists/{region}/{day.year}/{day.month}/{day.day}"
                            f"?maxResults={FEED_LIMIT}")
        if day < date.today():
            cached.write_text(json.dumps(payload))
        return payload

    def has_checklist(self, sub_id):
        return (self.checklists / f"{sub_id}.json").exists()

    def checklist(self, sub_id):
        cached = self.checklists / f"{sub_id}.json"
        if cached.exists():
            return json.loads(cached.read_text())
        payload = self._get(f"/product/checklist/view/{sub_id}")
        cached.write_text(json.dumps(payload))
        return payload


class Sun:
    """Sunrise and sunset from NOAA's short solar formulas, good to a minute or two."""

    ZENITH = math.radians(90.833)

    def __init__(self, lat, lon):
        self.lat = math.radians(lat)
        self.lon = lon

    def _utc_minutes(self, day):
        gamma = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1)
        equation = 229.18 * (0.000075 + 0.001868 * math.cos(gamma)
                             - 0.032077 * math.sin(gamma)
                             - 0.014615 * math.cos(2 * gamma)
                             - 0.040849 * math.sin(2 * gamma))
        declination = (0.006918 - 0.399912 * math.cos(gamma)
                       + 0.070257 * math.sin(gamma)
                       - 0.006758 * math.cos(2 * gamma)
                       + 0.000907 * math.sin(2 * gamma)
                       - 0.002697 * math.cos(3 * gamma)
                       + 0.00148 * math.sin(3 * gamma))
        hour_angle = math.degrees(math.acos(
            math.cos(self.ZENITH) / (math.cos(self.lat) * math.cos(declination))
            - math.tan(self.lat) * math.tan(declination)))
        return (720 - 4 * (self.lon + hour_angle) - equation,
                720 - 4 * (self.lon - hour_angle) - equation)

    def _local(self, day, minutes):
        midnight = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        return (midnight + timedelta(minutes=minutes)).astimezone(ZONE).replace(tzinfo=None)

    def rise_and_set(self, day):
        rise, fall = self._utc_minutes(day)
        return self._local(day, rise), self._local(day, fall)


@dataclass
class Sighting:
    sub_id: str
    place: str
    lat: float
    lon: float
    start: datetime
    end: datetime
    count: int
    counted: bool
    remark: str
    phase: str = "day"
    from_sunset_min: int = 0

    @property
    def cell(self):
        return (round(self.lat / CELL_DEG) * CELL_DEG, round(self.lon / CELL_DEG) * CELL_DEG)


class Phases:
    """Which part of a crow's day a checklist overlapped."""

    FETCH_BEFORE_SUNSET = timedelta(minutes=180)
    FETCH_AFTER_SUNRISE = timedelta(minutes=30)

    def __init__(self, sun):
        self.sun = sun

    def worth_fetching(self, start):
        sunrise, sunset = self.sun.rise_and_set(start.date())
        return (start <= sunrise + self.FETCH_AFTER_SUNRISE
                or start >= sunset - self.FETCH_BEFORE_SUNSET)

    def stamp(self, sighting):
        sunrise, sunset = self.sun.rise_and_set(sighting.start.date())
        sighting.from_sunset_min = round((sighting.end - sunset).total_seconds() / 60)
        if (sighting.end >= sunset - timedelta(minutes=20)
                and sighting.start <= sunset + timedelta(minutes=90)):
            sighting.phase = "dusk"
        elif (sighting.start <= sunrise + timedelta(minutes=30)
              and sighting.end >= sunrise - timedelta(minutes=60)):
            sighting.phase = "dawn"
        elif sunset - timedelta(minutes=120) <= sighting.end < sunset - timedelta(minutes=20):
            sighting.phase = "pre-roost"
        return sighting


class RoostSurvey:
    def __init__(self, ebird, phases, days):
        self.ebird = ebird
        self.phases = phases
        self.days = [date.today() - timedelta(days=back) for back in range(days)]
        self.truncated_feeds = []
        self.checklists_read = 0
        self.failures = {}
        self.not_cached = 0

    @staticmethod
    def _start(entry):
        iso = entry.get("isoObsDate")
        if iso:
            return datetime.fromisoformat(iso)
        if not entry.get("obsTime"):
            return None
        return datetime.strptime(f"{entry['obsDt']} {entry['obsTime']}", "%d %b %Y %H:%M")

    def _candidates(self, stage):
        entries = {}
        jobs = [(region, day) for day in self.days for region in REGIONS]
        for done, (region, day) in enumerate(jobs, 1):
            try:
                feed = self.ebird.feed(region, day)
            except NotCached:
                continue
            if len(feed) >= FEED_LIMIT:
                self.truncated_feeds.append(f"{region} {day}")
            for entry in feed:
                start = self._start(entry)
                if start and self.phases.worth_fetching(start):
                    entries[entry["subId"]] = (entry, start)
            stage.update(done, len(jobs), extra=f"{len(entries)} dusk/dawn checklists")
        return entries

    def _sighting(self, entry, start, checklist):
        crows = [obs for obs in checklist.get("obs", []) if obs.get("speciesCode") == CROW]
        if not crows:
            return None
        obs = crows[0]
        loc = entry.get("loc", {})
        counted = str(obs.get("howManyStr", "")).isdigit()
        return self.phases.stamp(Sighting(
            sub_id=entry["subId"],
            place=loc.get("name", "?") if loc.get("isHotspot") else PERSONAL,
            lat=loc.get("lat") or loc.get("latitude"),
            lon=loc.get("lng") or loc.get("longitude"),
            start=start,
            end=start + timedelta(hours=checklist.get("durationHrs") or 0),
            count=int(obs["howManyStr"]) if counted else 0,
            counted=counted,
            remark=" / ".join(text.strip() for text in
                              (obs.get("comments"), checklist.get("comments")) if text),
        ))

    def run(self, progress):
        with progress.stage("feeds") as stage:
            entries = self._candidates(stage)
        sightings = []
        with progress.stage("checklists") as stage:
            cached = sum(self.ebird.has_checklist(sub_id) for sub_id in entries)
            stage.update(0, max(len(entries), 1), extra=f"{cached} cached")
            newest_evenings_first = sorted(
                entries.items(), key=lambda item: (item[1][1].hour < 12, -item[1][1].timestamp()))
            for done, (sub_id, (entry, start)) in enumerate(newest_evenings_first, 1):
                self.ebird.on_throttle = lambda done=done: stage.update(
                    done - 1, len(entries), extra="eBird's hourly quota is spent, waiting")
                try:
                    sighting = self._sighting(entry, start, self.ebird.checklist(sub_id))
                    self.checklists_read += 1
                    if sighting and sighting.lat is not None:
                        sightings.append(sighting)
                except NotCached:
                    self.not_cached += 1
                except (urllib.error.URLError, TimeoutError, ValueError) as error:
                    self.failures[sub_id] = str(error)[:120]
                if done % 5 == 0 or done == len(entries):
                    stage.update(done, len(entries),
                                 extra=f"{len(sightings)} with crows, {len(self.failures)} failed")
        return self._without_shared_copies(sightings)

    @staticmethod
    def _without_shared_copies(sightings):
        """A group's shared checklist arrives once per observer; count it once."""
        unique = {(s.place, s.start, s.count): s for s in sightings}
        return list(unique.values())


class Ranking:
    def __init__(self, sightings):
        self.sightings = sightings

    @staticmethod
    def _km_from_center(lat, lon):
        north = (lat - CENTER[0]) * 111.2
        east = (lon - CENTER[1]) * 111.2 * math.cos(math.radians(CENTER[0]))
        return round(math.hypot(north, east), 1)

    def cells(self, phase):
        grouped = defaultdict(list)
        for sighting in self.sightings:
            if sighting.phase == phase and sighting.counted:
                grouped[sighting.cell].append(sighting)
        rows = []
        for (lat, lon), group in grouped.items():
            counts = sorted(s.count for s in group)
            rows.append({
                "place": Counter(s.place for s in group).most_common(1)[0][0],
                "lat": round(lat, 3), "lon": round(lon, 3),
                "km_from_downtown": self._km_from_center(lat, lon),
                "max": counts[-1], "median": statistics.median(counts),
                "checklists": len(group),
                "flock_evenings": len({s.start.date() for s in group if s.count >= FLOCK}),
                "latest_flock": max((s.start.date().isoformat() for s in group
                                     if s.count >= FLOCK), default=None),
            })
        return sorted(rows, key=lambda row: (-row["max"], -row["checklists"]))

    def remarks(self):
        return [s for s in sorted(self.sightings, key=lambda s: -s.count)
                if any(word in s.remark.lower() for word in MOVEMENT_WORDS)]


class Report:
    def __init__(self, ranking, survey, days):
        self.ranking = ranking
        self.survey = survey
        self.days = days

    def _table(self, title, rows, limit):
        print(f"\n{title}")
        print(f"{'max':>5} {'med':>5} {'lists':>5} {'big':>3}  {'km':>5}  {'lat,lon':<17} place")
        for row in rows[:limit]:
            print(f"{row['max']:>5} {row['median']:>5.0f} {row['checklists']:>5} "
                  f"{row['flock_evenings']:>3}  {row['km_from_downtown']:>5}  "
                  f"{row['lat']:.3f},{row['lon']:.3f}   {row['place'][:60]}")

    def print(self):
        sightings = self.ranking.sightings
        by_phase = Counter(s.phase for s in sightings)
        print(f"{self.survey.checklists_read} dusk/dawn checklists read over {self.days} days, "
              f"{len(sightings)} with American Crow ({dict(by_phase)}), "
              f"{len(self.survey.failures)} failed, {self.survey.not_cached} not fetched yet")
        for reason, times in Counter(self.survey.failures.values()).most_common(5):
            print(f"  failed x{times}: {reason}")
        if self.survey.truncated_feeds:
            print(f"feeds cut off at {FEED_LIMIT}: {', '.join(self.survey.truncated_feeds)}")
        self._table("DUSK: on the list from 20 min before sunset", self.ranking.cells("dusk"), 15)
        self._table("DAWN: on the list around sunrise", self.ranking.cells("dawn"), 10)
        self._table("PRE-ROOST: ended 20 to 120 min before sunset",
                    self.ranking.cells("pre-roost"), 12)
        print(f"\nEVERY FLOCK of {FLOCK}+, newest first")
        for s in sorted(sightings, key=lambda s: s.start, reverse=True):
            if s.count >= FLOCK:
                print(f"- {s.start:%m-%d %H:%M}-{s.end:%H:%M} {s.phase:<9} n={s.count:<5} "
                      f"{s.place[:55]} [{s.sub_id}] {s.remark[:160]}")
        print("\nREMARKS that mention movement or a roost")
        for s in self.ranking.remarks()[:25]:
            print(f"- {s.start:%m-%d %H:%M} ({s.from_sunset_min:+d} min from sunset) "
                  f"n={s.count if s.counted else 'X'} {s.place[:50]} [{s.sub_id}]: "
                  f"{s.remark[:300]}")

    def save(self):
        (HERE / "results.json").write_text(json.dumps({
            "run_on": date.today().isoformat(),
            "days": self.days,
            "regions": REGIONS,
            "checklists_read": self.survey.checklists_read,
            "with_crows": len(self.ranking.sightings),
            "truncated_feeds": self.survey.truncated_feeds,
            "failed": len(self.survey.failures),
            "not_fetched": self.survey.not_cached,
            "flocks": [{"date": s.start.strftime("%Y-%m-%d"), "from": s.start.strftime("%H:%M"),
                        "to": s.end.strftime("%H:%M"), "phase": s.phase, "count": s.count,
                        "place": s.place, "lat": round(s.cell[0], 3), "lon": round(s.cell[1], 3)}
                       for s in sorted(self.ranking.sightings, key=lambda s: s.start, reverse=True)
                       if s.count >= FLOCK],
            "dusk": self.ranking.cells("dusk")[:25],
            "dawn": self.ranking.cells("dawn")[:25],
            "pre_roost": self.ranking.cells("pre-roost")[:25],
        }, indent=1) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--cached-only", action="store_true",
                        help="rank what is already under data/, fetch nothing")
    args = parser.parse_args()

    sun = Sun(*CENTER)
    sunrise, sunset = sun.rise_and_set(date.today())
    print(f"today: sunrise {sunrise:%H:%M}, sunset {sunset:%H:%M}")

    survey = RoostSurvey(Ebird(ApiKey().read(), CACHE, args.cached_only), Phases(sun), args.days)
    sightings = survey.run(Run("0124 Salt Lake roost from eBird", ["feeds", "checklists"]))
    report = Report(Ranking(sightings), survey, args.days)
    report.print()
    report.save()


if __name__ == "__main__":
    main()
