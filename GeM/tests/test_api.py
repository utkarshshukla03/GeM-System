"""API endpoint tests."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.collectors.sample_collector import SampleCollector
from app.services.sync_service import SyncService


def _seed(recording_notifier):
    SyncService(collector=SampleCollector(), notifier=recording_notifier).sync_tenders()


def test_health():
    client = TestClient(create_app())
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["collector_source"] == "sample"


def test_list_and_filter_tenders(recording_notifier):
    _seed(recording_notifier)
    client = TestClient(create_app())

    resp = client.get("/tenders")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 4
    assert len(data["items"]) == 4

    # Search filter — "chiller" matches the chiller tender title and the AMC
    # tender description ("...air conditioning and chillers.").
    resp = client.get("/tenders", params={"search": "chiller"})
    assert resp.json()["total"] == 2

    # A more specific search matches a single tender.
    resp = client.get("/tenders", params={"search": "walk-in cooler"})
    assert resp.json()["total"] == 1


def test_get_single_tender_and_404(recording_notifier):
    _seed(recording_notifier)
    client = TestClient(create_app())

    listing = client.get("/tenders").json()
    tid = listing["items"][0]["id"]
    resp = client.get(f"/tenders/{tid}")
    assert resp.status_code == 200
    assert resp.json()["id"] == tid

    assert client.get("/tenders/999999").status_code == 404


def test_new_endpoint(recording_notifier):
    _seed(recording_notifier)
    client = TestClient(create_app())
    resp = client.get("/tenders/new")
    assert resp.status_code == 200
    assert resp.json()["total"] == 4
