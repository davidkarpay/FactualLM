"""Test fact extraction functionality."""
import pytest

from app.extraction.facts import FactExtractor, extract_charging_facts, extract_relationship_facts


class TestFactExtractor:
    """Test rule-based fact extraction."""
    
    def test_extract_charging_facts(self):
        """Test extraction of charging/legal facts."""
        extractor = FactExtractor()
        text = "The defendant John Smith is hereby charged with theft in the second degree."
        entities = [
            {"type": "PERSON", "value": "John Smith", "span_start": 14, "span_end": 24}
        ]
        
        facts = extractor.extract(text, entities)
        
        charging_facts = [f for f in facts if f["predicate"] == "charged_with"]
        assert len(charging_facts) >= 1
        
        fact = charging_facts[0]
        assert fact["subject_entity"] == "John Smith"
        assert "theft" in fact["object_entity"].lower()
        assert fact["confidence"] > 0.8
    
    def test_extract_filing_facts(self):
        """Test extraction of document filing facts."""
        extractor = FactExtractor()
        text = "Information filed on March 9, 2024 by District Attorney Sarah Johnson."
        entities = [
            {"type": "PERSON", "value": "District Attorney Sarah Johnson", "span_start": 37, "span_end": 67}
        ]
        
        facts = extractor.extract(text, entities)
        
        filing_facts = [f for f in facts if f["predicate"] == "filed_by"]
        assert len(filing_facts) >= 1
        
        fact = filing_facts[0]
        assert "District Attorney Sarah Johnson" in fact["object_entity"]
        assert "march 9, 2024" in fact["attributes"]["date"].lower()
    
    def test_extract_relationship_facts(self):
        """Test extraction of relationship facts."""
        extractor = FactExtractor()
        text = "Attorney Lisa Chen represents defendant John Smith."
        entities = [
            {"type": "PERSON", "value": "Lisa Chen", "span_start": 9, "span_end": 18},
            {"type": "PERSON", "value": "John Smith", "span_start": 40, "span_end": 50}
        ]
        
        facts = extractor.extract(text, entities)
        
        relation_facts = [f for f in facts if f["predicate"] == "represents"]
        assert len(relation_facts) >= 1
        
        fact = relation_facts[0]
        assert fact["subject_entity"] == "Lisa Chen"
        assert fact["object_entity"] == "John Smith"
        assert fact["attributes"]["role"] == "Attorney"
    
    def test_extract_victim_facts(self):
        """Test extraction of victim-related facts."""
        extractor = FactExtractor()
        text = "The victim, Jane Doe, reported that her purse was stolen."
        entities = [
            {"type": "PERSON", "value": "Jane Doe", "span_start": 12, "span_end": 20}
        ]
        
        facts = extractor.extract(text, entities)
        
        victim_facts = [f for f in facts if f["predicate"] == "victim_of"]
        assert len(victim_facts) >= 1
        
        fact = victim_facts[0]
        assert fact["subject_entity"] == "Jane Doe"
        assert "theft" in fact["object_entity"].lower()
        assert "purse" in fact["attributes"]["property_stolen"]
    
    def test_extract_with_provenance(self):
        """Test that extracted facts include provenance information."""
        extractor = FactExtractor()
        text = "John Smith was charged with theft."
        entities = [
            {"type": "PERSON", "value": "John Smith", "span_start": 0, "span_end": 10}
        ]
        document_id = "test_doc.txt"
        
        facts = extractor.extract(text, entities, document_id=document_id)
        
        assert len(facts) >= 1
        fact = facts[0]
        assert len(fact["provenance"]) >= 1
        
        prov = fact["provenance"][0]
        assert prov["document_id"] == document_id
        assert prov["span_start"] >= 0
        assert prov["span_end"] <= len(text)
        assert len(prov["quote"]) <= 300  # Respect 300-char limit
    
    def test_extract_no_facts(self):
        """Test text with no extractable facts."""
        extractor = FactExtractor()
        text = "The weather was nice that day."
        entities = []
        
        facts = extractor.extract(text, entities)
        
        assert facts == []
    
    def test_extract_multiple_facts_same_text(self):
        """Test extracting multiple facts from same text."""
        extractor = FactExtractor()
        text = "District Attorney Sarah Johnson filed charges against defendant John Smith for theft."
        entities = [
            {"type": "PERSON", "value": "Sarah Johnson", "span_start": 18, "span_end": 31},
            {"type": "PERSON", "value": "John Smith", "span_start": 64, "span_end": 74}
        ]
        
        facts = extractor.extract(text, entities)
        
        # Should extract both filing fact and charging fact
        predicates = [f["predicate"] for f in facts]
        assert len(set(predicates)) >= 2  # At least 2 different predicate types


class TestRuleBasedExtraction:
    """Test individual rule-based extraction functions."""
    
    def test_extract_charging_rule(self):
        """Test charging pattern extraction."""
        text = "defendant John Smith is charged with battery"
        entities = [{"type": "PERSON", "value": "John Smith", "span_start": 10, "span_end": 20}]
        
        facts = extract_charging_facts(text, entities)
        
        assert len(facts) >= 1
        fact = facts[0]
        assert fact["predicate"] == "charged_with"
        assert fact["subject_entity"] == "John Smith"
        assert "battery" in fact["object_entity"].lower()
    
    def test_extract_relationship_rule(self):
        """Test relationship pattern extraction."""
        text = "Attorney Lisa Chen represents the defendant"
        entities = [{"type": "PERSON", "value": "Lisa Chen", "span_start": 9, "span_end": 18}]
        
        facts = extract_relationship_facts(text, entities)
        
        assert len(facts) >= 1
        fact = facts[0]
        assert fact["predicate"] == "represents"
        assert fact["subject_entity"] == "Lisa Chen"
    
    def test_confidence_scoring(self):
        """Test that confidence scores are reasonable."""
        text = "John Smith was definitely charged with theft"
        entities = [{"type": "PERSON", "value": "John Smith", "span_start": 0, "span_end": 10}]
        
        facts = extract_charging_facts(text, entities)
        
        assert len(facts) >= 1
        fact = facts[0]
        assert 0.0 <= fact["confidence"] <= 1.0
        assert fact["confidence"] > 0.7  # Should be high confidence for clear pattern