"""Entity normalization and canonicalization utilities."""
import re
from typing import List, Dict, Any, Optional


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


def create_entity_aliases(entities: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Group entities by normalized value to create alias groups.
    
    Args:
        entities: List of entity dictionaries
        
    Returns:
        Dictionary mapping normalized values to lists of entity variants
    """
    aliases = {}
    
    for entity in entities:
        if "normalized" not in entity:
            entity["normalized"] = normalize_entity_value(entity["value"])
        
        normalized = entity["normalized"]
        if normalized not in aliases:
            aliases[normalized] = []
        aliases[normalized].append(entity)
    
    return aliases


def resolve_entity_canonical_form(entity_group: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Resolve canonical form for a group of similar entities.
    
    Args:
        entity_group: List of similar entities
        
    Returns:
        Canonical entity representation
    """
    if not entity_group:
        raise ValueError("Cannot resolve canonical form for empty entity group")
    
    # Group by entity type - don't merge different types
    by_type = {}
    for entity in entity_group:
        entity_type = entity["type"]
        if entity_type not in by_type:
            by_type[entity_type] = []
        by_type[entity_type].append(entity)
    
    # Handle each type separately
    canonical_entities = []
    
    for entity_type, typed_entities in by_type.items():
        # Choose canonical value - prefer longest/most complete version
        canonical_entity = max(typed_entities, key=lambda e: len(e["value"]))
        canonical_value = canonical_entity["value"]
        
        # Create unique aliases list
        unique_aliases = {}
        for entity in typed_entities:
            unique_aliases[entity["value"]] = entity
        
        canonical = {
            "type": entity_type,
            "value": canonical_value,
            "normalized": typed_entities[0]["normalized"],
            "aliases": list(unique_aliases.values()),
            "confidence": _calculate_canonicalization_confidence(typed_entities)
        }
        
        canonical_entities.append(canonical)
    
    # For now, return the first canonical (in practice, this would handle multiple types)
    return canonical_entities[0]


def _calculate_canonicalization_confidence(entities: List[Dict[str, Any]]) -> float:
    """Calculate confidence score for entity canonicalization."""
    if len(entities) == 1:
        return 0.9  # High confidence for single entity
    
    # Check consistency of entity types
    types = set(e["type"] for e in entities)
    if len(types) > 1:
        return 0.3  # Low confidence for mixed types
    
    # Check variation in entity values
    values = [e["value"] for e in entities]
    unique_values = set(values)
    
    if len(unique_values) == 1:
        return 0.95  # Very high confidence for exact matches
    
    # Check similarity of values
    similarity_score = _calculate_string_similarity(values)
    return max(0.4, min(0.85, 0.4 + similarity_score * 0.45))


def _calculate_string_similarity(values: List[str]) -> float:
    """Calculate similarity score for list of strings."""
    if len(values) < 2:
        return 1.0
    
    # Simple similarity based on common words
    all_words = set()
    for value in values:
        words = set(value.lower().split())
        all_words.update(words)
    
    if not all_words:
        return 0.0
    
    # Calculate Jaccard similarity
    similarities = []
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            words1 = set(values[i].lower().split())
            words2 = set(values[j].lower().split())
            
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            
            similarity = intersection / union if union > 0 else 0.0
            similarities.append(similarity)
    
    return sum(similarities) / len(similarities) if similarities else 0.0


def apply_alias_mapping(entity_value: str, alias_map: Dict[str, str]) -> str:
    """
    Apply manual alias mapping to entity value.
    
    Args:
        entity_value: Original entity value
        alias_map: Dictionary mapping aliases to canonical forms
        
    Returns:
        Canonical form or original value if no mapping found
    """
    normalized_input = normalize_entity_value(entity_value)
    
    # Check direct mapping
    if normalized_input in alias_map:
        return alias_map[normalized_input]
    
    # Check partial matches
    for alias, canonical in alias_map.items():
        if alias in normalized_input or normalized_input in alias:
            return canonical
    
    return entity_value  # Return original if no mapping found