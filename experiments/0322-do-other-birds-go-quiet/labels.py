"""The hand-labelled American Crow segments, with the person behind each recording."""

import sqlite3
import sys

from corpus import DATA_DIR, HERE, Corpus

FLAGS = ("mob", "scold", "alert", "softSong", "rattle", "begging")
SOURCES = {"library-1": "macaulay", "library-2": "xeno_canto"}


def vendored():
    """pipelines/ingest/corpus.py shares its name with this folder's corpus.py, so load it by path."""
    from importlib import util

    spec = util.spec_from_file_location("label_corpus", HERE.parents[1] / "pipelines" / "ingest" / "corpus.py")
    module = util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.LabelCorpus()


def labelled_segments() -> list[dict]:
    db = sqlite3.connect(f"file:{DATA_DIR / 'corvid.db'}?mode=ro", uri=True)
    recordings, rows = Corpus().recordings, []
    for i, s in enumerate(vendored().labeled_segments()):
        match = db.execute("SELECT id FROM recordings WHERE source = ? AND source_ref = ?",
                           (SOURCES[s.library], s.file_id)).fetchone()
        person = recordings.person(match[0]) if match and match[0] in recordings.rows else f"file:{s.file_id}"
        rows.append({"segment": i, "path": str(s.audio_path), "start": s.start, "end": s.end, "person": person,
                     "crows": s.flags["crowCount"], **{f: bool(s.flags.get(f)) for f in FLAGS}})
    return rows
