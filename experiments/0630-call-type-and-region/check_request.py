"""Exercise the real operator queue, CPU worker, audio route and CLI in a temporary DB."""

import hashlib
import io
import json
import math
import os
import subprocess
import tempfile
import wave
from array import array
from pathlib import Path

from crowgpt.progress import Run
from fieldserver.app import DEFAULT_ENROLL_TOKEN, DEFAULT_OPERATOR_TOKEN, create_app
from fieldserver.stores.generations import JOINT_CHECKPOINT, JOINT_MODEL
from joint import CHECKPOINT, HERE, PIN, ROOT, WORK, digest, write

FOLDER = ROOT / "fieldserver"
PYTHON = ROOT / "crowgpt" / ".venv" / "bin" / "python"
CHOICE = {"model": JOINT_MODEL, "call_type": "alarm call", "region": "California"}


def read_wav(data):
    with wave.open(io.BytesIO(data), "rb") as f:
        assert (f.getnchannels(), f.getframerate(), f.getsampwidth()) == (1, 24000, 2)
        return array("h", f.readframes(f.getnframes()))


def check(folder):
    run = Run("0630 real California chat request", ["request", "generate", "audio", "CLI replay"])
    db = folder / "field.db"
    with run.stage("request"):
        assert JOINT_CHECKPOINT == CHECKPOINT
        training = json.loads((HERE / "training.json").read_text())
        assert digest(CHECKPOINT) == training["sha256"]
        client = create_app(db).test_client()
        mock = client.post("/api/devices/register", json={
            "enroll_token": DEFAULT_ENROLL_TOKEN, "contributor_name": "Local test operator",
            "is_operator": True, "operator_token": DEFAULT_OPERATOR_TOKEN,
        })
        assert mock.status_code == 201
        headers = {"Authorization": "Bearer " + mock.get_json()["device_token"]}
        url = "/api/generations"
        menu = client.get(url, headers=headers).get_json()["models"]
        item, = (m for m in menu if m["name"] == JOINT_MODEL)
        assert CHOICE["call_type"] in item["call_types"] and CHOICE["region"] in item["regions"]
        post = client.post(url, json=CHOICE, headers=headers)
        assert post.status_code == 201 and post.get_json()["state"] == "queued"
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", FIELD_DB=str(db),
               PYTHONPATH=str(ROOT / "crowgpt" / "src"))
    with run.stage("generate"):
        subprocess.run([PYTHON, "-B", FOLDER / "worker/generate_worker.py", "--once"],
                       env=env, cwd=ROOT, check=True, timeout=600)
    with run.stage("audio"):
        row, = client.get(url, headers=headers).get_json()["generations"]
        assert row["state"] == "done", row["error"]
        assert row["id"] == post.get_json()["id"]
        assert all(row[k] == v for k, v in CHOICE.items())
        result = client.get(f"{url}/{row['id']}/audio", headers=headers)
        assert result.status_code == 200 and result.mimetype == "audio/wav"
        wav = result.data
        actual = read_wav(wav)
        assert len(actual) >= 24000 and abs(max(map(abs, actual)) / 32768 - .95) < .0001
    with run.stage("CLI replay") as stage:
        subprocess.run([
            PYTHON, "-B", "-m", "crowgpt.cli", "sample", "--checkpoint", CHECKPOINT,
            "--decoder-state", "finetuned", "--call-type", CHOICE["call_type"],
            "--region", CHOICE["region"], "--channel", PIN, "--temperature", "1.1",
            "--max-frames", "460", "--seed", str(row["seed"]), "-n", "1", "--out", folder,
        ], env=env, cwd=ROOT, check=True, timeout=600)
        clip, = json.loads((folder / "samples.json").read_text())
        assert clip["seed"] == row["seed"] and clip["channel"] == PIN
        assert clip["region"] == row["region"] and clip["call_type"] == row["call_type"]
        replay = read_wav(Path(clip["path"]).read_bytes())
        # Chat scales to 95% peak while the CLI writes the decoded level.
        dot = sum(a * b for a, b in zip(actual, replay, strict=True))
        cosine = dot / math.sqrt(sum(a * a for a in actual) * sum(b * b for b in replay))
        assert cosine > .999, cosine
        report = {**CHOICE, "channel": PIN, "model_hash": training["sha256"],
                  "seed": row["seed"], "seconds": len(actual) / 24000,
                  "wav_sha256": hashlib.sha256(wav).hexdigest(), "cosine_to_cli": cosine}
        samples = CHECKPOINT.parent / "samples"
        samples.mkdir(exist_ok=True)
        (samples / "california-caw.wav").write_bytes(wav)
        write(HERE / "request.json", report)
        stage.say(f"HTTP 200, {report['seconds']:.2f} s, CLI cosine {cosine:.6f}")
        print(stage.run.state["CLI replay"]["note"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        check(Path(tmp))
