"""Integration tests for the complete document ingestion flow."""
import hashlib
import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

# These will be imported from the actual implementation
# from app.main import app
# from app.db.models import Document, Passage


class TestIngestFlow:
    """Test the complete document ingestion pipeline."""
    
    def test_ingest_pdf_document(self, client, sample_pdf_bytes, mock_source_types):
        """Test ingesting a PDF document end-to-end."""
        # Upload document
        response = client.post(
            "/ingest",
            files={"file": ("test.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "document_id" in data
        document_id = data["document_id"]
        
        # Verify document was created
        doc_response = client.get(f"/documents/{document_id}")
        assert doc_response.status_code == 200
        doc_data = doc_response.json()
        
        assert doc_data["filename"] == "test.pdf"
        assert doc_data["mime"] == "application/pdf"
        assert doc_data["source_type"] == "STATE_DISCOVERY"
        assert doc_data["hash_sha256"] == hashlib.sha256(sample_pdf_bytes).hexdigest()
        
        # Verify passages were created
        passages_response = client.get(f"/passages?document_id={document_id}")
        assert passages_response.status_code == 200
        passages = passages_response.json()
        
        assert len(passages) > 0
        assert all(p["document_id"] == document_id for p in passages)
        assert all("text" in p for p in passages)
        assert all("page" in p for p in passages)
    
    def test_ingest_txt_document(self, client, sample_txt_bytes):
        """Test ingesting a plain text document."""
        response = client.post(
            "/ingest",
            files={"file": ("test.txt", BytesIO(sample_txt_bytes), "text/plain")},
            data={"source_type": "INVESTIGATION"}
        )
        
        assert response.status_code == 200
        data = response.json()
        document_id = data["document_id"]
        
        # Check passages
        passages_response = client.get(f"/passages?document_id={document_id}")
        passages = passages_response.json()
        
        assert len(passages) > 0
        # Text document should preserve original content
        full_text = "".join(p["text"] for p in passages)
        assert sample_txt_bytes.decode("utf-8") in full_text
    
    def test_ingest_csv_document(self, client, sample_csv_bytes):
        """Test ingesting a CSV document."""
        response = client.post(
            "/ingest",
            files={"file": ("test.csv", BytesIO(sample_csv_bytes), "text/csv")},
            data={"source_type": "DEFENSE_INTERNAL"}
        )
        
        assert response.status_code == 200
        data = response.json()
        document_id = data["document_id"]
        
        # Verify structured data is preserved
        passages_response = client.get(f"/passages?document_id={document_id}")
        passages = passages_response.json()
        
        assert len(passages) > 0
        # Check that CSV content is preserved
        combined_text = " ".join(p["text"] for p in passages)
        assert "John Doe" in combined_text
        assert "Filed complaint" in combined_text
    
    def test_duplicate_document_detection(self, client, sample_pdf_bytes):
        """Test that duplicate documents are detected."""
        # Upload first time
        response1 = client.post(
            "/ingest",
            files={"file": ("test1.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        assert response1.status_code == 200
        doc_id1 = response1.json()["document_id"]
        
        # Upload same content with different name
        response2 = client.post(
            "/ingest",
            files={"file": ("test2.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        
        # Should either return same document or indicate duplicate
        assert response2.status_code in [200, 409]
        if response2.status_code == 200:
            doc_id2 = response2.json()["document_id"]
            assert doc_id2 == doc_id1  # Same document
        else:
            assert "duplicate" in response2.json()["detail"].lower()
    
    def test_invalid_source_type(self, client, sample_pdf_bytes):
        """Test that invalid source types are rejected."""
        response = client.post(
            "/ingest",
            files={"file": ("test.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
            data={"source_type": "INVALID_TYPE"}
        )
        
        assert response.status_code == 422
        assert "source_type" in response.json()["detail"][0]["loc"]
    
    def test_invalid_mime_type(self, client):
        """Test that invalid file types are rejected."""
        exe_bytes = b"MZ"  # EXE file signature
        response = client.post(
            "/ingest",
            files={"file": ("test.exe", BytesIO(exe_bytes), "application/x-msdownload")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        
        assert response.status_code == 415
        assert "file type" in response.json()["detail"].lower()
    
    def test_large_file_handling(self, client):
        """Test handling of large files."""
        # Create a 50MB file (just under limit)
        large_data = b"x" * (50 * 1024 * 1024)
        response = client.post(
            "/ingest",
            files={"file": ("large.txt", BytesIO(large_data), "text/plain")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        
        assert response.status_code == 200
        
        # Try file over limit (101MB)
        too_large = b"x" * (101 * 1024 * 1024)
        response = client.post(
            "/ingest",
            files={"file": ("toolarge.txt", BytesIO(too_large), "text/plain")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        
        assert response.status_code == 413
        assert "too large" in response.json()["detail"].lower()
    
    def test_deterministic_passage_generation(self, client, sample_pdf_bytes):
        """Test that passage generation is deterministic."""
        # Upload same document twice
        passages_sets = []
        
        for i in range(2):
            response = client.post(
                "/ingest",
                files={"file": (f"test{i}.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
                data={"source_type": "STATE_DISCOVERY"}
            )
            doc_id = response.json()["document_id"]
            
            passages_response = client.get(f"/passages?document_id={doc_id}")
            passages = passages_response.json()
            passages_sets.append(passages)
        
        # Compare passages (should be identical)
        assert len(passages_sets[0]) == len(passages_sets[1])
        for p1, p2 in zip(passages_sets[0], passages_sets[1]):
            assert p1["text"] == p2["text"]
            assert p1["page"] == p2["page"]
            assert p1["span_start"] == p2["span_start"]
            assert p1["span_end"] == p2["span_end"]
    
    def test_passage_search(self, client, sample_txt_bytes):
        """Test searching passages."""
        # Ingest document
        response = client.post(
            "/ingest",
            files={"file": ("test.txt", BytesIO(sample_txt_bytes), "text/plain")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        doc_id = response.json()["document_id"]
        
        # Search passages
        search_response = client.get(f"/passages?document_id={doc_id}&q=test")
        assert search_response.status_code == 200
        results = search_response.json()
        
        assert len(results) > 0
        assert all("test" in p["text"].lower() for p in results)
    
    def test_metadata_extraction(self, client, sample_pdf_bytes):
        """Test that document metadata is extracted."""
        response = client.post(
            "/ingest",
            files={"file": ("test.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
            data={"source_type": "STATE_DISCOVERY"}
        )
        doc_id = response.json()["document_id"]
        
        doc_response = client.get(f"/documents/{doc_id}")
        doc_data = doc_response.json()
        
        assert "meta" in doc_data
        meta = doc_data["meta"]
        
        # PDF should have page count
        assert "pages" in doc_data
        assert doc_data["pages"] > 0
        
        # Should have upload timestamp
        assert "uploaded_at" in doc_data
    
    def test_concurrent_uploads(self, client, sample_pdf_bytes, sample_txt_bytes):
        """Test handling concurrent document uploads."""
        import concurrent.futures
        
        def upload_document(file_bytes, filename, mime_type):
            return client.post(
                "/ingest",
                files={"file": (filename, BytesIO(file_bytes), mime_type)},
                data={"source_type": "STATE_DISCOVERY"}
            )
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(upload_document, sample_pdf_bytes, f"test{i}.pdf", "application/pdf")
                for i in range(5)
            ]
            futures.extend([
                executor.submit(upload_document, sample_txt_bytes, f"test{i}.txt", "text/plain")
                for i in range(5)
            ])
            
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All uploads should succeed
        assert all(r.status_code == 200 for r in results)
        
        # All should have unique or properly deduplicated IDs
        doc_ids = [r.json()["document_id"] for r in results]
        assert len(doc_ids) == 10


# Mock client fixture for testing
@pytest.fixture
def client():
    """Mock test client."""
    # This will be replaced with actual FastAPI test client
    raise NotImplementedError("Test client not yet implemented")