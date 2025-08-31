"""
Demo smoke tests to verify the API is operational for demos.

These tests ensure:
1. Timeline endpoint returns proper pagination format
2. Chat endpoint returns grounded answers with citations
3. Health endpoint is operational
"""
import pytest
from fastapi.testclient import TestClient
from typing import Iterator
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db
from app.db.models import Document, Event, Passage, Fact


# Test database setup
TEST_DB_URL = "sqlite:///./test_demo_smoke.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _override_get_db() -> Iterator:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    """Setup test database."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = _override_get_db
    
    # Seed minimal demo data
    db = TestingSessionLocal()
    try:
        # Create a document
        doc = Document(
            id="charging_doc_001",
            filename="charging_document.pdf",
            mime="application/pdf",
            hash_sha256="hash_charging",
            pages=3,
            source_type="STATE_DISCOVERY",
            uploaded_at=datetime.utcnow(),
            meta={}
        )
        db.add(doc)
        
        # Create a passage with canonical quote
        passage = Passage(
            id="passage_001",
            document_id=doc.id,
            page=1,
            span_start=100,
            span_end=250,
            text="The defendant was charged with theft on March 9, 2024. The alleged incident occurred at 123 Main Street.",
            embedding_ada002=[0.1] * 1536,  # Mock embedding
            meta={}
        )
        db.add(passage)
        
        # Create an event
        event = Event(
            label="Charging Document Filed",
            time_start=datetime(2024, 3, 9),
            actors_json=["ASA Morgan"],
            location="Court House",
            derived_fact_ids=[],
            confidence=0.95,
            source_type="STATE_DISCOVERY",
            provenance_json=[{
                "document_id": doc.id,
                "page": 1,
                "span_start": 100,
                "span_end": 250,
                "quote": "The defendant was charged with theft on March 9, 2024"
            }]
        )
        db.add(event)
        
        # Create a fact
        fact = Fact(
            claim="Defendant charged with theft",
            confidence=0.9,
            reasoning="Extracted from charging document",
            provenance_json=[{
                "document_id": doc.id,
                "page": 1,
                "span_start": 100,
                "span_end": 150,
                "quote": "The defendant was charged with theft"
            }]
        )
        db.add(fact)
        
        db.commit()
    finally:
        db.close()
    
    yield
    
    # Cleanup
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    """Test client fixture."""
    return TestClient(app)


def test_health_endpoint(client: TestClient):
    """Test that health endpoint returns 200."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_timeline_pagination_format(client: TestClient):
    """Test timeline endpoint returns correct pagination format."""
    response = client.get("/api/v1/timeline", params={"page": 1, "limit": 1})
    assert response.status_code == 200
    
    data = response.json()
    
    # Check required fields
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "limit" in data
    
    # Check types
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)
    assert data["page"] == 1
    assert data["limit"] == 1
    
    # Check we have at least one event
    assert data["total"] >= 1
    assert len(data["items"]) <= 1  # Respects limit
    
    # Check event structure if present
    if data["items"]:
        event = data["items"][0]
        assert "id" in event
        assert "label" in event
        assert "time_start" in event
        assert "source_type" in event
        assert "confidence" in event
        assert "provenance" in event


def test_chat_canonical_query(client: TestClient):
    """Test chat endpoint with a canonical query returns citations."""
    request_data = {
        "query": "When was the defendant charged with theft?",
        "k": 1  # Minimum 1 citation required
    }
    
    response = client.post("/api/v1/chat", json=request_data)
    assert response.status_code == 200
    
    data = response.json()
    
    # Check required fields
    assert "answer" in data
    assert "citations" in data
    assert "reasoning_graph" in data
    
    # Check types
    assert isinstance(data["answer"], str)
    assert isinstance(data["citations"], list)
    assert isinstance(data["reasoning_graph"], dict)
    
    # Should have at least one citation
    assert len(data["citations"]) >= 1
    
    # Check citation structure
    citation = data["citations"][0]
    assert "document_id" in citation
    assert "page" in citation
    assert "span_start" in citation
    assert "span_end" in citation
    assert "quote" in citation
    
    # Check reasoning graph structure
    graph = data["reasoning_graph"]
    assert "nodes" in graph
    assert "edges" in graph
    assert isinstance(graph["nodes"], list)
    assert isinstance(graph["edges"], list)


def test_chat_refuses_without_evidence(client: TestClient):
    """Test chat endpoint refuses to answer without sufficient evidence."""
    request_data = {
        "query": "What happened in December 2025?",  # No data for this
        "k": 2  # Requires 2 citations
    }
    
    response = client.post("/api/v1/chat", json=request_data)
    
    # Could return 200 with refusal or 422 for insufficient evidence
    if response.status_code == 200:
        data = response.json()
        # Should indicate insufficient evidence in answer
        assert "insufficient" in data["answer"].lower() or \
               "cannot" in data["answer"].lower() or \
               len(data["citations"]) < 2


def test_api_root(client: TestClient):
    """Test API root returns operational status."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"