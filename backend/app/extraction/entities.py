"""Entity extraction using spaCy NER with normalization."""
import re
import spacy
from typing import List, Dict, Any, Optional


# Load spaCy model (we'll use en_core_web_sm for NER)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # Fallback if model not installed
    nlp = None


class EntityExtractor:
    """Extract entities from text using spaCy NER."""
    
    def __init__(self):
        """Initialize the entity extractor."""
        if nlp is None:
            raise RuntimeError("spaCy model 'en_core_web_sm' not found. Install with: python -m spacy download en_core_web_sm")
        self.nlp = nlp
    
    def extract(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract entities from text.
        
        Args:
            text: Input text to extract entities from
            
        Returns:
            List of entity dictionaries with type, value, span_start, span_end
        """
        if not text.strip():
            return []
        
        doc = self.nlp(text)
        entities = []
        
        for ent in doc.ents:
            entity_type = self._map_spacy_label(ent.label_)
            if entity_type:
                entities.append({
                    "type": entity_type,
                    "value": ent.text,
                    "span_start": ent.start_char,
                    "span_end": ent.end_char,
                    "normalized": normalize_entity_value(ent.text)
                })
        
        return entities
    
    def _map_spacy_label(self, spacy_label: str) -> Optional[str]:
        """
        Map spaCy entity labels to our entity types.
        
        Args:
            spacy_label: spaCy NER label
            
        Returns:
            Our entity type or None if not mapped
        """
        mapping = {
            "PERSON": "PERSON",
            "ORG": "ORG", 
            "GPE": "LOCATION",  # Geopolitical entity
            "LOC": "LOCATION",
            "MONEY": "MONEY",
            "FACILITY": "LOCATION",
            "FAC": "LOCATION"
        }
        return mapping.get(spacy_label, "OTHER")


def normalize_entity_value(value: str) -> str:
    """
    Normalize entity value for canonicalization.
    
    Args:
        value: Original entity value
        
    Returns:
        Normalized entity value (lowercase, no punctuation, normalized whitespace)
    """
    if not value:
        return ""
    
    # Case folding
    normalized = value.lower()
    
    # Remove punctuation (keep letters, numbers, spaces)
    normalized = re.sub(r'[^\w\s]', ' ', normalized)
    
    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    return normalized


def create_canonical_entity(entities: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Create canonical entity from list of similar entities.
    
    Args:
        entities: List of entity dictionaries with same normalized value
        
    Returns:
        Canonical entity with aliases
    """
    if not entities:
        raise ValueError("Cannot create canonical entity from empty list")
    
    # Group by type - don't merge different types
    entities_by_type = {}
    for entity in entities:
        entity_type = entity["type"]
        if entity_type not in entities_by_type:
            entities_by_type[entity_type] = []
        entities_by_type[entity_type].append(entity)
    
    # For now, handle one type at a time
    # In practice, this would be called separately for each type
    entity_type = entities[0]["type"]
    typed_entities = [e for e in entities if e["type"] == entity_type]
    
    # Choose canonical form - prefer longest/most complete version
    canonical_value = max(typed_entities, key=lambda e: len(e["value"]))["value"]
    
    # Create unique aliases (deduplicate by value)
    unique_values = {}
    for entity in typed_entities:
        unique_values[entity["value"]] = entity
    
    aliases = list(unique_values.values())
    
    return {
        "type": entity_type,
        "value": canonical_value,
        "aliases": aliases,
        "normalized": entities[0]["normalized"]
    }