"""Test document hashing functionality."""
import hashlib
from io import BytesIO

import pytest

from app.ingest.hashing import calculate_file_hash, verify_hash


class TestDocumentHashing:
    """Test document hashing for deduplication and integrity."""
    
    def test_sha256_hash_calculation(self, sample_pdf_bytes):
        """Test SHA256 hash calculation for a file."""
        file_obj = BytesIO(sample_pdf_bytes)
        calculated_hash = calculate_file_hash(file_obj)
        expected_hash = hashlib.sha256(sample_pdf_bytes).hexdigest()
        assert calculated_hash == expected_hash
    
    def test_hash_consistency(self, sample_txt_bytes):
        """Test that the same file produces the same hash."""
        file1 = BytesIO(sample_txt_bytes)
        file2 = BytesIO(sample_txt_bytes)
        hash1 = calculate_file_hash(file1)
        hash2 = calculate_file_hash(file2)
        assert hash1 == hash2
    
    def test_different_files_different_hashes(self, sample_pdf_bytes, sample_txt_bytes):
        """Test that different files produce different hashes."""
        pdf_file = BytesIO(sample_pdf_bytes)
        txt_file = BytesIO(sample_txt_bytes)
        pdf_hash = calculate_file_hash(pdf_file)
        txt_hash = calculate_file_hash(txt_file)
        assert pdf_hash != txt_hash
    
    def test_hash_verification_success(self, sample_pdf_bytes):
        """Test successful hash verification."""
        file_obj = BytesIO(sample_pdf_bytes)
        calculated_hash = calculate_file_hash(file_obj)
        file_obj.seek(0)  # Reset file pointer
        assert verify_hash(file_obj, calculated_hash) is True
    
    def test_hash_verification_failure(self, sample_pdf_bytes):
        """Test failed hash verification with wrong hash."""
        file_obj = BytesIO(sample_pdf_bytes)
        wrong_hash = "0" * 64  # Invalid hash
        assert verify_hash(file_obj, wrong_hash) is False
    
    def test_empty_file_hash(self):
        """Test hashing of empty file."""
        empty_file = BytesIO(b"")
        calculated_hash = calculate_file_hash(empty_file)
        # SHA256 of empty string
        expected_hash = hashlib.sha256(b"").hexdigest()
        assert calculated_hash == expected_hash
    
    def test_large_file_streaming_hash(self):
        """Test that large files are hashed in chunks."""
        # Create a 10MB file
        large_data = b"x" * (10 * 1024 * 1024)
        large_file = BytesIO(large_data)
        calculated_hash = calculate_file_hash(large_file)
        expected_hash = hashlib.sha256(large_data).hexdigest()
        assert calculated_hash == expected_hash
    
    def test_hash_format(self, sample_pdf_bytes):
        """Test that hash is in correct format (64 hex characters)."""
        file_obj = BytesIO(sample_pdf_bytes)
        calculated_hash = calculate_file_hash(file_obj)
        assert len(calculated_hash) == 64
        assert all(c in "0123456789abcdef" for c in calculated_hash)
    
    def test_file_position_preserved(self, sample_pdf_bytes):
        """Test that file position is preserved after hashing."""
        file_obj = BytesIO(sample_pdf_bytes)
        file_obj.seek(10)  # Move to position 10
        calculate_file_hash(file_obj)
        # File should be back at position 10
        assert file_obj.tell() == 10

