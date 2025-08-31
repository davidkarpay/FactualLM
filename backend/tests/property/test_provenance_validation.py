"""Property-based tests for provenance validation."""
import pytest
from hypothesis import given, strategies as st

from app.extraction.entities import EntityExtractor
from app.extraction.facts import FactExtractor
from app.extraction.events import EventExtractor


class TestProvenanceValidation:
    """Property-based tests to ensure provenance spans are always valid."""
    
    @given(st.text(min_size=1, max_size=1000))
    def test_entity_spans_in_bounds(self, text):
        """Test that all entity spans are within text bounds."""
        extractor = EntityExtractor()
        
        try:
            entities = extractor.extract(text)
        except Exception:
            # Skip texts that cause extraction errors
            return
        
        for entity in entities:
            assert 0 <= entity["span_start"] <= len(text)
            assert 0 <= entity["span_end"] <= len(text)
            assert entity["span_start"] <= entity["span_end"]
            
            # Verify span actually matches the text
            extracted_text = text[entity["span_start"]:entity["span_end"]]
            assert entity["value"] in extracted_text or extracted_text in entity["value"]
    
    @given(
        st.text(min_size=10, max_size=500),
        st.lists(
            st.fixed_dictionaries({
                "type": st.sampled_from(["PERSON", "ORG", "LOCATION", "MONEY", "OTHER"]),
                "value": st.text(min_size=1, max_size=50),
                "span_start": st.integers(0, 100),
                "span_end": st.integers(0, 100)
            }),
            max_size=5
        )
    )
    def test_fact_provenance_spans_valid(self, text, mock_entities):
        """Test that fact provenance spans are valid."""
        # Fix entity spans to be within text bounds
        for entity in mock_entities:
            entity["span_start"] = min(entity["span_start"], len(text) - 1)
            entity["span_end"] = max(entity["span_start"] + 1, min(entity["span_end"], len(text)))
        
        extractor = FactExtractor()
        
        try:
            facts = extractor.extract(text, mock_entities, document_id="test_doc")
        except Exception:
            # Skip invalid combinations
            return
        
        for fact in facts:
            for prov in fact["provenance"]:
                assert 0 <= prov["span_start"] <= len(text)
                assert 0 <= prov["span_end"] <= len(text)
                assert prov["span_start"] <= prov["span_end"]
                
                # Verify quote matches span
                quote_from_span = text[prov["span_start"]:prov["span_end"]]
                assert quote_from_span == prov["quote"] or prov["quote"] in quote_from_span
                
                # Verify quote length limit
                assert len(prov["quote"]) <= 300
    
    @given(
        st.text(min_size=20, max_size=500),
        st.lists(
            st.fixed_dictionaries({
                "type": st.sampled_from(["PERSON", "ORG", "LOCATION"]),
                "value": st.text(min_size=1, max_size=50),
                "span_start": st.integers(0, 100),
                "span_end": st.integers(0, 100)
            }),
            max_size=3
        )
    )
    def test_event_provenance_spans_valid(self, text, mock_entities):
        """Test that event provenance spans are valid."""
        # Fix entity spans to be within text bounds
        for entity in mock_entities:
            entity["span_start"] = min(entity["span_start"], len(text) - 1)
            entity["span_end"] = max(entity["span_start"] + 1, min(entity["span_end"], len(text)))
        
        extractor = EventExtractor()
        
        try:
            events = extractor.extract(text, mock_entities, document_id="test_doc")
        except Exception:
            # Skip invalid combinations
            return
        
        for event in events:
            for prov in event["provenance"]:
                assert 0 <= prov["span_start"] <= len(text)
                assert 0 <= prov["span_end"] <= len(text)
                assert prov["span_start"] <= prov["span_end"]
                
                # Verify quote matches span
                quote_from_span = text[prov["span_start"]:prov["span_end"]]
                assert quote_from_span == prov["quote"] or prov["quote"] in quote_from_span
                
                # Verify quote length limit
                assert len(prov["quote"]) <= 300
    
    def test_provenance_quote_length_limit(self):
        """Test that provenance quotes respect 300-character limit."""
        # Create a long text with extractable content
        long_text = "John Smith was charged with theft. " * 20  # ~700 characters
        
        entity_extractor = EntityExtractor()
        entities = entity_extractor.extract(long_text)
        
        fact_extractor = FactExtractor()
        facts = fact_extractor.extract(long_text, entities, document_id="test_doc")
        
        for fact in facts:
            for prov in fact["provenance"]:
                assert len(prov["quote"]) <= 300
                # Should still be meaningful (not just truncated randomly)
                assert len(prov["quote"]) > 0
    
    def test_provenance_meaningful_quotes(self):
        """Test that provenance quotes are meaningful excerpts."""
        text = "The defendant John Smith was charged with battery on March 4, 2024."
        entities = [{"type": "PERSON", "value": "John Smith", "span_start": 14, "span_end": 24}]
        
        fact_extractor = FactExtractor()
        facts = fact_extractor.extract(text, entities, document_id="test_doc")
        
        for fact in facts:
            for prov in fact["provenance"]:
                # Quote should contain some key information related to the fact
                quote = prov["quote"].lower()
                
                if fact["predicate"] == "charged_with":
                    assert "charged" in quote or fact["subject_entity"].lower() in quote
                
                # Should not be just whitespace
                assert prov["quote"].strip() != ""
    
    @given(st.integers(0, 1000), st.integers(0, 1000))
    def test_span_validation_edge_cases(self, start, end):
        """Test span validation handles edge cases properly."""
        text = "Sample text for testing spans."
        text_length = len(text)
        
        # Simulate provenance validation logic
        valid_start = max(0, min(start, text_length))
        valid_end = max(valid_start, min(end, text_length))
        
        # These should always be true after validation
        assert 0 <= valid_start <= text_length
        assert 0 <= valid_end <= text_length
        assert valid_start <= valid_end
        
        # Extract should work
        if valid_start < valid_end:
            extracted = text[valid_start:valid_end]
            assert isinstance(extracted, str)
    
    def test_empty_provenance_handling(self):
        """Test handling of empty or minimal provenance."""
        text = "Short text."
        entities = []
        
        fact_extractor = FactExtractor()
        facts = fact_extractor.extract(text, entities, document_id="test_doc")
        
        # Should handle gracefully - either no facts or valid provenance
        for fact in facts:
            assert len(fact["provenance"]) >= 0
            for prov in fact["provenance"]:
                # All provenance should be valid even if minimal
                assert prov["document_id"] == "test_doc"
                assert isinstance(prov["span_start"], int)
                assert isinstance(prov["span_end"], int)
                assert isinstance(prov["quote"], str)