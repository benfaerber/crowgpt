"""One example of a crow calling for each place on the Accents map.

A place's example is three caws in a row from one Xeno-canto recording: the
three, out of every such run in the place's recordings, whose pitch and
roughness sit nearest the place's own average. Three everywhere, so that what
differs between two examples is the voice and not the length of the run. It
is taken from the file as uploaded, faded at both ends and set to a common
level, and nothing else is done to it.

Only plain calls of grown birds, three alike in length, level and pitch,
standing well clear of what is between them: so that a begging fledgling, a
second bird nearer the microphone or a field of crickets is not offered as a
place's voice.

Xeno-canto only, credited the way the home page credits its clips and under
the licence those clips carry. The page names no other archive.

Used by build_accents.py, which files recordings under places.
"""

import json
import sqlite3
import subprocess
from dataclasses import dataclass

import numpy as np
from build_credits import licence_name
from calls import FPS, SR, CallFinder, CallMeter
from catalogue import DATA, Catalogue
from extract import decode
from hexvoices import NAMES, PITCH, Albers, HexGrid
from measure import MEASURED, Excerpt, extracted, load, stored
from outlines import Outlines
from outside import OUTSIDE
from scipy.signal import correlate

HARMONIC = NAMES.index("harmonic_contrast")
SOURCE = "xeno_canto"
LICENCE = "CC BY-NC-SA"
QUALITIES = ("A", "B")
PLAIN = {"call", "flight call", "caw", "wing noise"}
YOUNG = ("juvenile", "nestling")
CALLS = 3
CLEAR_DB = 20
EDGE = 3
SPAN, LEAD, TAIL = 3.0, 0.25, 0.45
SHORTEST_LEAD, SHORTEST_TAIL, CLEAR_OF = 0.08, 0.15, 0.04
APART, LENGTHS, LEVELS_DB, PITCHES = 1.0, 1.6, 8.0, 2.0
FADE_IN, FADE_OUT = 0.03, 0.12
RATE, PEAK, BITRATE = 44100, 0.89, "96k"
ROUGHNESS_ONLY = ("coast",)


@dataclass
class Candidate:
    recording: object
    peaks: list
    pitch: float
    rough: float
    snr: float
    state: str
    ref: str
    by: str
    licence: str
    licence_url: str


@dataclass
class Target:
    """A place's own average, and how far recordists spread around the average of them all."""

    key: str
    pitch: float
    rough: float
    pitch_spread: float
    rough_spread: float

    def distance(self, pitch, rough):
        rough_off = abs(rough - self.rough) / self.rough_spread
        if self.key in ROUGHNESS_ONLY:
            return rough_off
        return rough_off + abs(pitch - self.pitch) / self.pitch_spread


class Shelf:
    """Xeno-canto's measured American Crow recordings that may be played, each with what its credit needs."""

    def __init__(self, filing):
        catalogue, done, cut = Catalogue(), stored(MEASURED), extracted()
        rows = [
            r
            for r in catalogue.recordings
            if r.archive == OUTSIDE and r.id in done and len(cut[r.id]["peaks"]) >= CALLS
        ]
        details = self._details([r.id for r in rows])
        project, grid, outlines = Albers(), HexGrid(), Outlines(Albers())
        measures = np.array([np.nanmedian(done[r.id]["measures"], 0) for r in rows])
        state = np.array([outlines.state_of(r.lat, r.lng) or "" for r in rows])
        cell = np.array([grid.cell(*project(r.lat, r.lng)) for r in rows])
        lat, lng = (np.array([getattr(r, k) for r in rows]) for k in ("lat", "lng"))
        self.where = filing.of(lat, lng, state, cell)
        self.all = [
            Candidate(
                recording=r,
                peaks=cut[r.id]["peaks"],
                pitch=float(m[PITCH]),
                rough=float(m[HARMONIC]),
                snr=float(done[r.id]["snr"]),
                state=s,
                ref=details[r.id]["source_ref"],
                by=(details[r.id]["recordist"] or "").strip(),
                licence=licence_name(details[r.id]["license"]),
                licence_url=details[r.id]["license"],
            )
            for r, m, s in zip(rows, measures, state)
        ]
        self.playable = np.array(
            [
                c.licence.startswith(LICENCE + " ")
                and details[c.recording.id]["quality"] in QUALITIES
                and self._plain(details[c.recording.id])
                and bool(c.by and c.state)
                and np.isfinite([c.pitch, c.rough]).all()
                for c in self.all
            ]
        )

    @staticmethod
    def _details(ids):
        db = sqlite3.connect(f"file:{DATA / 'corvid.db'}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        marks = ",".join("?" * len(ids))
        rows = db.execute(
            f"select id, source, source_ref, recordist, license, quality, call_type, raw from recordings where id in ({marks})",
            ids,
        ).fetchall()
        db.close()
        assert all(row["source"] == SOURCE for row in rows), "only Xeno-canto recordings may be played"
        return {row["id"]: row for row in rows}

    @staticmethod
    def _plain(row):
        stage = (json.loads(row["raw"] or "{}").get("stage") or "").lower()
        kinds = {kind.strip() for kind in (row["call_type"] or "").lower().split(",")}
        return "call" in kinds and kinds <= PLAIN and not any(word in stage for word in YOUNG)

    def of(self, key):
        return [c for c, here, ok in zip(self.all, self.where[key], self.playable) if here and ok]


class Clip:
    """Three caws in a row from one recording, nearest a place's average, with no other caw cut into."""

    finder, meter = CallFinder(), CallMeter()

    def __init__(self, candidate, target):
        self.candidate, self.target = candidate, target
        self.excerpt = load(candidate.recording.id, "calls")
        heard = Excerpt(self.excerpt, candidate.peaks, self.finder)
        self.loudness = heard.loudness.db
        self.found = self.finder.find(heard.loudness)
        onsets = np.array([c.start for c in heard.calls])
        self.measured = {c.start: self.meter.measure(self.excerpt, c, onsets) for c in heard.calls}
        self.calls, self.edges, self.distance = self._nearest()

    def _nearest(self):
        best, nearest = (None, None), np.inf
        for i in range(len(self.found) - CALLS + 1):
            calls = self.found[i : i + CALLS]
            edges = self._edges(i, calls)
            if edges is None or self._stands(calls, edges) < CLEAR_DB:
                continue
            with np.errstate(all="ignore"):
                pitch, rough = np.nanmedian([self.measured[c.start][[PITCH, HARMONIC]] for c in calls], 0)
            distance = self.target.distance(pitch, rough)
            if np.isfinite(distance) and distance < nearest:
                best, nearest = (calls, edges), float(distance)
        return *best, nearest

    def _edges(self, i, calls):
        """Where to cut, in frames of the excerpt: short of the caws either side, and never through one."""
        if any(c.start not in self.measured for c in calls) or not self._alike(calls):
            return None
        earlier = self.found[i - 1].stop if i else 0
        later = self.found[i + CALLS].start if i + CALLS < len(self.found) else len(self.loudness)
        lead = min(LEAD * FPS, calls[0].start - earlier - CLEAR_OF * FPS)
        tail = min(TAIL * FPS, later - calls[-1].stop - CLEAR_OF * FPS)
        if lead < SHORTEST_LEAD * FPS or tail < SHORTEST_TAIL * FPS:
            return None
        return int(calls[0].start - lead), int(calls[-1].stop + tail)

    def _alike(self, calls):
        """One run by one kind of caw: close together, and near each other in length, level and pitch."""
        starts = np.array([c.start for c in calls])
        lengths = np.array([c.stop - c.start for c in calls])
        levels = np.array([c.level for c in calls])
        pitch = np.array([self.measured[c.start][PITCH] for c in calls])
        return bool(
            calls[-1].stop - calls[0].start <= SPAN * FPS
            and np.diff(starts).max() <= APART * FPS
            and lengths.max() <= LENGTHS * lengths.min()
            and np.ptp(levels) <= LEVELS_DB
            and np.isfinite(pitch).all()
            and np.ptp(pitch) <= PITCHES
        )

    def _stands(self, calls, edges):
        """How far the caws stand above what is between and around them, in dB."""
        start, stop = edges
        quiet = np.ones(stop - start, bool)
        for call in calls:
            quiet[max(0, call.start - EDGE - start) : call.stop + EDGE - start] = False
        return float(np.median([c.level for c in calls]) - np.median(self.loudness[start:stop][quiet]))

    @property
    def usable(self):
        return self.calls is not None

    @property
    def hertz(self):
        pitch = np.nanmedian([self.measured[c.start][PITCH] for c in self.calls])
        return float(440 * 2 ** (pitch / 12))

    def span(self):
        """Where the chosen caws sit in the uploaded file, in seconds."""
        full = decode(self.candidate.recording.path)
        offset = 0
        if len(full) > len(self.excerpt):
            offset = int(np.argmax(correlate(full, self.excerpt, mode="valid", method="fft")))
        found = full[offset : offset + len(self.excerpt)]
        match = np.corrcoef(found, self.excerpt[: len(found)])[0, 1]
        assert match > 0.98, f"excerpt of {self.candidate.ref} not found in its file ({match:.2f})"
        start, stop = (offset / SR + edge / FPS for edge in self.edges)
        return start, stop - start

    def sound(self):
        start, seconds = self.span()
        command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", self.candidate.recording.path, "-vn"]
        command += ["-ss", f"{start:.3f}", "-t", f"{seconds:.3f}", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"]
        y = np.frombuffer(subprocess.run(command, capture_output=True, check=True).stdout, dtype="<f4").copy()
        rise, fall = int(FADE_IN * RATE), int(FADE_OUT * RATE)
        y[:rise] *= np.linspace(0, 1, rise)
        y[-fall:] *= np.linspace(1, 0, fall)
        return y * (PEAK / np.abs(y).max())

    def write(self, path):
        y = self.sound()
        command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1"]
        command += ["-i", "pipe:0", "-map_metadata", "-1", "-fflags", "+bitexact", "-b:a", BITRATE, str(path)]
        subprocess.run(command, input=y.astype("<f4").tobytes(), check=True)
        return len(y) / RATE


class Examples:
    """For each place, the playable recording nearest the place's own average, and the clip cut from it."""

    def __init__(self, places):
        self.places = places
        self.shelf = Shelf(places.filing)
        r = places.recordings
        everyone = np.ones(len(r.person), bool)
        spread = {k: float(places.per_person(everyone, r.raw[:, k]).std()) for k in (PITCH, HARMONIC)}
        self.targets = {
            place.key: Target(
                place.key,
                float(places.per_person(place.where, r.raw[:, PITCH]).mean()),
                float(places.per_person(place.where, r.raw[:, HARMONIC]).mean()),
                spread[PITCH],
                spread[HARMONIC],
            )
            for place in places.all
        }

    def clip(self, key):
        clips = [Clip(candidate, self.targets[key]) for candidate in self.shelf.of(key)]
        usable = [clip for clip in clips if clip.usable]
        if not usable:
            raise LookupError(f"no playable recording for {key}")
        return min(usable, key=lambda clip: (clip.distance, clip.candidate.recording.id))

    def write(self, folder):
        """Cut every place's clip into the folder; what the page needs to play and credit each."""
        folder.mkdir(parents=True, exist_ok=True)
        credits = {}
        for key in self.targets:
            clip = self.clip(key)
            c = clip.candidate
            seconds = clip.write(folder / f"{key}.mp3")
            credits[key] = {
                "xc": c.ref,
                "by": c.by,
                "where": c.state,
                "licence": c.licence,
                "licenceUrl": "https://" + c.licence_url.split("//", 1)[-1],
                "hz": round(clip.hertz),
                "seconds": round(seconds, 1),
            }
        return credits
