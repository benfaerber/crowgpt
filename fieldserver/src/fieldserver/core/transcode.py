"""Storing the audio as FLAC, without ever trusting that it worked.

Measured in experiments/0007: bit-exact on all 77 files in the corpus, and real
field recordings come out at 22.4% of WAV — far better than the published
ratios, because a crow ten metres up peaks around -30 dBFS and quiet audio
carries fewer bits of entropy per sample. Storage is the only cost in this
project that grows, so this is the one lever worth pulling.

The care here is all in one idea: **the encoder is not believed**. Every
transcode is verified by decoding the result back to raw PCM and comparing a
hash of the samples with the same hash taken from the original. Only then is
the WAV allowed to go anywhere. An encoder that quietly mangles one file in ten
thousand would be undetectable afterwards — the WAV is gone, the FLAC decodes
happily, and nothing says the recording is not what the microphone heard.

That verification is also why the hash is of the *samples* rather than the
file. `media.sha256` hashes the stored bytes, which is right for detecting a
corrupted upload and useless for comparing two containers holding identical
audio. Both are worth having and they answer different questions.
"""

import hashlib
import os
import resource
import shutil
import subprocess
from pathlib import Path

# Level 8. Level 12 costs 3.5x the CPU for another half a percentage point —
# measured, in experiments/0007.
COMPRESSION_LEVEL = 8

#: How long one ffmpeg call may run before it is killed.
#:
#: Every call here decodes bytes a phone uploaded, and a malformed container can
#: make a decoder spin rather than fail. Without this the request thread waits
#: forever and `capture_output` accumulates stderr while it does — a wedged
#: worker, reachable by anything holding an enrolment token. Two minutes is far
#: above the longest real capture and far below "never".
#:
#: The offline scripts in pipelines/ have carried a timeout since they were
#: written; the request path was the one place missing it.
FFMPEG_TIMEOUT_SEC = float(os.environ.get("FIELD_FFMPEG_TIMEOUT_SEC", "120"))

#: Address-space ceiling for the child, or 0 to leave it alone.
#:
#: Bounds what a decoder can allocate while parsing an untrusted file. Generous
#: on purpose — ffmpeg reserves address space for thread stacks and mapped
#: libraries that it never touches, and a limit tight enough to be interesting
#: is tight enough to refuse a legitimate long recording.
FFMPEG_MEMORY_MB = int(os.environ.get("FIELD_FFMPEG_MEMORY_MB", "4096"))

#: Global flags every invocation carries.
#:
#: `-nostdin` because ffmpeg reads stdin for interactive keypresses, and a
#: child inheriting the terminal a worker was started from can swallow input
#: meant for its parent. `-protocol_whitelist file,pipe` blocks network/playlist
#: protocol smuggling when decoding uploads inside the web server.
BASE_FLAGS = ("-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe")

#: Upper bound on decoded PCM bytes hashed by `pcm_sha256` (~2 hours of 48 kHz stereo).
MAX_PCM_BYTES = int(os.environ.get("FIELD_MAX_PCM_BYTES", str(2 * 1024 * 1024 * 1024)))

# Built once, at import. `_cap_memory` runs after fork and before exec, where
# the less it does the better: Flask serves threaded, and CPython documents
# preexec_fn as unsafe in the presence of threads because the child inherits
# whatever locks were held at fork. An attribute lookup and one syscall is
# about as close to nothing as this can get. FIELD_FFMPEG_MEMORY_MB=0 turns it
# off without a code change if it ever does misbehave.
_LIMIT = (FFMPEG_MEMORY_MB * 1024 * 1024,) * 2


def _cap_memory() -> None:
    resource.setrlimit(resource.RLIMIT_AS, _LIMIT)


class TranscodeError(RuntimeError):
    """The audio did not survive, so nothing is deleted and nothing is changed."""


def run_ffmpeg(args: list[str], failed: str, *, capture: bool = True,
               formats: str | None = None):
    """Run ffmpeg under a timeout and a memory ceiling, or raise TranscodeError.

    Every failure mode arrives as one exception type because every caller's
    correct response is the same: leave the original where it is. A timeout and
    a memory kill are not special — they are just ways the audio did not
    survive, and `failed` is the sentence the caller wants said about it.

    analyzer/birdnet.py carries its own copy of this, deliberately: the analyzer
    is a path in and findings out, and importing the field server to decode a
    file would give it a database, a job queue and two shared secrets. The
    duplication is six lines; the coupling would not be.
    """
    cmd = ["ffmpeg", *BASE_FLAGS]
    if formats:
        cmd.extend(["-format_whitelist", formats])
    cmd.extend(args)
    try:
        return subprocess.run(
            cmd,
            check=True, capture_output=capture,
            timeout=FFMPEG_TIMEOUT_SEC,
            preexec_fn=_cap_memory if FFMPEG_MEMORY_MB else None,
        )
    except subprocess.TimeoutExpired as error:
        raise TranscodeError(
            f"{failed}: still running after {FFMPEG_TIMEOUT_SEC:.0f}s") from error
    except (subprocess.CalledProcessError, FileNotFoundError) as error:
        raise TranscodeError(f"{failed}: {error}") from error


def pcm_sha256(path: Path) -> str:
    """Hash of the samples, streamed in 1 MiB chunks so long files don't OOM.

    Decoded through the same tool on both sides, so a WAV header carrying a
    LIST chunk is not mistaken for a difference in the audio.
    """
    suffix = path.suffix.lower().lstrip(".")
    formats = suffix if suffix in ("wav", "flac") else "mov,matroska,mp3,wav,flac,ogg,aac"
    cmd = ["ffmpeg", *BASE_FLAGS, "-format_whitelist", formats,
           "-i", str(path), "-f", "s16le", "-acodec", "pcm_s16le", "-"]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=_cap_memory if FFMPEG_MEMORY_MB else None,
        )
    except FileNotFoundError as error:
        raise TranscodeError(f"could not decode {path.name}: {error}") from error

    digest = hashlib.sha256()
    seen = 0
    try:
        assert proc.stdout is not None
        while chunk := proc.stdout.read(1024 * 1024):
            seen += len(chunk)
            if MAX_PCM_BYTES and seen > MAX_PCM_BYTES:
                proc.kill()
                proc.wait()
                raise TranscodeError(f"{path.name} exceeded PCM size ceiling")
            digest.update(chunk)
        _, stderr = proc.communicate(timeout=FFMPEG_TIMEOUT_SEC)
    except subprocess.TimeoutExpired as error:
        proc.kill()
        proc.wait()
        raise TranscodeError(
            f"could not decode {path.name}: still running after {FFMPEG_TIMEOUT_SEC:.0f}s"
        ) from error
    if proc.returncode != 0:
        detail = (stderr or b"").decode("utf-8", errors="replace").strip()
        raise TranscodeError(f"could not decode {path.name}: {detail or proc.returncode}")
    if seen == 0:
        raise TranscodeError(f"{path.name} decoded to no audio at all")
    return digest.hexdigest()


def to_flac(source: Path, target: Path) -> str:
    """Encode, verify the samples survived, and return their hash.

    Raises rather than returning a flag: every caller's correct response to a
    failed transcode is to leave the original exactly where it is, and an
    exception is harder to forget than a return value.
    """
    before = pcm_sha256(source)
    try:
        run_ffmpeg(
            ["-y", "-i", str(source),
             "-compression_level", str(COMPRESSION_LEVEL), str(target)],
            f"could not encode {source.name}",
            formats="wav",
        )
    except TranscodeError:
        target.unlink(missing_ok=True)
        raise

    after = pcm_sha256(target)
    if after != before:
        target.unlink(missing_ok=True)
        raise TranscodeError(
            f"{source.name} did not survive encoding — samples differ. "
            "The original has been left alone."
        )
    return after


def to_wav(source: Path, target: Path, *, formats: str = "flac") -> Path:
    """Render back to WAV atomically, for a client that only speaks it.

    The phone parses RIFF headers directly to draw waveforms, to normalise
    playback and to crop before upload, so restoring a capture to a handset
    means handing it something it can read. Writes via a sibling temp file and
    replaces atomically so concurrent requests never read a partial WAV.
    """
    staging = target.with_name(f".{target.name}.{os.getpid()}.{id(target)}.tmp.wav")
    try:
        run_ffmpeg(
            ["-y", "-i", str(source), "-acodec", "pcm_s16le", str(staging)],
            f"could not render {source.name} as WAV",
            formats=formats,
        )
        os.replace(staging, target)
    except TranscodeError:
        staging.unlink(missing_ok=True)
        raise
    except OSError as error:
        staging.unlink(missing_ok=True)
        raise TranscodeError(f"could not render {source.name} as WAV: {error}") from error
    return target


def archive(source: Path, backups: Path) -> Path:
    """Put the original somewhere safe rather than deleting it.

    Belt and braces on top of the verification: the check above is strong, but
    it is a check written by the same hand as the thing it checks, and a field
    recording cannot be collected again. These can be deleted by hand, later,
    by somebody who has satisfied themselves — which is a different and better
    decision from one this code makes at three in the morning.

    That somebody decided (Ben, 2026-07-30): keep them. The archive was
    running at roughly the size of the media it backs — the whole FLAC saving
    — and the answer was that the saving is not worth being one bad encoder
    release away from having no original. Disk is cheap; a recording is not.
    Revisit if the archive's size ever becomes a real constraint.
    """
    backups.mkdir(parents=True, exist_ok=True)
    target = backups / source.name
    if not target.exists():
        shutil.move(str(source), str(target))
    else:
        source.unlink(missing_ok=True)
    return target
