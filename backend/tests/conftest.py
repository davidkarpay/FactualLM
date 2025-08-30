"""Pytest configuration and shared fixtures."""
import hashlib
import io
import tempfile
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Will be imported from app later
# from app.main import app
# from app.db.database import Base, get_db


@pytest.fixture(scope="session")
def test_db_engine():
    """Create a test database engine."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return engine


@pytest.fixture(scope="function")
def db_session(test_db_engine):
    """Create a new database session for each test."""
    # Base.metadata.create_all(bind=test_db_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        # Base.metadata.drop_all(bind=test_db_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    # def override_get_db():
    #     yield db_session
    # app.dependency_overrides[get_db] = override_get_db
    # yield TestClient(app)
    # app.dependency_overrides.clear()
    pass  # Will be implemented when app is created


@pytest.fixture
def sample_pdf_bytes():
    """Create a simple PDF-like bytes object for testing."""
    # Minimal PDF structure
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td (Test Document) Tj ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000274 00000 n
trailer
<< /Size 5 /Root 1 0 R >>
startxref
365
%%EOF"""
    return pdf_content


@pytest.fixture
def sample_docx_bytes():
    """Create a simple DOCX-like bytes object for testing."""
    # This would normally be a proper DOCX file
    # For now, return a placeholder
    return b"PK\x03\x04"  # ZIP file signature (DOCX is a ZIP)


@pytest.fixture
def sample_txt_bytes():
    """Create a simple text file bytes object for testing."""
    return b"This is a test document.\nIt has multiple lines.\nFor testing purposes."


@pytest.fixture
def sample_csv_bytes():
    """Create a simple CSV file bytes object for testing."""
    return b"Date,Actor,Action,Location\n2024-01-15,John Doe,Filed complaint,District Court\n2024-01-20,Jane Smith,Responded,District Court"


@pytest.fixture
def temp_upload_dir():
    """Create a temporary directory for file uploads."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_ocr_result():
    """Mock OCR result for testing."""
    return {
        "text": "This is OCR extracted text from a scanned document.",
        "confidence": 0.95,
        "pages": [
            {
                "page_num": 1,
                "text": "This is OCR extracted text from a scanned document.",
                "bbox": {"x": 0, "y": 0, "width": 612, "height": 792},
            }
        ],
    }


@pytest.fixture
def expected_hash_for_sample_pdf(sample_pdf_bytes):
    """Calculate expected SHA256 hash for sample PDF."""
    return hashlib.sha256(sample_pdf_bytes).hexdigest()


@pytest.fixture
def mock_source_types():
    """Valid source types for documents."""
    return ["STATE_DISCOVERY", "INVESTIGATION", "DEFENSE_INTERNAL"]