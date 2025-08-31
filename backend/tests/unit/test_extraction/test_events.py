"""Test event extraction functionality."""
import pytest
from datetime import datetime

from app.extraction.events import EventExtractor, extract_temporal_events, parse_datetime_with_context


class TestEventExtractor:
    """Test temporal event extraction."""
    
    def test_extract_incident_events(self):
        """Test extraction of incident events with timestamps."""
        extractor = EventExtractor()
        text = "On March 4, 2024 at 1:43 AM, officers responded to a theft report."
        entities = []
        
        events = extractor.extract(text, entities)
        
        incident_events = [e for e in events if "incident" in e["label"].lower()]
        assert len(incident_events) >= 1
        
        event = incident_events[0]
        assert event["time_start"] == datetime(2024, 3, 4, 1, 43)
        assert "theft" in event["label"].lower()
        assert event["confidence"] > 0.8
    
    def test_extract_filing_events(self):
        """Test extraction of document filing events."""
        extractor = EventExtractor()
        text = "Information filed on March 9, 2024."
        entities = []
        
        events = extractor.extract(text, entities)
        
        filing_events = [e for e in events if "filed" in e["label"].lower()]
        assert len(filing_events) >= 1
        
        event = filing_events[0]
        assert event["time_start"] == datetime(2024, 3, 9)
        assert event["time_end"] is None  # Point-in-time event
        assert "document" in event["label"].lower() or "filing" in event["label"].lower()
    
    def test_extract_communication_events(self):
        """Test extraction of communication events."""
        extractor = EventExtractor()
        text = "Letter sent on April 2, 2024 to the District Attorney."
        entities = []
        
        events = extractor.extract(text, entities)
        
        comm_events = [e for e in events if "sent" in e["label"].lower()]
        assert len(comm_events) >= 1
        
        event = comm_events[0]
        assert event["time_start"] == datetime(2024, 4, 2)
        assert "letter" in event["label"].lower()
    
    def test_extract_events_with_actors(self):
        """Test that events include relevant actors."""
        extractor = EventExtractor()
        text = "Detective Wilson filed the report on March 5, 2024."
        entities = [
            {"type": "PERSON", "value": "Detective Wilson", "span_start": 0, "span_end": 16}
        ]
        
        events = extractor.extract(text, entities)
        
        assert len(events) >= 1
        event = events[0]
        assert "Detective Wilson" in event["actors"]
    
    def test_extract_events_with_location(self):
        """Test that events include location when available."""
        extractor = EventExtractor()
        text = "Incident occurred at 123 Main Street on March 4, 2024."
        entities = [
            {"type": "LOCATION", "value": "123 Main Street", "span_start": 21, "span_end": 36}
        ]
        
        events = extractor.extract(text, entities)
        
        assert len(events) >= 1
        event = events[0]
        assert event["location"] == "123 Main Street"
    
    def test_extract_with_provenance(self):
        """Test that extracted events include provenance information."""
        extractor = EventExtractor()
        text = "The incident happened on March 4, 2024 at 1:43 AM."
        entities = []
        document_id = "test_doc.txt"
        
        events = extractor.extract(text, entities, document_id=document_id)
        
        assert len(events) >= 1
        event = events[0]
        assert len(event["provenance"]) >= 1
        
        prov = event["provenance"][0]
        assert prov["document_id"] == document_id
        assert prov["span_start"] >= 0
        assert prov["span_end"] <= len(text)
        assert len(prov["quote"]) <= 300  # Respect 300-char limit
    
    def test_extract_no_events(self):
        """Test text with no extractable temporal events."""
        extractor = EventExtractor()
        text = "The defendant is tall and has brown hair."
        entities = []
        
        events = extractor.extract(text, entities)
        
        assert events == []
    
    def test_extract_multiple_events(self):
        """Test extracting multiple events from same text."""
        extractor = EventExtractor()
        text = "The incident occurred on March 4, 2024 and the report was filed on March 5, 2024."
        entities = []
        
        events = extractor.extract(text, entities)
        
        # Should extract both incident and filing events
        assert len(events) >= 2
        
        times = [e["time_start"] for e in events]
        assert datetime(2024, 3, 4) in times
        assert datetime(2024, 3, 5) in times


class TestTemporalParsing:
    """Test temporal pattern recognition."""
    
    def test_parse_datetime_full(self):
        """Test parsing full datetime strings."""
        text = "March 4, 2024 at 1:43 AM"
        
        dt = parse_datetime_with_context(text)
        
        assert dt == datetime(2024, 3, 4, 1, 43)
    
    def test_parse_date_only(self):
        """Test parsing date-only strings."""
        text = "March 9, 2024"
        
        dt = parse_datetime_with_context(text)
        
        assert dt == datetime(2024, 3, 9)
    
    def test_parse_relative_dates(self):
        """Test parsing relative date references."""
        # For now, we'll skip relative dates or use conservative extraction
        text = "yesterday"
        
        dt = parse_datetime_with_context(text)
        
        # Should return None for ambiguous dates
        assert dt is None
    
    def test_parse_invalid_dates(self):
        """Test handling of invalid date strings."""
        text = "someday in the future"
        
        dt = parse_datetime_with_context(text)
        
        assert dt is None
    
    def test_parse_various_formats(self):
        """Test parsing different date formats."""
        test_cases = [
            ("03/04/2024", datetime(2024, 3, 4)),
            ("2024-03-04", datetime(2024, 3, 4)),
            ("April 2nd, 2024", datetime(2024, 4, 2)),
            ("Mar 5, 2024", datetime(2024, 3, 5))
        ]
        
        for text, expected in test_cases:
            result = parse_datetime_with_context(text)
            assert result == expected, f"Failed to parse '{text}'"


class TestEventRuleExtraction:
    """Test individual event extraction rules."""
    
    def test_extract_incident_rule(self):
        """Test incident pattern extraction."""
        text = "incident occurred on March 4, 2024 at 1:43 AM"
        entities = []
        
        events = extract_temporal_events(text, entities)
        
        assert len(events) >= 1
        event = events[0]
        assert "incident" in event["label"].lower()
        assert event["time_start"] == datetime(2024, 3, 4, 1, 43)
    
    def test_extract_filing_rule(self):
        """Test filing pattern extraction."""
        text = "charges filed on March 9, 2024"
        entities = []
        
        events = extract_temporal_events(text, entities)
        
        assert len(events) >= 1
        event = events[0]
        assert "filed" in event["label"].lower()
        assert event["time_start"] == datetime(2024, 3, 9)
    
    def test_confidence_scoring(self):
        """Test that confidence scores are reasonable."""
        text = "report was definitely filed on March 5, 2024"
        entities = []
        
        events = extract_temporal_events(text, entities)
        
        assert len(events) >= 1
        event = events[0]
        assert 0.0 <= event["confidence"] <= 1.0
        assert event["confidence"] > 0.7  # Should be high confidence for clear pattern
    
    def test_source_type_assignment(self):
        """Test that events get appropriate source types."""
        extractor = EventExtractor()
        text = "incident occurred on March 4, 2024"
        entities = []
        
        # Test with different source contexts
        events = extractor.extract(text, entities, source_type="STATE_DISCOVERY")
        
        assert len(events) >= 1
        assert events[0]["source_type"] == "STATE_DISCOVERY"