"""Extraction API endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Document, Entity, Fact, Event
from app.extraction.extractor import ExtractionPipeline
from pydantic import BaseModel


router = APIRouter()


class ExtractionRequest(BaseModel):
    """Request model for extraction."""
    document_id: int
    source_type: Optional[str] = "STATE_DISCOVERY"


class EntityResponse(BaseModel):
    """Response model for entities."""
    id: Optional[int] = None
    type: str
    value: str
    canonical_id: Optional[int] = None
    confidence: Optional[float] = None


class FactResponse(BaseModel):
    """Response model for facts."""
    id: Optional[int] = None
    predicate: str
    subject_entity: Optional[str] = None
    object_entity: Optional[str] = None
    attributes: dict = {}
    confidence: float
    source_type: str
    created_via: str
    provenance: List[dict] = []


class EventResponse(BaseModel):
    """Response model for events."""
    id: Optional[int] = None
    label: str
    time_start: str
    time_end: Optional[str] = None
    actors: List[str] = []
    location: Optional[str] = None
    confidence: float
    source_type: str
    provenance: List[dict] = []


class ExtractionResponse(BaseModel):
    """Response model for full extraction."""
    document_id: int
    entities: List[EntityResponse]
    facts: List[FactResponse]
    events: List[EventResponse]
    source_type: str


@router.post("/facts", response_model=ExtractionResponse)
async def extract_facts(
    request: ExtractionRequest,
    db: Session = Depends(get_db)
):
    """
    Extract facts and events from a document.
    
    Args:
        request: Extraction request with document_id and source_type
        db: Database session
        
    Returns:
        Extracted entities, facts, and events
    """
    # Get document from database
    document = db.query(Document).filter(Document.id == request.document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get document text by joining passages
    passages = db.query(Document).filter(Document.id == request.document_id).first().passages
    if not passages:
        raise HTTPException(status_code=400, detail="Document has no text content")
    
    # Combine passage texts
    full_text = " ".join([passage.text for passage in passages])
    
    # Initialize extraction pipeline
    pipeline = ExtractionPipeline()
    
    try:
        # Run extraction
        extraction_result = pipeline.extract_all(
            text=full_text,
            document_id=document.filename,
            source_type=request.source_type or "STATE_DISCOVERY"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")
    
    # Save entities to database
    entity_map = {}
    saved_entities = []
    for entity_data in extraction_result["entities"]:
        # Check if entity already exists
        existing_entity = db.query(Entity).filter(
            Entity.type == entity_data["type"],
            Entity.value == entity_data["value"]
        ).first()
        
        if existing_entity:
            entity = existing_entity
        else:
            entity = Entity(
                type=entity_data["type"],
                value=entity_data["value"],
                canonical_id=None  # Will implement canonicalization later
            )
            db.add(entity)
            db.commit()
            db.refresh(entity)
        
        entity_map[entity_data["value"]] = entity
        saved_entities.append(EntityResponse(
            id=entity.id,
            type=entity.type,
            value=entity.value,
            canonical_id=entity.canonical_id,
            confidence=entity_data.get("confidence", 1.0)
        ))
    
    # Save facts to database
    saved_facts = []
    for fact_data in extraction_result["facts"]:
        # Find subject and object entities
        subject_entity_id = None
        object_entity_id = None
        
        if fact_data.get("subject_entity"):
            subject_entity = entity_map.get(fact_data["subject_entity"])
            if subject_entity:
                subject_entity_id = subject_entity.id
        
        if fact_data.get("object_entity") and fact_data["object_entity"] in entity_map:
            object_entity = entity_map.get(fact_data["object_entity"])
            if object_entity:
                object_entity_id = object_entity.id
        
        fact = Fact(
            predicate=fact_data["predicate"],
            subject_entity_id=subject_entity_id,
            object_entity_id=object_entity_id,
            attributes_json=fact_data.get("attributes", {}),
            confidence=fact_data["confidence"],
            source_type=fact_data["source_type"],
            created_via=fact_data["created_via"],
            provenance_json=fact_data.get("provenance", [])
        )
        db.add(fact)
        db.commit()
        db.refresh(fact)
        
        # Link fact to document
        fact.documents.append(document)
        db.commit()
        
        saved_facts.append(FactResponse(
            id=fact.id,
            predicate=fact.predicate,
            subject_entity=fact_data.get("subject_entity"),
            object_entity=fact_data.get("object_entity"),
            attributes=fact.attributes_json or {},
            confidence=fact.confidence,
            source_type=fact.source_type,
            created_via=fact.created_via,
            provenance=fact.provenance_json or []
        ))
    
    # Save events to database
    saved_events = []
    for event_data in extraction_result["events"]:
        event = Event(
            label=event_data["label"],
            time_start=event_data["time_start"],
            time_end=event_data.get("time_end"),
            actors_json=event_data.get("actors", []),
            location=event_data.get("location"),
            confidence=event_data["confidence"],
            source_type=event_data["source_type"],
            provenance_json=event_data.get("provenance", [])
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        
        # Link event to document
        event.documents.append(document)
        db.commit()
        
        saved_events.append(EventResponse(
            id=event.id,
            label=event.label,
            time_start=event.time_start.isoformat(),
            time_end=event.time_end.isoformat() if event.time_end else None,
            actors=event.actors_json or [],
            location=event.location,
            confidence=event.confidence,
            source_type=event.source_type,
            provenance=event.provenance_json or []
        ))
    
    return ExtractionResponse(
        document_id=request.document_id,
        entities=saved_entities,
        facts=saved_facts,
        events=saved_events,
        source_type=request.source_type or "STATE_DISCOVERY"
    )


@router.get("/entities", response_model=List[EntityResponse])
async def get_entities(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    limit: int = Query(100, description="Maximum number of entities to return"),
    db: Session = Depends(get_db)
):
    """
    Get extracted entities.
    
    Args:
        entity_type: Optional filter by entity type
        limit: Maximum number of results
        db: Database session
        
    Returns:
        List of entities
    """
    query = db.query(Entity)
    
    if entity_type:
        query = query.filter(Entity.type == entity_type)
    
    entities = query.limit(limit).all()
    
    return [
        EntityResponse(
            id=entity.id,
            type=entity.type,
            value=entity.value,
            canonical_id=entity.canonical_id
        )
        for entity in entities
    ]