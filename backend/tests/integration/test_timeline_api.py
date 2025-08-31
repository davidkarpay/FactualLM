"""
Integration tests for /api/v1/timeline with pagination + filters.

Assumptions:
- SQLAlchemy models: Document, Event exist and are wired.
- GET /api/v1/timeline supports:
    page:int=1, limit:int=50, sort:str="time_start.asc",
    source_type in {"STATE_DISCOVERY","INVESTIGATION","DEFENSE_INTERNAL"},
    actor:str (substring match, case-insensitive),
    date_from:str (ISO date or datetime), date_to:str,
    confidence_min:float in [0,1].

Expected response:
{
  "items": [{"id":..., "label":"...", "time_start":"...", "source_type":"...", "confidence":0.9, "provenance":[...]}],
  "total": int,
  "page": int,
  "limit": int
}
"""
from datetime import datetime
from typing import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db
from app.db.models import Document, Event


# --- test DB wiring ----------------------------------------------------------

TEST_DB_URL = "sqlite:///./test_timeline_api.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _override_get_db() -> Iterator:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def _bootstrap_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def seed_data():
    """Seed 5 events across source types & dates."""
    db = TestingSessionLocal()
    try:
        # Documents (filenames should match what the UI shows)
        charging = Document(filename="charging_doc.txt", mime="text/plain", hash_sha256="cdoc",
                            pages=1, source_type="STATE_DISCOVERY", uploaded_at=datetime.utcnow(), meta={})
        police = Document(filename="police_report.txt", mime="text/plain", hash_sha256="preport",
                          pages=1, source_type="STATE_DISCOVERY", uploaded_at=datetime.utcnow(), meta={})
        letter = Document(filename="letter.txt", mime="text/plain", hash_sha256="letter",
                          pages=1, source_type="STATE_DISCOVERY", uploaded_at=datetime.utcnow(), meta={})
        memo = Document(filename="defense_memo.txt", mime="text/plain", hash_sha256="memo",
                        pages=1, source_type="DEFENSE_INTERNAL", uploaded_at=datetime.utcnow(), meta={})
        calllog = Document(filename="call_log.csv", mime="text/csv", hash_sha256="clog",
                           pages=1, source_type="INVESTIGATION", uploaded_at=datetime.utcnow(), meta={})
        db.add_all([charging, police, letter, memo, calllog])
        db.flush()

        # Timeline events (3 canonical + 2 extras)
        e1 = Event(label="Theft Incident",
                   time_start=datetime(2024, 3, 4, 1, 43),
                   actors_json=["John Smith", "Officer Wilson"],
                   location="123 Main St",
                   derived_fact_ids=[],
                   confidence=0.95,
                   source_type="STATE_DISCOVERY",
                   provenance_json=[{"document_id": police.id, "page": 1, "span_start": 150, "span_end": 195,
                                     "quote": "On March 4, 2024 at 1:43 AM, officers …"}])
        e2 = Event(label="Charging Document Filed",
                   time_start=datetime(2024, 3, 9),
                   actors_json=["ASA Morgan"],
                   location=None,
                   derived_fact_ids=[],
                   confidence=0.9,
                   source_type="STATE_DISCOVERY",
                   provenance_json=[{"document_id": charging.id, "page": 1, "span_start": 40, "span_end": 80,
                                     "quote": "Information filed on March 9, 2024"}])
        e3 = Event(label="Letter Sent",
                   time_start=datetime(2024, 4, 2),
                   actors_json=["Attorney Chen"],
                   location=None,
                   derived_fact_ids=[],
                   confidence=0.92,
                   source_type="STATE_DISCOVERY",
                   provenance_json=[{"document_id": letter.id, "page": 1, "span_start": 60, "span_end": 90,
                                     "quote": "sent on April 2, 2024"}])
        # extra events outside filter window / types
        e4 = Event(label="Defense Interview",
                   time_start=datetime(2024, 5, 1, 9, 0),
                   actors_json=["Investigator Lee"],
                   location=None,
                   derived_fact_ids=[],
                   confidence=0.7,
                   source_type="INVESTIGATION",
                   provenance_json=[{"document_id": calllog.id, "page": 1, "span_start": 0, "span_end": 20, "quote": "…"}])
        e5 = Event(label="Internal Memo Drafted",
                   time_start=datetime(2024, 3, 15),
                   actors_json=["Attorney Chen"],
                   location=None,
                   derived_fact_ids=[],
                   confidence=0.6,
                   source_type="DEFENSE_INTERNAL",
                   provenance_json=[{"document_id": memo.id, "page": 1, "span_start": 0, "span_end": 10, "quote": "…"}])

        db.add_all([e1, e2, e3, e4, e5])
        db.commit()
    finally:
        db.close()


# --- helpers -----------------------------------------------------------------

def _assert_page_shape(body: dict, expected_page: int, expected_limit: int):
    assert {"items", "total", "page", "limit"} <= set(body.keys())
    assert body["page"] == expected_page
    assert body["limit"] == expected_limit
    assert isinstance(body["items"], list)
    assert isinstance(body["total"], int)


# --- tests -------------------------------------------------------------------

def test_pagination_returns_stable_order(client: TestClient):
    # page 1, limit 2
    r1 = client.get("/api/v1/timeline", params={"page": 1, "limit": 2, "sort": "time_start.asc"})
    assert r1.status_code == 200, r1.text
    b1 = r1.json()
    _assert_page_shape(b1, 1, 2)
    # first two chronologically: Incident (3/4), Charging (3/9)
    lbls = [it["label"] for it in b1["items"]]
    assert lbls == ["Theft Incident", "Charging Document Filed"]

    # page 2, limit 2 (should bring next two)
    r2 = client.get("/api/v1/timeline", params={"page": 2, "limit": 2, "sort": "time_start.asc"})
    assert r2.status_code == 200, r2.text
    b2 = r2.json()
    _assert_page_shape(b2, 2, 2)
    lbls2 = [it["label"] for it in b2["items"]]
    assert lbls2[0] == "Internal Memo Drafted"


def test_filters_source_and_date_range_and_confidence(client: TestClient):
    # STATE_DISCOVERY only + date range around March–April 2024 + confidence >= 0.9
    params = {
        "source_type": "STATE_DISCOVERY",
        "date_from": "2024-03-01",
        "date_to": "2024-04-05",
        "confidence_min": 0.9,
        "sort": "time_start.asc",
        "page": 1,
        "limit": 10,
    }
    r = client.get("/api/v1/timeline", params=params)
    assert r.status_code == 200, r.text
    b = r.json()
    _assert_page_shape(b, 1, 10)
    labels = [it["label"] for it in b["items"]]
    # expect the 3 canonical STATE_DISCOVERY events in range
    assert labels == ["Theft Incident", "Charging Document Filed", "Letter Sent"]
    # verify provenance shape minimally
    for it in b["items"]:
        assert isinstance(it["provenance"], list) and it["provenance"], "missing provenance"
        p0 = it["provenance"][0]
        assert {"document_id", "page", "span_start", "span_end", "quote"} <= set(p0.keys())


def test_actor_substring_filter_case_insensitive(client: TestClient):
    r = client.get("/api/v1/timeline", params={"actor": "attorney chen", "page": 1, "limit": 50})
    assert r.status_code == 200
    b = r.json()
    labels = [it["label"] for it in b["items"]]
    # Contains Letter Sent and Internal Memo Drafted (both mention Attorney Chen)
    assert "Letter Sent" in labels
    assert "Internal Memo Drafted" in labels