"""Test entity extraction functionality."""
import pytest

from app.extraction.entities import EntityExtractor, normalize_entity_value, create_canonical_entity


class TestEntityExtractor:
    """Test spaCy-based entity extraction."""
    
    def test_extract_persons(self):
        """Test extraction of PERSON entities."""
        extractor = EntityExtractor()
        text = "John Smith was charged by District Attorney Sarah Johnson."
        
        entities = extractor.extract(text)
        
        person_entities = [e for e in entities if e["type"] == "PERSON"]
        assert len(person_entities) >= 2
        
        names = [e["value"] for e in person_entities]
        assert "John Smith" in names
        assert "Sarah Johnson" in names
    
    def test_extract_organizations(self):
        """Test extraction of ORG entities."""
        extractor = EntityExtractor()
        text = "The FBI investigated the case filed by the District Attorney's Office."
        
        entities = extractor.extract(text)
        
        org_entities = [e for e in entities if e["type"] == "ORG"]
        assert len(org_entities) >= 1
        
        names = [e["value"] for e in org_entities]
        assert any("FBI" in name for name in names)
    
    def test_extract_locations(self):
        """Test extraction of LOCATION entities."""
        extractor = EntityExtractor()
        text = "The incident occurred at 123 Main Street, Los Angeles, CA."
        
        entities = extractor.extract(text)
        
        location_entities = [e for e in entities if e["type"] == "LOCATION"]
        assert len(location_entities) >= 1
        
        locations = [e["value"] for e in location_entities]
        assert any("Los Angeles" in loc for loc in locations)
    
    def test_extract_money(self):
        """Test extraction of MONEY entities."""
        extractor = EntityExtractor()
        text = "The defendant stole $500 from the victim."
        
        entities = extractor.extract(text)
        
        money_entities = [e for e in entities if e["type"] == "MONEY"]
        assert len(money_entities) >= 1
        
        amounts = [e["value"] for e in money_entities]
        assert any("500" in amount for amount in amounts)
    
    def test_extract_with_spans(self):
        """Test that extracted entities include correct spans."""
        extractor = EntityExtractor()
        text = "John Smith was arrested."
        
        entities = extractor.extract(text)
        
        john_entity = next(e for e in entities if "John Smith" in e["value"])
        assert john_entity["span_start"] == 0
        assert john_entity["span_end"] == 10
        assert text[john_entity["span_start"]:john_entity["span_end"]] == "John Smith"
    
    def test_empty_text(self):
        """Test handling of empty text."""
        extractor = EntityExtractor()
        
        entities = extractor.extract("")
        
        assert entities == []
    
    def test_no_entities_text(self):
        """Test text with no recognizable entities."""
        extractor = EntityExtractor()
        text = "The incident happened yesterday."
        
        entities = extractor.extract(text)
        
        # May have some entities but should not crash
        assert isinstance(entities, list)


class TestEntityNormalization:
    """Test entity value normalization."""
    
    def test_normalize_case_folding(self):
        """Test case folding normalization."""
        assert normalize_entity_value("John SMITH") == "john smith"
        assert normalize_entity_value("FBI") == "fbi"
    
    def test_normalize_punctuation_stripping(self):
        """Test punctuation removal."""
        assert normalize_entity_value("John Smith, Jr.") == "john smith jr"
        assert normalize_entity_value("U.S.A.") == "u s a"
        assert normalize_entity_value("Smith & Associates") == "smith associates"
    
    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        assert normalize_entity_value("  John   Smith  ") == "john smith"
        assert normalize_entity_value("John\tSmith\n") == "john smith"
    
    def test_normalize_empty_string(self):
        """Test normalization of empty or whitespace-only strings."""
        assert normalize_entity_value("") == ""
        assert normalize_entity_value("   ") == ""
        assert normalize_entity_value("\t\n") == ""


class TestCanonicalEntity:
    """Test entity canonicalization logic."""
    
    def test_create_canonical_simple(self):
        """Test creating canonical entity for exact match."""
        entities = [
            {"type": "PERSON", "value": "John Smith", "normalized": "john smith"},
            {"type": "PERSON", "value": "John Smith", "normalized": "john smith"}
        ]
        
        canonical = create_canonical_entity(entities)
        
        assert canonical["type"] == "PERSON"
        assert canonical["value"] == "John Smith"  # Keep original case
        assert len(canonical["aliases"]) == 1
    
    def test_create_canonical_variations(self):
        """Test creating canonical entity with variations."""
        entities = [
            {"type": "PERSON", "value": "John Smith", "normalized": "john smith"},
            {"type": "PERSON", "value": "J. Smith", "normalized": "j smith"},
            {"type": "PERSON", "value": "John SMITH", "normalized": "john smith"}
        ]
        
        canonical = create_canonical_entity(entities)
        
        assert canonical["type"] == "PERSON"
        assert canonical["value"] in ["John Smith", "John SMITH"]  # Most common full form
        assert len(canonical["aliases"]) == 3
        
        alias_values = [alias["value"] for alias in canonical["aliases"]]
        assert "J. Smith" in alias_values
    
    def test_create_canonical_different_types(self):
        """Test that entities of different types don't get merged."""
        entities = [
            {"type": "PERSON", "value": "Smith", "normalized": "smith"},
            {"type": "ORG", "value": "Smith Corp", "normalized": "smith corp"}
        ]
        
        # Should create separate canonicals for each type
        person_entities = [e for e in entities if e["type"] == "PERSON"]
        org_entities = [e for e in entities if e["type"] == "ORG"]
        
        person_canonical = create_canonical_entity(person_entities)
        org_canonical = create_canonical_entity(org_entities)
        
        assert person_canonical["type"] == "PERSON"
        assert org_canonical["type"] == "ORG"
        assert person_canonical["value"] != org_canonical["value"]