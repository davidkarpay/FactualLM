"""Database models for FactualLM."""
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy import Table

from .database import Base


# Association tables for many-to-many relationships
fact_documents = Table(
    'fact_documents',
    Base.metadata,
    Column('fact_id', Integer, ForeignKey('facts.id'), primary_key=True),
    Column('document_id', Integer, ForeignKey('documents.id'), primary_key=True)
)

event_documents = Table(
    'event_documents',
    Base.metadata,
    Column('event_id', Integer, ForeignKey('events.id'), primary_key=True),
    Column('document_id', Integer, ForeignKey('documents.id'), primary_key=True)
)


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
    facts = relationship("Fact", secondary="fact_documents", back_populates="documents")
    events = relationship("Event", secondary="event_documents", back_populates="documents")
    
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


class AuditLog(Base):
    """Audit log for administrative actions."""
    
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    user_id = Column(String(100), nullable=True)  # Future: actual user system
    action = Column(String(100), nullable=False)  # accept, edit, merge, etc.
    resource_type = Column(String(50), nullable=False)  # fact, entity, etc.
    resource_id = Column(Integer, nullable=False)
    old_values = Column(JSON, nullable=True)  # Previous state
    new_values = Column(JSON, nullable=True)  # New state
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "user_id": self.user_id,
            "action": self.action,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "old_values": self.old_values or {},
            "new_values": self.new_values or {},
            "ip_address": self.ip_address,
            "user_agent": self.user_agent
        }


class Entity(Base):
    """Entity model for extracted entities."""
    
    __tablename__ = "entities"
    
    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum("PERSON", "ORG", "LOCATION", "OBJECT", "MONEY", "OTHER", name="entity_type"), nullable=False)
    value = Column(String(255), nullable=False, index=True)
    canonical_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    canonical_entity = relationship("Entity", remote_side=[id], backref="aliases")
    subject_facts = relationship("Fact", foreign_keys="Fact.subject_entity_id", back_populates="subject_entity")
    object_facts = relationship("Fact", foreign_keys="Fact.object_entity_id", back_populates="object_entity")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "type": self.type,
            "value": self.value,
            "canonical_id": self.canonical_id,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Fact(Base):
    """Fact model for extracted facts."""
    
    __tablename__ = "facts"
    
    id = Column(Integer, primary_key=True, index=True)
    predicate = Column(String(255), nullable=False, index=True)
    subject_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    object_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=True)
    attributes_json = Column(JSON, default=dict)
    confidence = Column(Float, default=1.0)
    source_type = Column(Enum("STATE_DISCOVERY", "INVESTIGATION", "DEFENSE_INTERNAL", name="source_type"), nullable=False)
    created_via = Column(Enum("EXTRACTOR", "HUMAN_REVIEW", name="created_via"), default="EXTRACTOR")
    provenance_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    subject_entity = relationship("Entity", foreign_keys=[subject_entity_id], back_populates="subject_facts")
    object_entity = relationship("Entity", foreign_keys=[object_entity_id], back_populates="object_facts")
    documents = relationship("Document", secondary=fact_documents, back_populates="facts")
    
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
            "provenance": self.provenance_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Event(Base):
    """Event model for timeline events."""
    
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, index=True)
    label = Column(String(255), nullable=False, index=True)
    time_start = Column(DateTime, nullable=False, index=True)
    time_end = Column(DateTime, nullable=True, index=True)
    actors_json = Column(JSON, default=list)
    location = Column(String(255), nullable=True)
    derived_fact_ids = Column(JSON, default=list)
    confidence = Column(Float, default=1.0)
    source_type = Column(Enum("STATE_DISCOVERY", "INVESTIGATION", "DEFENSE_INTERNAL", name="event_source_type"), nullable=False)
    provenance_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    documents = relationship("Document", secondary=event_documents, back_populates="events")
    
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
            "provenance": self.provenance_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None
        }