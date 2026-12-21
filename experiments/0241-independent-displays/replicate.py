"""Validate and freeze the second silent review before scoring the sound."""

import json
import sys

from visual import HERE, OUT, candidates, deck

# isort: split
from audit_visual import inventory
from displays import marks

sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))
sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))
VERSION = "675b92aa822611f8b43f99305d1b54ef54774f119b292e6ce701d514b461effd"
AUDIO = OUT / "sound"


def second():
    return marks(HERE, OUT, VERSION)


def verify():
    g = second()
    new = {r["uploader"] for r in candidates()}
    first = {r["uploader"] for r in deck()}
    assert not new & first
    report = inventory(g, HERE, OUT, VERSION)
    report.update(screen_uploaders=len(new), common_uploaders=len(new & first))
    return report


def sound():
    from windows import records

    return records(second(), AUDIO, VERSION)


def main():
    if sys.argv[1:] == ["scan"]:
        from windows import scan

        assert json.loads((HERE / "silent.json").read_text()) == verify()
        scan(second(), AUDIO, VERSION, "0241 second sound test")
    else:
        report = json.dumps(verify(), indent=2)
        print(report)
        (HERE / "silent.json").write_text(report + "\n")


if __name__ == "__main__":
    main()
