"""The promo's generate buttons: a shelf, a queue behind it, and the bounds.

The worker is stood in for at the same seam test_generations.py uses: rows
are claimed and completed the way generate_worker.py does. What matters here
is what a stranger can and cannot make the box do.
"""

import sqlite3

import pytest

from fieldserver.api import demo as demo_api
from fieldserver.app import create_app
from fieldserver.core import schema
from fieldserver.stores import demo
from fieldserver.stores.demo import MAX_WAITING, MENU, SHELF_DEPTH, DemoPool
from fieldserver.stores.generations import REGIONS, REGION_MODEL, GenerationStore


@pytest.fixture
def generations(db_path):
    # The clip directory create_app derives, so the routes serve what the
    # stand-in worker below writes.
    return GenerationStore(db_path, db_path.parent / "generated")


@pytest.fixture
def pool(generations):
    return DemoPool(generations)


def finish(generations, limit=None):
    """Play the worker: complete every queued job, most urgent first."""
    done = 0
    while limit is None or done < limit:
        job = generations.claim_next()
        if job is None:
            break
        ref = generations.allocate_ref()
        generations.path({"storage_ref": ref}).write_bytes(b"RIFF demo")
        generations.complete(job["id"], ref, 3.0, job["model"], 1.0, 200)
        done += 1
    return done


class TestShelf:

    def test_restock_queues_depth_per_item_at_low_priority(self, pool, generations):
        assert pool.restock() == SHELF_DEPTH * len(pool.menu)
        assert pool.restock() == 0
        job = generations.claim_next()
        assert job["source"] == "demo"
        assert job["priority"] == 0

    def test_a_press_takes_a_finished_clip_and_restocks(self, pool, generations):
        pool.restock()
        finish(generations)
        assert pool.shelf()["alarm-call"] == SHELF_DEPTH
        row = pool.take("alarm-call")
        assert row["state"] == "done"
        assert row["served_at"] is not None
        assert row["call_type"] == "alarm call"
        assert pool.shelf()["alarm-call"] == SHELF_DEPTH - 1
        assert pool.restock() == 1

    def test_a_bare_shelf_promotes_the_refill_in_flight(self, pool, generations):
        pool.restock()
        row = pool.take("song")
        assert row["state"] == "queued"
        assert row["priority"] == 1
        assert row["served_at"] is not None
        assert pool.restock() == 1
        # The visitor's job goes before every refill.
        assert generations.claim_next()["id"] == row["id"]

    def test_nothing_in_flight_queues_a_live_job(self, pool, generations):
        row = pool.take("caw")
        assert row["state"] == "queued"
        assert row["model"] == "crowgpt2"
        assert row["call_type"] is None
        assert row["priority"] == 1

    def test_ahead_counts_running_and_more_urgent_queued(self, pool, generations):
        pool.restock()
        generations.claim_next()  # a refill, running
        first = pool.take("call")
        second = pool.take("call")
        assert pool.ahead_of(first) == 1
        assert pool.ahead_of(second) == 2

    def test_chat_does_not_see_demo_rows(self, pool, generations):
        pool.restock()
        generations.request("alarm call")
        assert [r["source"] for r in generations.recent()] == ["chat"]

    def test_prune_drops_served_rows_past_the_window_only(self, pool, generations):
        pool.restock()
        finish(generations)
        taken = pool.take("begging")
        assert pool.prune() == 0
        assert pool.prune(keep_hours=0) == 1
        assert pool.get(taken["id"]) is None
        assert not pool.path(taken).exists()


class TestRoutes:

    def test_the_menu_is_open_and_stocks_the_shelf(self, client, pool):
        response = client.get("/api/demo/menu")
        assert response.status_code == 200
        body = response.get_json()
        assert [i["key"] for i in body["items"]] == list(MENU)
        assert body["shelf"] == {key: 0 for key in pool.menu}
        assert pool.restock() == 0

    def test_a_press_answers_from_the_shelf(self, client, pool, generations):
        pool.restock()
        finish(generations)
        response = client.post("/api/demo/generate/alarm-call")
        assert response.status_code == 200
        body = response.get_json()
        assert body["state"] == "done"
        assert body["clip"] == f"/api/demo/clips/{body['id']}"
        assert isinstance(body["seed"], int)
        clip = client.get(body["clip"])
        assert clip.status_code == 200
        assert clip.mimetype == "audio/wav"
        assert clip.data == b"RIFF demo"

    def test_a_press_on_a_bare_shelf_is_accepted_and_pollable(self, client, generations):
        response = client.post("/api/demo/generate/caw")
        assert response.status_code == 202
        body = response.get_json()
        assert body["state"] == "queued"
        assert body["ahead"] == 0
        polled = client.get(f"/api/demo/generations/{body['id']}")
        assert polled.get_json()["state"] == "queued"
        assert client.get(f"/api/demo/clips/{body['id']}").status_code == 409
        finish(generations)
        polled = client.get(f"/api/demo/generations/{body['id']}").get_json()
        assert polled["state"] == "done"
        assert client.get(polled["clip"]).status_code == 200

    def test_a_failed_job_says_so(self, client, generations):
        body = client.post("/api/demo/generate/caw").get_json()
        generations.fail(generations.claim_next()["id"], "no checkpoint")
        polled = client.get(f"/api/demo/generations/{body['id']}").get_json()
        assert polled["state"] == "failed"
        assert polled["error"] == "generation failed"

    def test_off_menu_is_404(self, client):
        assert client.post("/api/demo/generate/screech").status_code == 404

    def test_unserved_shelf_rows_are_not_addressable(self, client, pool, generations):
        pool.restock()
        finish(generations)
        unserved = [r for r in _all(generations) if r["served_at"] is None][0]
        assert client.get(f"/api/demo/generations/{unserved['id']}").status_code == 404
        assert client.get(f"/api/demo/clips/{unserved['id']}").status_code == 404

    def test_chat_rows_are_not_addressable(self, client, generations):
        row = generations.request("alarm call")
        assert client.get(f"/api/demo/generations/{row['id']}").status_code == 404

    def test_presses_are_rationed_per_address(self, db_path, monkeypatch):
        monkeypatch.setattr(demo_api, "PRESSES_PER_HOUR", 2)
        fresh = create_app(db_path).test_client()
        assert fresh.post("/api/demo/generate/caw").status_code == 202
        assert fresh.post("/api/demo/generate/caw").status_code == 202
        assert fresh.post("/api/demo/generate/caw").status_code == 429

    def test_too_many_live_jobs_is_503_until_a_shelf_has_clips(self, client, generations):
        for _ in range(MAX_WAITING):
            assert client.post("/api/demo/generate/caw").status_code == 202
        assert client.post("/api/demo/generate/caw").status_code == 503
        finish(generations, limit=MAX_WAITING + SHELF_DEPTH)
        # The caw shelf has clips again; the first live jobs are done too.
        assert client.post("/api/demo/generate/caw").status_code in (200, 202)

    def test_cors_names_the_promo_origins_only(self, client):
        allowed = client.get("/api/demo/menu", headers={"Origin": "https://crowgpt.org"})
        assert allowed.headers["Access-Control-Allow-Origin"] == "https://crowgpt.org"
        other = client.get("/api/demo/menu", headers={"Origin": "https://evil.example"})
        assert "Access-Control-Allow-Origin" not in other.headers
        health = client.get("/api/health", headers={"Origin": "https://crowgpt.org"})
        assert "Access-Control-Allow-Origin" not in health.headers
        preflight = client.options("/api/demo/generate/caw",
                                   headers={"Origin": "https://crowgpt.org"})
        assert preflight.status_code in (200, 204)
        assert "POST" in preflight.headers["Access-Control-Allow-Methods"]


def _all(generations):
    with generations._connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM generations")]


class TestRegionalCaws:
    @pytest.fixture
    def checkpoint(self, monkeypatch, tmp_path):
        path = tmp_path / "model.pt"
        monkeypatch.setattr(demo, "REGION_CHECKPOINT", path)
        return path

    def test_legacy_installation_keeps_five_choices(self, checkpoint, db_path, generations):
        client = create_app(db_path).test_client()
        menu = client.get("/api/demo/menu").get_json()
        assert len(menu["items"]) == 5 and menu["regions"] == []
        assert set(menu["shelf"]) == set(MENU)
        assert client.post("/api/demo/generate/caw-interior-west").status_code == 404
        assert all(row["region"] is None for row in _all(generations))

    def test_six_choices_each_get_a_distinct_shelf(self, checkpoint, db_path, generations):
        checkpoint.touch()
        client = create_app(db_path).test_client()
        pool = DemoPool(generations)
        menu = client.get("/api/demo/menu").get_json()
        assert [item["key"] for item in menu["items"]] == list(MENU)
        assert len(menu["regions"]) == 6
        assert [item["region"] for item in menu["regions"]] == list(REGIONS)
        assert len(_all(generations)) == 11 * SHELF_DEPTH
        for key in ("caw-utah", "caw-unknown", "alarm-call-interior-west"):
            assert client.post("/api/demo/generate/" + key).status_code == 404

        # Promote a pending refill, with arbitrary form fields unable to change it.
        response = client.post("/api/demo/generate/caw-interior-west",
                               data={"region": "South", "call_type": "alarm call"})
        assert response.status_code == 202
        job = response.get_json()
        assert job["region"] == "Interior West" and job["call_type"] is None
        assert job["model"] == REGION_MODEL
        assert len(_all(generations)) == 11 * SHELF_DEPTH + 1
        finish(generations, limit=1)
        ready = client.get(f"/api/demo/generations/{job['id']}").get_json()
        assert ready["region"] == job["region"] and ready["state"] == "done"
        finish(generations)
        expected = {key: SHELF_DEPTH for key in pool.menu}
        assert pool.shelf() == expected
        # In reverse order so taking the oldest regional clip would fail.
        for item in reversed(menu["regions"]):
            response = client.post("/api/demo/generate/" + item["key"])
            assert response.status_code == 200
            assert response.get_json()["region"] == item["region"]
            expected[item["key"]] -= 1
            assert pool.shelf() == expected
        assert "region" not in client.post("/api/demo/generate/caw").get_json()

    def test_region_is_required_and_demo_only(self, generations):
        for model, source, call_type, region in (
            (REGION_MODEL, "chat", None, "California"),
            (REGION_MODEL, "demo", None, None),
            (REGION_MODEL, "demo", None, "unknown"),
            (REGION_MODEL, "demo", "alarm call", "South"),
            ("crowgpt2", "demo", None, "California"),
            ("model-calltype", "demo", "call", "Northeast"),
        ):
            with pytest.raises(ValueError):
                generations.request(call_type, model=model, source=source, region=region)
        assert not _all(generations)

    def test_existing_caw_survives_upgrade(self, tmp_path):
        db = tmp_path / "old.db"
        schema.upgrade_to(db, "0047_scan_place_names")
        with sqlite3.connect(db) as conn:
            conn.execute("INSERT INTO generations (model, seed, state, created_at, source, priority)"
                         " VALUES ('crowgpt2', 42, 'queued', '2026-12-19', 'demo', 0)")
        schema.upgrade(db)
        pool = DemoPool(GenerationStore(db, tmp_path / "generated"))
        job = pool.take("caw")
        assert job["region"] is None and job["seed"] == 42 and job["priority"] == 1


class TestUsage:
    """Every press is counted and kept, and no address is."""

    def report(self, client, operator, days=30):
        return client.get(f"/api/fleet/demo-usage?days={days}", headers=operator.headers).get_json()

    def test_the_report_needs_an_operator(self, client, enroll):
        assert client.get("/api/fleet/demo-usage").status_code == 401
        assert client.get("/api/fleet/demo-usage", headers=enroll().headers).status_code == 403

    def test_presses_are_counted_by_item_and_outcome(self, client, generations, pool, operator):
        pool.restock()
        finish(generations)
        for key in ("alarm-call", "alarm-call", "alarm-call", "caw"):
            client.post(f"/api/demo/generate/{key}")
        body = self.report(client, operator)
        (day,) = body["days"]
        assert day["items"] == {"alarm-call": 3, "caw": 1}
        # The shelf holds SHELF_DEPTH finished clips an item; the press after
        # them is handed a refill that is still generating.
        assert day["outcomes"] == {"shelf": SHELF_DEPTH + 1, "waited": 3 - SHELF_DEPTH}
        assert day["visitors"] == 1
        assert [press["item"] for press in body["recent"]] == ["caw"] + ["alarm-call"] * 3
        assert body["since"] is not None and set(body["shelf"]) == set(pool.menu)

    def test_a_press_turned_away_is_counted_and_asks_for_nothing(self, client, monkeypatch,
                                                                 db_path, operator):
        monkeypatch.setattr(demo_api, "PRESSES_PER_HOUR", 1)
        fresh = create_app(db_path).test_client()
        fresh.post("/api/demo/generate/caw")
        assert fresh.post("/api/demo/generate/song").status_code == 429
        (day,) = self.report(fresh, operator)["days"]
        assert day["outcomes"] == {"waited": 1, "rate_limited": 1}
        assert day["items"] == {"caw": 1}

    def test_no_address_is_kept_and_a_day_closes_behind_itself(self, db_path, app):
        from datetime import datetime, timezone

        from fieldserver.stores.demo_usage import SHELF, DemoUsage

        usage = DemoUsage(db_path)
        monday = datetime(2026, 11, 23, 12, tzinfo=timezone.utc)
        tuesday = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        for address in ("203.0.113.7", "203.0.113.7", "203.0.113.8"):
            usage.record("caw", SHELF, address, now=monday)
        usage.record("caw", SHELF, "203.0.113.7", now=tuesday)
        with usage._connect() as conn:
            stored = [tuple(row) for row in conn.execute("SELECT * FROM demo_presses")]
            salts = [row[0] for row in conn.execute("SELECT day FROM demo_press_salts")]
        assert "203.0.113" not in repr(stored)
        # Monday's salt went when Tuesday began, so its marks are now only marks.
        assert salts == ["2026-11-24"]
        report = usage.report(days=7, now=tuesday)
        assert [(day["day"], day["visitors"]) for day in report["days"]] == [
            ("2026-11-23", 2), ("2026-11-24", 1)]
        marks = [press["visitor"] for press in report["recent"]]
        assert marks[0] not in marks[1:], "one address must not be followable across days"

    def test_refusals_stop_being_written_at_a_ceiling(self, db_path, app, monkeypatch):
        from fieldserver.stores import demo_usage

        monkeypatch.setattr(demo_usage, "REFUSALS_KEPT_PER_DAY", 2)
        usage = demo_usage.DemoUsage(db_path)
        for _ in range(5):
            usage.record("caw", demo_usage.RATE_LIMITED, "203.0.113.7")
        usage.record("caw", demo_usage.SHELF, "203.0.113.7")
        (day,) = usage.report()["days"]
        assert day["outcomes"] == {"rate_limited": 2, "shelf": 1}

