"""Fact extraction using rule-based templates."""
import re
from typing import List, Dict, Any, Optional


class FactExtractor:
    """Extract facts from text using rule-based patterns."""
    
    def __init__(self):
        """Initialize the fact extractor."""
        pass
    
    def extract(self, text: str, entities: List[Dict[str, Any]], 
               document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
        """
        Extract facts from text using entities.
        
        Args:
            text: Input text to extract facts from
            entities: List of extracted entities
            document_id: Document identifier for provenance
            source_type: Source type for facts
            
        Returns:
            List of fact dictionaries
        """
        if not text.strip():
            return []
        
        facts = []
        
        # Apply different extraction rules
        facts.extend(extract_charging_facts(text, entities, document_id, source_type))
        facts.extend(extract_filing_facts(text, entities, document_id, source_type))
        facts.extend(extract_relationship_facts(text, entities, document_id, source_type))
        facts.extend(extract_victim_facts(text, entities, document_id, source_type))
        
        return facts


def extract_charging_facts(text: str, entities: List[Dict[str, Any]], 
                          document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
    """
    Extract charging-related facts.
    
    Pattern: "[defendant/person] [is/was] charged with [offense]"
    """
    facts = []
    
    # Charging patterns
    patterns = [
        r'(?:defendant\s+)?([A-Z][a-zA-Z\s]+?)\s+(?:is|was)\s+(?:hereby\s+)?charged\s+with\s+(.+?)(?:\.|,|$)',
        r'([A-Z][a-zA-Z\s]+?)\s+(?:is|was)\s+charged\s+with\s+(.+?)(?:\.|,|$)',
        r'charges?\s+(?:against|filed against)\s+([A-Z][a-zA-Z\s]+?)(?:\s+for\s+(.+?))?(?:\.|,|$)'
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            subject_name = match.group(1).strip()
            offense = match.group(2).strip() if len(match.groups()) > 1 else "unspecified offense"
            
            # Find matching entity
            subject_entity = _find_person_entity(subject_name, entities)
            if subject_entity:
                provenance = _create_provenance(text, match.start(), match.end(), document_id)
                
                fact = {
                    "predicate": "charged_with",
                    "subject_entity": subject_entity["value"],
                    "object_entity": offense,
                    "attributes": {},
                    "confidence": 0.9,
                    "source_type": source_type,
                    "created_via": "EXTRACTOR",
                    "provenance": [provenance] if provenance else []
                }
                facts.append(fact)
    
    return facts


def extract_filing_facts(text: str, entities: List[Dict[str, Any]], 
                        document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
    """
    Extract document filing facts.
    
    Pattern: "[document] filed [date] by [person]"
    """
    facts = []
    
    patterns = [
        r'([A-Za-z\s]+?)\s+filed\s+(?:on\s+)?([A-Za-z0-9,\s]+?)\s+by\s+([A-Z][a-zA-Z\s]+?)(?:\.|,|$)',
        r'filed\s+(?:on\s+)?([A-Za-z0-9,\s]+?)\s+by\s+([A-Z][a-zA-Z\s]+?)(?:\.|,|$)'
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match.groups()) == 3:
                document_type, date_str, filer_name = match.groups()
            else:
                document_type = "Document"
                date_str, filer_name = match.groups()
            
            filer_entity = _find_person_entity(filer_name.strip(), entities)
            if filer_entity:
                provenance = _create_provenance(text, match.start(), match.end(), document_id)
                
                fact = {
                    "predicate": "filed_by",
                    "subject_entity": document_type.strip(),
                    "object_entity": filer_entity["value"],
                    "attributes": {"date": date_str.strip()},
                    "confidence": 0.85,
                    "source_type": source_type,
                    "created_via": "EXTRACTOR",
                    "provenance": [provenance] if provenance else []
                }
                facts.append(fact)
    
    return facts


def extract_relationship_facts(text: str, entities: List[Dict[str, Any]], 
                              document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
    """
    Extract relationship facts.
    
    Pattern: "[title] [person] represents [person]"
    """
    facts = []
    
    patterns = [
        r'(?:Attorney\s+)?([A-Z][a-zA-Z\s]+?)\s+represents\s+(?:(?:the\s+)?defendant\s+)?([A-Z][a-zA-Z\s]+?)(?:\.|,|$)',
        r'Attorney\s+for\s+([A-Z][a-zA-Z\s]+?)(?:\.|,|$)'
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match.groups()) == 2:
                attorney_name, client_name = match.groups()
                client_name = client_name.strip()
            else:
                # "Attorney for X" pattern
                attorney_name = None
                client_name = match.group(1).strip()
                # Look for attorney name in nearby text
                before_text = text[:match.start()]
                attorney_match = re.search(r'([A-Z][a-zA-Z\s]+?)\s+(?:Attorney for)', before_text)
                if attorney_match:
                    attorney_name = attorney_match.group(1)
            
            if attorney_name:
                attorney_entity = _find_person_entity(attorney_name.strip(), entities)
                client_entity = _find_person_entity(client_name, entities)
                
                if attorney_entity:
                    provenance = _create_provenance(text, match.start(), match.end(), document_id)
                    
                    fact = {
                        "predicate": "represents",
                        "subject_entity": attorney_entity["value"],
                        "object_entity": client_entity["value"] if client_entity else client_name,
                        "attributes": {"role": "Attorney"},
                        "confidence": 0.88,
                        "source_type": source_type,
                        "created_via": "EXTRACTOR",
                        "provenance": [provenance] if provenance else []
                    }
                    facts.append(fact)
    
    return facts


def extract_victim_facts(text: str, entities: List[Dict[str, Any]], 
                        document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
    """
    Extract victim-related facts.
    
    Pattern: "victim [name] reported [crime/property]"
    """
    facts = []
    
    patterns = [
        r'(?:The\s+)?victim,?\s+([A-Z][a-zA-Z\s]+?),?\s+reported\s+that\s+(?:her|his|their)\s+([a-zA-Z\s]+?)\s+was\s+(stolen|taken|damaged)(?:\.|,|$)',
        r'([A-Z][a-zA-Z\s]+?)\s+reported\s+(?:a\s+)?([a-zA-Z\s]+?)(?:\.|,|$)'
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            victim_name = match.group(1).strip()
            if len(match.groups()) >= 3:
                property_stolen = match.group(2).strip()
                crime_type = "theft"  # inferred from "stolen/taken"
            else:
                property_stolen = match.group(2).strip()
                crime_type = "theft"  # default assumption
            
            victim_entity = _find_person_entity(victim_name, entities)
            if victim_entity:
                provenance = _create_provenance(text, match.start(), match.end(), document_id)
                
                fact = {
                    "predicate": "victim_of",
                    "subject_entity": victim_entity["value"],
                    "object_entity": crime_type,
                    "attributes": {"property_stolen": property_stolen},
                    "confidence": 0.82,
                    "source_type": source_type,
                    "created_via": "EXTRACTOR",
                    "provenance": [provenance] if provenance else []
                }
                facts.append(fact)
    
    return facts


def _find_person_entity(name: str, entities: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Find matching person entity by name."""
    for entity in entities:
        if entity["type"] == "PERSON" and name.lower() in entity["value"].lower():
            return entity
        if entity["type"] == "PERSON" and entity["value"].lower() in name.lower():
            return entity
    return None


def _create_provenance(text: str, span_start: int, span_end: int, 
                      document_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """Create provenance information for a text span."""
    if document_id is None:
        return None
    
    # Expand context slightly for better quotes
    context_start = max(0, span_start - 20)
    context_end = min(len(text), span_end + 20)
    
    quote = text[context_start:context_end].strip()
    
    # Ensure quote doesn't exceed 300 characters
    if len(quote) > 300:
        quote = quote[:297] + "..."
    
    return {
        "document_id": document_id,
        "page": 1,  # Default for now
        "span_start": context_start,
        "span_end": context_end,
        "quote": quote
    }