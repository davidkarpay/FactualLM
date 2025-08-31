"""Temporal parsing utilities for date/time extraction."""
import re
from datetime import datetime
from typing import Optional, Dict, Any
import dateparser


def parse_temporal_expression(text: str, base_date: Optional[datetime] = None) -> Optional[datetime]:
    """
    Parse temporal expressions from text.
    
    Args:
        text: Text containing temporal expression
        base_date: Base date for relative expressions (not used for now)
        
    Returns:
        Parsed datetime or None
    """
    return parse_datetime_with_context(text)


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
    
    # Clean up the input
    datetime_str = datetime_str.strip()
    
    # Skip relative/ambiguous dates for conservative extraction
    relative_terms = ["yesterday", "tomorrow", "last", "next", "today", "now", "recently", "soon"]
    if any(term in datetime_str.lower() for term in relative_terms):
        return None
    
    # Skip vague expressions
    vague_terms = ["someday", "eventually", "later", "earlier", "previously"]
    if any(term in datetime_str.lower() for term in vague_terms):
        return None
    
    try:
        # Use dateparser for robust parsing
        parsed = dateparser.parse(datetime_str, settings={
            'STRICT_PARSING': False,
            'RETURN_AS_TIMEZONE_AWARE': False,
            'DATE_ORDER': 'MDY',  # US date format preference
            'PREFER_DAY_OF_MONTH': 'first'
        })
        
        # Additional validation - reject dates too far in past/future
        if parsed:
            current_year = datetime.now().year
            if parsed.year < 1990 or parsed.year > current_year + 10:
                return None
                
        return parsed
    except Exception:
        return None


def extract_time_expressions(text: str) -> list[Dict[str, Any]]:
    """
    Extract all temporal expressions from text with their spans.
    
    Args:
        text: Input text
        
    Returns:
        List of temporal expressions with spans and parsed values
    """
    expressions = []
    
    # Common temporal patterns
    patterns = [
        # Full datetime patterns
        r'(?:on\s+)?([A-Za-z]+\s+\d{1,2},?\s+\d{4}(?:\s+at\s+\d{1,2}:\d{2}\s*[APM]{0,2})?)',
        # Date-only patterns
        r'(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
        r'(?:on\s+)?(\d{4}-\d{1,2}-\d{1,2})',
        # Time-only patterns
        r'(\d{1,2}:\d{2}\s*[APM]{2})',
        r'(\d{1,2}:\d{2}\s*[ap]\.?m\.?)',
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            temporal_str = match.group(1)
            parsed_dt = parse_datetime_with_context(temporal_str)
            
            if parsed_dt:
                expressions.append({
                    "text": temporal_str,
                    "span_start": match.start(1),
                    "span_end": match.end(1),
                    "parsed_datetime": parsed_dt,
                    "confidence": _calculate_temporal_confidence(temporal_str)
                })
    
    return expressions


def _calculate_temporal_confidence(temporal_str: str) -> float:
    """Calculate confidence score for temporal expression."""
    confidence = 0.5  # Base confidence
    
    # Higher confidence for specific formats
    if re.match(r'\d{4}-\d{2}-\d{2}', temporal_str):  # ISO format
        confidence += 0.3
    elif re.match(r'[A-Za-z]+\s+\d{1,2},\s+\d{4}', temporal_str):  # "March 4, 2024"
        confidence += 0.25
    elif re.match(r'\d{1,2}/\d{1,2}/\d{4}', temporal_str):  # MM/DD/YYYY
        confidence += 0.2
    
    # Higher confidence if includes time
    if re.search(r'\d{1,2}:\d{2}', temporal_str):
        confidence += 0.15
    
    # Higher confidence if includes AM/PM
    if re.search(r'[APM]{2}', temporal_str, re.IGNORECASE):
        confidence += 0.1
    
    return min(confidence, 1.0)