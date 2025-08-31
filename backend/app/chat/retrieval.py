"""Retrieval layer for passages, facts, and events."""
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from app.db.database import get_db
from app.db.models import Document, Passage, Entity, Fact, Event


class ChatRetriever:
    """
    Retrieval system for chat functionality.
    
    Provides unified access to passages, facts, and events with
    scoring and ranking for relevance to user queries.
    """
    
    def __init__(self, db: Session = None):
        """
        Initialize retriever with database session.
        
        Args:
            db: Database session (optional, will create if not provided)
        """
        self.db = db or next(get_db())
    
    def retrieve_passages(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Retrieve passages relevant to query.
        
        Args:
            query: User query
            limit: Maximum number of passages to return
        
        Returns:
            List of passage dictionaries with relevance scores
        """
        # Simple text matching for now (can be enhanced with semantic search)
        query_terms = self._extract_query_terms(query)
        
        # Build query conditions
        conditions = []
        for term in query_terms:
            conditions.append(Passage.text.ilike(f"%{term}%"))
        
        if not conditions:
            # Fallback: return recent passages
            passages = (
                self.db.query(Passage)
                .order_by(Passage.id.desc())
                .limit(limit)
                .all()
            )
        else:
            # Score by term frequency
            passages = (
                self.db.query(Passage)
                .filter(or_(*conditions))
                .order_by(Passage.id.desc())  # Simple ordering for now
                .limit(limit)
                .all()
            )
        
        # Convert to dictionaries with scores
        results = []
        for passage in passages:
            score = self._score_passage(passage, query_terms)
            results.append({
                "id": passage.id,
                "document_id": passage.document_id,
                "page": passage.page,
                "span_start": passage.span_start,
                "span_end": passage.span_end,
                "text": passage.text,
                "score": score
            })
        
        # Sort by score (descending)
        results.sort(key=lambda x: x["score"], reverse=True)
        
        return results[:limit]
    
    def get_facts_for_passages(self, passage_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Get facts related to given passages.
        
        Args:
            passage_ids: List of passage IDs
        
        Returns:
            List of fact dictionaries
        """
        if not passage_ids:
            return []
        
        # Get document IDs for the passages
        doc_ids = (
            self.db.query(Passage.document_id)
            .filter(Passage.id.in_(passage_ids))
            .distinct()
            .all()
        )
        doc_ids = [doc_id[0] for doc_id in doc_ids]
        
        # Get facts related to these documents
        facts = (
            self.db.query(Fact)
            .join(Fact.documents)
            .filter(Document.id.in_(doc_ids))
            .all()
        )
        
        results = []
        for fact in facts:
            results.append({
                "id": fact.id,
                "predicate": fact.predicate,
                "subject_entity_id": fact.subject_entity_id,
                "object_entity_id": fact.object_entity_id,
                "attributes": fact.attributes_json or {},
                "confidence": fact.confidence,
                "source_type": fact.source_type,
                "provenance": fact.provenance_json or []
            })
        
        return results
    
    def get_events_for_facts(self, fact_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Get events derived from given facts.
        
        Args:
            fact_ids: List of fact IDs
        
        Returns:
            List of event dictionaries
        """
        if not fact_ids:
            return []
        
        # Find events that reference these facts
        events = []
        
        # Query events that have these fact IDs in their derived_fact_ids JSON
        for fact_id in fact_ids:
            # SQLite JSON query for fact IDs
            event_query = (
                self.db.query(Event)
                .filter(func.json_extract(Event.derived_fact_ids, '$') != None)
                .all()
            )
            
            for event in event_query:
                derived_fact_ids = event.derived_fact_ids or []
                if fact_id in derived_fact_ids and event not in events:
                    events.append(event)
        
        results = []
        for event in events:
            results.append({
                "id": event.id,
                "label": event.label,
                "time_start": event.time_start.isoformat() if event.time_start else None,
                "time_end": event.time_end.isoformat() if event.time_end else None,
                "actors": event.actors_json or [],
                "location": event.location,
                "derived_fact_ids": event.derived_fact_ids or [],
                "confidence": event.confidence,
                "source_type": event.source_type,
                "provenance": event.provenance_json or []
            })
        
        return results
    
    def get_document_by_id(self, document_id: int) -> Optional[Document]:
        """
        Get document by ID.
        
        Args:
            document_id: Document ID
        
        Returns:
            Document model or None
        """
        return self.db.query(Document).filter(Document.id == document_id).first()
    
    def search_entities(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for entities by name/value.
        
        Args:
            query: Search query
            limit: Maximum results
        
        Returns:
            List of entity dictionaries
        """
        query_terms = self._extract_query_terms(query)
        
        conditions = []
        for term in query_terms:
            conditions.append(Entity.value.ilike(f"%{term}%"))
        
        if not conditions:
            return []
        
        entities = (
            self.db.query(Entity)
            .filter(or_(*conditions))
            .limit(limit)
            .all()
        )
        
        results = []
        for entity in entities:
            results.append({
                "id": entity.id,
                "type": entity.type,
                "value": entity.value,
                "canonical_id": entity.canonical_id
            })
        
        return results
    
    def _extract_query_terms(self, query: str) -> List[str]:
        """
        Extract search terms from query.
        
        Args:
            query: User query
        
        Returns:
            List of search terms
        """
        # Simple tokenization - can be enhanced
        import re
        
        # Remove common question words
        stop_words = {"what", "when", "where", "who", "how", "why", "is", "was", "were", "the", "a", "an"}
        
        # Extract words (alphanumeric + basic punctuation)
        terms = re.findall(r'\b\w+\b', query.lower())
        
        # Filter stop words and short terms
        filtered_terms = [
            term for term in terms 
            if term not in stop_words and len(term) > 2
        ]
        
        return filtered_terms[:5]  # Limit to 5 terms for performance
    
    def _score_passage(self, passage: Passage, query_terms: List[str]) -> float:
        """
        Score passage relevance to query terms.
        
        Args:
            passage: Passage model
            query_terms: List of query terms
        
        Returns:
            Relevance score (0.0-1.0)
        """
        if not query_terms:
            return 0.1  # Base score
        
        text = passage.text.lower()
        matches = 0
        total_frequency = 0
        
        for term in query_terms:
            count = text.count(term)
            if count > 0:
                matches += 1
                total_frequency += count
        
        # Score based on term coverage and frequency
        term_coverage = matches / len(query_terms)
        frequency_boost = min(total_frequency / len(query_terms), 2.0)  # Cap at 2x boost
        
        base_score = term_coverage * 0.7 + (frequency_boost / 2.0) * 0.3
        
        # Length normalization (prefer concise passages with good matches)
        length_penalty = 1.0 if len(text) <= 500 else 0.8
        
        return min(base_score * length_penalty, 1.0)