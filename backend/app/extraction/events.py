"""Event extraction with temporal parsing."""
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
import dateparser


class EventExtractor:
    """Extract temporal events from text."""
    
    def __init__(self):
        """Initialize the event extractor."""
        pass
    
    def extract(self, text: str, entities: List[Dict[str, Any]], 
               document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
        """
        Extract temporal events from text.
        
        Args:
            text: Input text to extract events from
            entities: List of extracted entities
            document_id: Document identifier for provenance
            source_type: Source type for events
            
        Returns:
            List of event dictionaries
        """
        if not text.strip():
            return []
        
        events = []
        events.extend(extract_temporal_events(text, entities, document_id, source_type))
        return events


def extract_temporal_events(text: str, entities: List[Dict[str, Any]], 
                           document_id: Optional[str] = None, source_type: str = "STATE_DISCOVERY") -> List[Dict[str, Any]]:
    """
    Extract events with temporal information.
    
    Args:
        text: Input text
        entities: Extracted entities
        document_id: Document ID for provenance
        source_type: Source type for events
        
    Returns:
        List of extracted events
    """
    events = []
    
    # Define event patterns with their labels
    event_patterns = [
        # Incident patterns
        {
            "pattern": r'(?:incident|crime)\s+occurred\s+(?:at|on)\s+([^.]+?)(?:\s+at\s+([^.]+?))?(?:\.|,|$)',
            "label": "Incident",
            "confidence": 0.9
        },
        {
            "pattern": r'(?:On|on)\s+([A-Za-z0-9,\s]+?)\s+at\s+([0-9:APM\s]+),?\s+(?:officers\s+)?(?:responded|arrived)',
            "label": "Police Response",
            "confidence": 0.85
        },
        # Filing patterns
        {
            "pattern": r'(?:Information|charges|complaint|report)\s+filed\s+(?:on\s+)?([A-Za-z0-9,\s]+?)(?:\.|,|$)',
            "label": "Document Filed",
            "confidence": 0.88
        },
        # Communication patterns
        {
            "pattern": r'(?:letter|email|communication)\s+sent\s+(?:on\s+)?([A-Za-z0-9,\s]+?)(?:\.|,|$)',
            "label": "Communication Sent",
            "confidence": 0.80
        },
        {
            "pattern": r'(?:sent|mailed)\s+(?:on\s+)?([A-Za-z0-9,\s]+?)(?:\.|,|$)',
            "label": "Document Sent",
            "confidence": 0.75
        },
        # General temporal patterns
        {
            "pattern": r'(?:happened|occurred)\s+(?:on\s+)?([A-Za-z0-9,\s]+?)(?:\s+at\s+([0-9:APM\s]+?))?(?:\.|,|$)',
            "label": "Event",
            "confidence": 0.70
        }
    ]
    
    for pattern_info in event_patterns:
        pattern = pattern_info["pattern"]
        label = pattern_info["label"]
        base_confidence = pattern_info["confidence"]
        
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            # Extract date and time
            date_part = match.group(1).strip()
            time_part = match.group(2).strip() if len(match.groups()) > 1 and match.group(2) else None
            
            # Combine date and time for parsing
            datetime_str = date_part
            if time_part:
                datetime_str = f"{date_part} {time_part}"
            
            # Parse the datetime
            parsed_dt = parse_datetime_with_context(datetime_str)
            if parsed_dt:
                # Extract actors from nearby entities
                actors = _extract_event_actors(text, match.start(), match.end(), entities)
                
                # Extract location from nearby entities
                location = _extract_event_location(text, match.start(), match.end(), entities)
                
                # Create provenance
                provenance = _create_event_provenance(text, match.start(), match.end(), document_id)
                
                event = {
                    "label": label,
                    "time_start": parsed_dt,
                    "time_end": None,  # Most events are point-in-time
                    "actors": actors,
                    "location": location,
                    "derived_fact_ids": [],
                    "confidence": base_confidence,
                    "source_type": source_type,
                    "provenance": [provenance] if provenance else []
                }
                events.append(event)
    
    return events


def parse_datetime_with_context(datetime_str: str) -> Optional[datetime]:
    """
    Parse datetime string with context awareness.
    
    Args:
        datetime_str: String containing date/time information
        
    Returns:
        Parsed datetime or None if unparseable
    """
    if not datetime_str or not datetime_str.strip():
        return None
    
    # Skip relative/ambiguous dates for now
    relative_terms = ["yesterday", "tomorrow", "last", "next", "today", "now"]
    if any(term in datetime_str.lower() for term in relative_terms):
        return None
    
    try:
        # Use dateparser for robust parsing
        parsed = dateparser.parse(datetime_str, settings={
            'STRICT_PARSING': True,
            'RETURN_AS_TIMEZONE_AWARE': False,
            'DATE_ORDER': 'MDY'  # US date format preference
        })
        return parsed
    except Exception:
        return None


def _extract_event_actors(text: str, event_start: int, event_end: int, 
                         entities: List[Dict[str, Any]]) -> List[str]:
    """Extract actors (people) relevant to the event."""
    actors = []
    
    # Look for person entities in surrounding context (±100 characters)
    context_start = max(0, event_start - 100)
    context_end = min(len(text), event_end + 100)
    
    for entity in entities:
        if entity["type"] == "PERSON":
            entity_start = entity["span_start"]
            entity_end = entity["span_end"]
            
            # Check if entity is within context window
            if (context_start <= entity_start <= context_end or 
                context_start <= entity_end <= context_end):
                actors.append(entity["value"])
    
    return actors


def _extract_event_location(text: str, event_start: int, event_end: int, 
                           entities: List[Dict[str, Any]]) -> Optional[str]:
    """Extract location relevant to the event."""
    # Look for location entities in surrounding context (±50 characters)
    context_start = max(0, event_start - 50)
    context_end = min(len(text), event_end + 50)
    
    for entity in entities:
        if entity["type"] == "LOCATION":
            entity_start = entity["span_start"]
            entity_end = entity["span_end"]
            
            # Check if entity is within context window
            if (context_start <= entity_start <= context_end or 
                context_start <= entity_end <= context_end):
                return entity["value"]
    
    return None


def _create_event_provenance(text: str, span_start: int, span_end: int, 
                            document_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """Create provenance information for an event."""
    if document_id is None:
        return None
    
    # Expand context slightly for better quotes
    context_start = max(0, span_start - 30)
    context_end = min(len(text), span_end + 30)
    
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