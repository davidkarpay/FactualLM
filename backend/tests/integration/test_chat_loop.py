"""Integration tests for chat functionality."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db
from tests.fixtures.setup_test_data import setup_chat_test_data


# Create test database
TEST_DATABASE_URL = "sqlite:///./test_chat.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def client():
    """Create test client with test database."""
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Override database dependency
    app.dependency_overrides[get_db] = override_get_db
    
    # Set up test data
    db = TestingSessionLocal()
    try:
        setup_chat_test_data(db)
    finally:
        db.close()
    
    return TestClient(app)


def _load_golden() -> list[dict]:
    """Load golden test data."""
    fp = Path(__file__).parent.parent / "fixtures" / "golden" / "chat.json"
    assert fp.exists(), f"Missing golden file: {fp}"
    with fp.open("r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and data, "Golden chat.json must be a non-empty list"
    return data


def _assert_citation_shape(c):
    """Assert citation has correct shape."""
    required = {"document_id", "page", "span_start", "span_end", "quote"}
    assert required.issubset(c.keys()), f"citation missing keys: {required - set(c.keys())}"
    assert isinstance(c["document_id"], str) and c["document_id"], "document_id must be str"
    assert isinstance(c["page"], int) and c["page"] >= 1, "page must be int >= 1"
    assert isinstance(c["span_start"], int) and c["span_start"] >= 0
    assert isinstance(c["span_end"], int) and c["span_end"] >= c["span_start"]
    assert isinstance(c["quote"], str) and 0 < len(c["quote"]) <= 300, "quote must be 1..300 chars"


def _assert_graph_shape(g):
    """Assert reasoning graph has correct shape."""
    assert isinstance(g, dict), "reasoning_graph must be an object"
    assert "nodes" in g and "edges" in g, "graph must have nodes and edges"
    nodes, edges = g["nodes"], g["edges"]
    assert isinstance(nodes, list) and nodes, "graph needs at least one node"
    assert isinstance(edges, list) and edges, "graph needs at least one edge"
    allowed_types = {"passage", "fact", "event"}
    ids = set()
    for n in nodes:
        assert {"id", "type", "label"} <= set(n.keys()), "node requires id, type, label"
        assert n["type"] in allowed_types, f"node.type {n['type']} not in {allowed_types}"
        assert isinstance(n["id"], str) and n["id"], "node.id must be non-empty"
        ids.add(n["id"])
    for e in edges:
        assert {"from", "to"} <= set(e.keys()), "edge requires from and to"
        assert e["from"] in ids and e["to"] in ids, "edge endpoints must reference existing node ids"


@pytest.mark.integration
@pytest.mark.parametrize("entry", _load_golden())
def test_chat_returns_grounded_answers(client: TestClient, entry: dict):
    """
    For each golden query:
      - Calls /api/v1/chat
      - Asserts exact answer text
      - Requires >=1 well-formed citation
      - Validates reasoning graph structure
    """
    payload = {"query": entry["query"], "k": 4}
    res = client.post("/api/v1/chat", json=payload)
    assert res.status_code == 200, res.text

    body = res.json()
    # 1) Exact answer string
    assert body.get("answer") == entry["answer"]

    # 2) Citations present & shaped
    cits = body.get("citations", [])
    assert isinstance(cits, list) and len(cits) >= 1, "must return at least one citation"
    for c in cits:
        _assert_citation_shape(c)

    # 3) Reasoning graph is valid
    _assert_graph_shape(body.get("reasoning_graph", {}))


def test_chat_refuses_when_unsupported(client: TestClient):
    """
    Negative case: If no support is found, enforce refusal.
    """
    res = client.post("/api/v1/chat", json={"query": "Who was the judge?", "k": 4})
    assert res.status_code == 200, res.text
    body = res.json()
    # Refusal contract: either explicit refusal string or a structured flag
    assert isinstance(body.get("answer"), str) and "cannot answer" in body["answer"].lower()
    assert body.get("citations") in ([], None)