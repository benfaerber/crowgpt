"""Exercise the complete listening API in a disposable database only."""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def check(payload_path):
    payload = json.loads(payload_path.read_text())
    clips = Path(payload["clip_dir"])
    with TemporaryDirectory(prefix="0626-listen-") as temp:
        db = Path(temp) / "field.db"
        os.environ["FIELD_DB"] = str(db)
        os.environ["FIELD_OPERATOR_TOKEN"] = secrets.token_urlsafe()
        from fieldserver.app import create_app
        from fieldserver.core.paths import PROJECT_ROOT

        client = create_app(db_path=db).test_client()
        subprocess.run([sys.executable, str(PROJECT_ROOT / "tools/register_pool.py"),
                        str(payload_path), "--db", str(db)], check=True, capture_output=True)
        assert client.get("/listen/").status_code == 200
        session = client.post("/api/operator/session", json={
            "operator_token": os.environ["FIELD_OPERATOR_TOKEN"]})
        assert session.status_code == 201
        headers = {"Authorization": "Bearer " + session.json["device_token"]}
        root = "/api/listening/pools"
        pools = client.get(root, headers=headers).json
        assert len(pools) == 1 and pools[0]["name"] == payload["name"]
        route = f"{root}/{pools[0]['id']}"
        assert client.get(route + "/dose").status_code in (401, 403)
        dose = client.get(route + "/dose", headers=headers).json
        assert len(dose["trials"]) == 24
        assert "spec" not in dose["pool"]
        checked = set()
        for t in dose["trials"]:
            assert not {"facts", "first_arm", "second_arm"}.intersection(t)
            for k in ("first_clip", "second_clip", "anchor_clip"):
                name = t[k]
                if name in checked:
                    continue
                reply = client.get(f"{route}/clips/{name}", headers=headers)
                assert reply.status_code == 200 and reply.mimetype == "audio/wav"
                assert reply.data == (clips / name).read_bytes()
                reply.close()
                checked.add(name)
        assert len(checked) == 66
        # Test resumption and reveal in an isolated app. No live answer requests.
        for i, t in enumerate(dose["trials"]):
            if i in (0, 1, 23):
                assert client.get(route + "/results", headers=headers).status_code == 409
                remaining = client.get(route + "/dose", headers=headers).json["trials"]
                assert remaining == dose["trials"][i:]
            response = client.post(f"/api/listening/trials/{t['id']}/answer",
                                   headers=headers, json={"grade": 0})
            assert response.status_code == 201
        result = client.get(route + "/results", headers=headers)
        assert result.status_code == 200 and len(result.json["rows"]) == 24
        assert client.get(route + "/dose", headers=headers).json["trials"] == []
        print("Scratch API passed all 66 WAV downloads, resumption and reveal at 24.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
