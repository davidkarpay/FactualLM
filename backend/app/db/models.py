"""Database models for FactualLM."""
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class Document(Base):
    """Document model for ingested files."""
    
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    mime = Column(String(100), nullable=False)
    hash_sha256 = Column(String(64), unique=True, nullable=False, index=True)
    pages = Column(Integer, default=1)
    source_type = Column(String(50), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    meta = Column(JSON, default=dict)
    
    # Relationships
    passages = relationship("Passage", back_populates="document", cascade="all, delete-orphan")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "filename": self.filename,
            "mime": self.mime,
            "hash_sha256": self.hash_sha256,
            "pages": self.pages,
            "source_type": self.source_type,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "meta": self.meta or {}
        }


class Passage(Base):
    """Passage model for document chunks."""
    
    __tablename__ = "passages"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    page = Column(Integer, nullable=False)
    span_start = Column(Integer, nullable=False)
    span_end = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    bbox_json = Column(JSON, nullable=True)
    chunk_id = Column(String(100), nullable=True, index=True)
    embedding = Column(JSON, nullable=True)  # Store as JSON array for now
    
    # Relationships
    document = relationship("Document", back_populates="passages")
    
    def validate_spans(self, full_text: str) -> bool:
        """
        Validate that spans are within bounds.
        
        Args:
            full_text: Full document text
        
        Returns:
            True if spans are valid
        """
        if self.span_start < 0 or self.span_end < 0:
            return False
        
        if self.span_start > len(full_text) or self.span_end > len(full_text):
            return False
        
        if self.span_start >= self.span_end:
            return False
        
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "page": self.page,
            "span_start": self.span_start,
            "span_end": self.span_end,
            "text": self.text,
            "bbox": self.bbox_json,
            "chunk_id": self.chunk_id,
            "embedding": self.embedding
        }


# Future models for Phase 2
class Entity(Base):
    """Entity model for extracted entities."""
    
    __tablename__ = "entities"
    
    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50), nullable=False)
    value = Column(String(255), nullable=False)
    canonical_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "type": self.type,
            "value": self.value,
            "canonical_id": self.canonical_id
        }


class Fact(Base):
    """Fact model for extracted facts."""
    
    __tablename__ = "facts"
    
    id = Column(Integer, primary_key=True, index=True)
    predicate = Column(String(255), nullable=False)
    subject_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    object_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    attributes_json = Column(JSON, default=dict)
    confidence = Column(Float, default=1.0)
    source_type = Column(String(50), nullable=False)
    created_via = Column(String(50), default="extraction")
    provenance_json = Column(JSON, default=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "predicate": self.predicate,
            "subject_entity_id": self.subject_entity_id,
            "object_entity_id": self.object_entity_id,
            "attributes": self.attributes_json or {},
            "confidence": self.confidence,
            "source_type": self.source_type,
            "created_via": self.created_via,
            "provenance": self.provenance_json or []
        }


class Event(Base):
    """Event model for timeline events."""
    
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, index=True)
    label = Column(String(255), nullable=False)
    time_start = Column(DateTime, nullable=False)
    time_end = Column(DateTime, nullable=True)
    actors_json = Column(JSON, default=list)
    location = Column(String(255), nullable=True)
    derived_fact_ids = Column(JSON, default=list)
    confidence = Column(Float, default=1.0)
    source_type = Column(String(50), nullable=False)
    provenance_json = Column(JSON, default=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "label": self.label,
            "time_start": self.time_start.isoformat() if self.time_start else None,
            "time_end": self.time_end.isoformat() if self.time_end else None,
            "actors": self.actors_json or [],
            "location": self.location,
            "derived_fact_ids": self.derived_fact_ids or [],
            "confidence": self.confidence,
            "source_type": self.source_type,
            "provenance": self.provenance_json or []
        }