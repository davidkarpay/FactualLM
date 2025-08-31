"""Timeline API endpoints."""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.db.database import get_db
from app.db.models import Event
from pydantic import BaseModel


router = APIRouter()


class EventOut(BaseModel):
    """Response model for timeline events."""
    id: int
    label: str
    time_start: str
    time_end: Optional[str] = None
    actors: List[str] = []
    location: Optional[str] = None
    confidence: float
    source_type: str
    provenance: List[dict] = []


class PageOut(BaseModel):
    """Paginated response model for timeline query."""
    items: List[EventOut]
    total: int
    page: int
    limit: int


class TimelineEventResponse(BaseModel):
    """Legacy response model for timeline events."""
    id: int
    label: str
    time_start: str
    time_end: Optional[str] = None
    actors: List[str] = []
    location: Optional[str] = None
    confidence: float
    source_type: str
    provenance: List[dict] = []
    created_at: str


class TimelineResponse(BaseModel):
    """Legacy response model for timeline query."""
    events: List[TimelineEventResponse]
    total_count: int
    filters_applied: dict


@router.get("/", response_model=PageOut)
async def get_timeline(
    actor: Optional[str] = Query(None, description="Filter by actor name"),
    source_type: Optional[str] = Query(None, description="Filter by source type"),
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"),
    confidence_min: Optional[float] = Query(None, description="Minimum confidence threshold"),
    page: int = Query(1, description="Page number (1-based)", ge=1, le=10000),
    limit: int = Query(50, description="Number of events per page", ge=1, le=200),
    sort: str = Query("time_start.asc", description="Sort order (time_start.asc or time_start.desc)"),
    db: Session = Depends(get_db)
):
    """
    Get timeline of events with pagination and optional filtering.
    
    Args:
        actor: Filter events involving specific actor
        source_type: Filter by source type (STATE_DISCOVERY, INVESTIGATION, DEFENSE_INTERNAL)
        date_from: Start date for time range filter
        date_to: End date for time range filter
        confidence_min: Minimum confidence threshold
        page: Page number (1-based)
        limit: Number of events per page
        sort: Sort order (time_start.asc or time_start.desc)
        db: Database session
        
    Returns:
        Paginated timeline response with filtered events
    """
    # Start with base query
    query = db.query(Event)
    
    # Apply actor filter (case-insensitive substring match)
    if actor:
        actor_lower = actor.lower()
        query = query.filter(
            or_(
                Event.actors_json.cast(str).ilike(f'%{actor_lower}%'),
                Event.location.ilike(f'%{actor_lower}%')
            )
        )
    
    # Apply source type filter
    if source_type:
        query = query.filter(Event.source_type == source_type)
    
    # Apply date range filters
    if date_from:
        try:
            start_date = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
            query = query.filter(Event.time_start >= start_date)
        except ValueError:
            # If date parsing fails, skip this filter
            pass
    
    if date_to:
        try:
            end_date = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
            query = query.filter(
                or_(
                    Event.time_end <= end_date,
                    and_(Event.time_end.is_(None), Event.time_start <= end_date)
                )
            )
        except ValueError:
            # If date parsing fails, skip this filter
            pass
    
    # Apply confidence filter
    if confidence_min is not None:
        query = query.filter(Event.confidence >= confidence_min)
    
    # Apply sorting
    if sort == "time_start.desc":
        query = query.order_by(Event.time_start.desc(), Event.id.desc())
    else:  # default to time_start.asc
        query = query.order_by(Event.time_start.asc(), Event.id.asc())
    
    # Get total count before pagination
    total = query.count()
    
    # Calculate offset from page number
    offset = (page - 1) * limit
    
    # Apply pagination
    events = query.offset(offset).limit(limit).all()
    
    # Convert to response format
    event_items = []
    for event in events:
        event_items.append(EventOut(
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
    
    return PageOut(
        items=event_items,
        total=total,
        page=page,
        limit=limit
    )


@router.get("/events/{event_id}", response_model=TimelineEventResponse)
async def get_event_details(
    event_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific event.
    
    Args:
        event_id: Event ID
        db: Database session
        
    Returns:
        Event details
    """
    event = db.query(Event).filter(Event.id == event_id).first()
    
    if not event:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Event not found")
    
    return TimelineEventResponse(
        id=event.id,
        label=event.label,
        time_start=event.time_start.isoformat(),
        time_end=event.time_end.isoformat() if event.time_end else None,
        actors=event.actors_json or [],
        location=event.location,
        confidence=event.confidence,
        source_type=event.source_type,
        provenance=event.provenance_json or [],
        created_at=event.created_at.isoformat() if event.created_at else ""
    )


@router.get("/summary", response_model=dict)
async def get_timeline_summary(
    source_type: Optional[str] = Query(None, description="Filter by source type"),
    db: Session = Depends(get_db)
):
    """
    Get summary statistics for the timeline.
    
    Args:
        source_type: Optional filter by source type
        db: Database session
        
    Returns:
        Timeline summary statistics
    """
    query = db.query(Event)
    
    if source_type:
        query = query.filter(Event.source_type == source_type)
    
    total_events = query.count()
    
    if total_events == 0:
        return {
            "total_events": 0,
            "date_range": None,
            "source_types": {},
            "top_actors": [],
            "top_locations": []
        }
    
    # Get date range
    earliest_event = query.order_by(Event.time_start.asc()).first()
    latest_event = query.order_by(Event.time_start.desc()).first()
    
    date_range = {
        "start": earliest_event.time_start.isoformat(),
        "end": latest_event.time_start.isoformat()
    }
    
    # Get source type distribution
    from sqlalchemy import func
    source_type_counts = (
        db.query(Event.source_type, func.count(Event.id))
        .group_by(Event.source_type)
        .all()
    )
    source_types = {source_type: count for source_type, count in source_type_counts}
    
    # Get top actors (simplified - would need JSON aggregation for full implementation)
    events_with_actors = query.filter(Event.actors_json.isnot(None)).limit(100).all()
    actor_counts = {}
    for event in events_with_actors:
        if event.actors_json:
            for actor in event.actors_json:
                actor_counts[actor] = actor_counts.get(actor, 0) + 1
    
    top_actors = sorted(actor_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    # Get top locations
    location_counts = (
        db.query(Event.location, func.count(Event.id))
        .filter(Event.location.isnot(None))
        .group_by(Event.location)
        .order_by(func.count(Event.id).desc())
        .limit(10)
        .all()
    )
    top_locations = [(location, count) for location, count in location_counts]
    
    return {
        "total_events": total_events,
        "date_range": date_range,
        "source_types": source_types,
        "top_actors": [{"name": actor, "count": count} for actor, count in top_actors],
        "top_locations": [{"name": location, "count": count} for location, count in top_locations]
    }