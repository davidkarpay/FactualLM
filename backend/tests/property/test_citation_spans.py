"""Property tests for citation span bounds validation."""
import pytest
from hypothesis import given, strategies as st, assume

from app.chat.composer import Citation


class TestCitationSpanProperties:
    """Property-based tests for citation span validation."""
    
    @given(
        document_id=st.text(min_size=1, max_size=100),
        page=st.integers(min_value=1, max_value=1000),
        span_start=st.integers(min_value=0, max_value=10000),
        span_end=st.integers(min_value=0, max_value=10000),
        quote=st.text(min_size=1, max_size=300)
    )
    def test_valid_citation_always_validates(self, document_id, page, span_start, span_end, quote):
        """Property: valid citations always pass validation."""
        assume(span_start < span_end)  # Ensure valid span ordering
        assume(len(quote) <= 300)      # Ensure quote length constraint
        
        citation = Citation(
            document_id=document_id,
            page=page,
            span_start=span_start,
            span_end=span_end,
            quote=quote
        )
        
        assert citation.validate()
    
    @given(
        text=st.text(min_size=1, max_size=1000),
        span_start=st.integers(min_value=0, max_value=999),
        span_end=st.integers(min_value=1, max_value=1000)
    )
    def test_span_extraction_equals_quote(self, text, span_start, span_end):
        """Property: extracted span equals quote (after normalization)."""
        assume(span_start < span_end)
        assume(span_start < len(text))
        assume(span_end <= len(text))
        
        extracted = text[span_start:span_end]
        assume(len(extracted) > 0)  # Non-empty extraction
        assume(len(extracted) <= 300)  # Within quote limit
        
        citation = Citation(
            document_id="test.txt",
            page=1,
            span_start=span_start,
            span_end=span_end,
            quote=extracted
        )
        
        assert citation.validate()
        assert citation.quote == extracted
    
    @given(
        span_start=st.integers(),
        span_end=st.integers()
    )
    def test_invalid_spans_never_validate(self, span_start, span_end):
        """Property: invalid spans never pass validation."""
        assume(span_start >= span_end or span_start < 0 or span_end < 0)
        
        citation = Citation(
            document_id="test.txt",
            page=1,
            span_start=span_start,
            span_end=span_end,
            quote="test"
        )
        
        assert not citation.validate()
    
    @given(
        quote_length=st.integers(min_value=301, max_value=1000)
    )
    def test_oversized_quotes_never_validate(self, quote_length):
        """Property: quotes >300 chars never pass validation."""
        long_quote = "x" * quote_length
        
        citation = Citation(
            document_id="test.txt",
            page=1,
            span_start=0,
            span_end=quote_length,
            quote=long_quote
        )
        
        assert not citation.validate()
    
    @given(
        page=st.integers(max_value=0)
    )
    def test_invalid_page_numbers_never_validate(self, page):
        """Property: page numbers ≤0 never pass validation."""
        citation = Citation(
            document_id="test.txt",
            page=page,
            span_start=0,
            span_end=10,
            quote="test"
        )
        
        assert not citation.validate()
    
    @given(
        document_id=st.one_of(st.just(""), st.none())
    )
    def test_empty_document_id_never_validates(self, document_id):
        """Property: empty/null document_id never passes validation."""
        citation = Citation(
            document_id=document_id or "",  # Handle None case
            page=1,
            span_start=0,
            span_end=10,
            quote="test"
        )
        
        assert not citation.validate()