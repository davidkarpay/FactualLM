"""Test MIME type validation for uploaded documents."""
import pytest
from io import BytesIO

from app.ingest.validators import validate_mime_type, get_mime_type


class TestMimeValidation:
    """Test MIME type validation functionality."""
    
    def test_valid_pdf_mime_type(self, sample_pdf_bytes):
        """Test that PDF files are correctly identified."""
        file_obj = BytesIO(sample_pdf_bytes)
        mime_type = get_mime_type(file_obj, "test.pdf")
        assert mime_type == "application/pdf"
        assert validate_mime_type(mime_type) is True
    
    def test_valid_docx_mime_type(self, sample_docx_bytes):
        """Test that DOCX files are correctly identified."""
        file_obj = BytesIO(sample_docx_bytes)
        mime_type = get_mime_type(file_obj, "test.docx")
        assert mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        assert validate_mime_type(mime_type) is True
    
    def test_valid_txt_mime_type(self, sample_txt_bytes):
        """Test that text files are correctly identified."""
        file_obj = BytesIO(sample_txt_bytes)
        mime_type = get_mime_type(file_obj, "test.txt")
        assert mime_type == "text/plain"
        assert validate_mime_type(mime_type) is True
    
    def test_valid_csv_mime_type(self, sample_csv_bytes):
        """Test that CSV files are correctly identified."""
        file_obj = BytesIO(sample_csv_bytes)
        mime_type = get_mime_type(file_obj, "test.csv")
        assert mime_type in ["text/csv", "text/plain"]
        assert validate_mime_type(mime_type) is True
    
    def test_invalid_mime_type(self):
        """Test that invalid MIME types are rejected."""
        invalid_types = [
            "application/x-executable",
            "application/x-msdownload",
            "application/javascript",
            "text/html",
        ]
        for mime_type in invalid_types:
            assert validate_mime_type(mime_type) is False
    
    def test_mime_type_from_extension(self):
        """Test MIME type detection from file extension."""
        test_cases = [
            ("document.pdf", "application/pdf"),
            ("document.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            ("document.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("document.txt", "text/plain"),
            ("document.csv", "text/csv"),
        ]
        for filename, expected_mime in test_cases:
            mime_type = get_mime_type(None, filename)
            assert mime_type == expected_mime
    
    def test_empty_file_handling(self):
        """Test handling of empty files."""
        empty_file = BytesIO(b"")
        with pytest.raises(ValueError, match="Empty file"):
            get_mime_type(empty_file, "empty.pdf")
    
    def test_corrupted_file_handling(self):
        """Test handling of corrupted files."""
        corrupted_file = BytesIO(b"corrupted data that doesn't match any format")
        mime_type = get_mime_type(corrupted_file, "unknown.bin")
        assert validate_mime_type(mime_type) is False

