"""Unit tests for citation validation invariants."""
import pytest

from app.chat.composer import Citation


class TestCitationInvariants:
    """Test citation validation rules."""
    
    def test_citation_quote_length_limit(self):
        """Test that citation quotes are ≤300 characters."""
        # Valid quote
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=50,
            quote="This is a valid quote that is under 300 characters."
        )
        assert citation.validate()
        
        # Quote too long
        long_quote = "x" * 301
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=301,
            quote=long_quote
        )
        assert not citation.validate()
    
    def test_citation_span_bounds(self):
        """Test that citation spans are valid."""
        # Valid span
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=10,
            span_end=50,
            quote="Valid quote"
        )
        assert citation.validate()
        
        # Invalid span (start >= end)
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=50,
            span_end=10,
            quote="Invalid"
        )
        assert not citation.validate()
        
        # Negative span
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=-1,
            span_end=10,
            quote="Negative"
        )
        assert not citation.validate()
    
    def test_citation_page_number(self):
        """Test that page numbers are ≥1."""
        # Valid page
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=10,
            quote="Valid"
        )
        assert citation.validate()
        
        # Invalid page (0)
        citation = Citation(
            document_id="test.pdf",
            page=0,
            span_start=0,
            span_end=10,
            quote="Invalid"
        )
        assert not citation.validate()
        
        # Invalid page (negative)
        citation = Citation(
            document_id="test.pdf",
            page=-1,
            span_start=0,
            span_end=10,
            quote="Invalid"
        )
        assert not citation.validate()
    
    def test_citation_document_id_required(self):
        """Test that document_id is required and non-empty."""
        # Valid document_id
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=10,
            quote="Valid"
        )
        assert citation.validate()
        
        # Empty document_id
        citation = Citation(
            document_id="",
            page=1,
            span_start=0,
            span_end=10,
            quote="Invalid"
        )
        assert not citation.validate()
    
    def test_citation_quote_required(self):
        """Test that quote is required and non-empty."""
        # Valid quote
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=10,
            quote="Valid quote"
        )
        assert citation.validate()
        
        # Empty quote
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=10,
            quote=""
        )
        assert not citation.validate()
    
    def test_citation_to_dict(self):
        """Test citation serialization."""
        citation = Citation(
            document_id="test.pdf",
            page=1,
            span_start=0,
            span_end=10,
            quote="Test quote"
        )
        
        expected = {
            "document_id": "test.pdf",
            "page": 1,
            "span_start": 0,
            "span_end": 10,
            "quote": "Test quote"
        }
        
        assert citation.to_dict() == expected