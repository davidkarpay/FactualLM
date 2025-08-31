"""Main extraction orchestrator for facts and events."""
from typing import List, Dict, Any, Optional

from .entities import EntityExtractor
from .facts import FactExtractor
from .events import EventExtractor
from .normalizer import create_entity_aliases, resolve_entity_canonical_form


class ExtractionPipeline:
    """Main pipeline orchestrating entity, fact, and event extraction."""
    
    def __init__(self):
        """Initialize the extraction pipeline."""
        self.entity_extractor = EntityExtractor()
        self.fact_extractor = FactExtractor()
        self.event_extractor = EventExtractor()
    
    def extract_all(self, text: str, document_id: str, source_type: str = "STATE_DISCOVERY") -> Dict[str, Any]:
        """
        Run full extraction pipeline on text.
        
        Args:
            text: Input text to process
            document_id: Document identifier
            source_type: Source type for extracted content
            
        Returns:
            Dictionary containing extracted entities, facts, and events
        """
        # Step 1: Extract entities
        entities = self.entity_extractor.extract(text)
        
        # Step 2: Normalize and canonicalize entities
        canonical_entities = self._canonicalize_entities(entities)
        
        # Step 3: Extract facts using entities
        facts = self.fact_extractor.extract(text, entities, document_id, source_type)
        
        # Step 4: Extract events using entities
        events = self.event_extractor.extract(text, entities, document_id, source_type)
        
        return {
            "entities": canonical_entities,
            "facts": facts,
            "events": events,
            "source_document": document_id,
            "source_type": source_type
        }
    
    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Extract and canonicalize entities from text."""
        entities = self.entity_extractor.extract(text)
        return self._canonicalize_entities(entities)
    
    def extract_facts(self, text: str, entities: List[Dict[str, Any]], 
                     document_id: str, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
        """Extract facts from text using provided entities."""
        return self.fact_extractor.extract(text, entities, document_id, source_type)
    
    def extract_events(self, text: str, entities: List[Dict[str, Any]], 
                      document_id: str, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
        """Extract events from text using provided entities."""
        return self.event_extractor.extract(text, entities, document_id, source_type)
    
    def _canonicalize_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Canonicalize entities by grouping similar ones."""
        if not entities:
            return []
        
        # Group entities by normalized value and type
        entity_groups = create_entity_aliases(entities)
        canonical_entities = []
        
        for normalized_value, entity_group in entity_groups.items():
            if not normalized_value:  # Skip empty normalized values
                continue
                
            try:
                canonical = resolve_entity_canonical_form(entity_group)
                canonical_entities.append(canonical)
            except Exception:
                # If canonicalization fails, keep original entities
                canonical_entities.extend(entity_group)
        
        return canonical_entities