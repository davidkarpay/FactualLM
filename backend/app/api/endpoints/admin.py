"""Admin API endpoints for fact resolution and management."""
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Any, Dict, Optional
from datetime import datetime

from app.db.database import get_db
from app.db.models import Fact, AuditLog

router = APIRouter()


class FactResolutionRequest(BaseModel):
    """Request model for fact resolution."""
    action: str = Field(..., pattern="^(accept|reject|edit|merge)$", description="Resolution action")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Updated confidence score")
    predicate: Optional[str] = Field(None, max_length=255, description="Updated predicate")
    attributes: Optional[Dict[str, Any]] = Field(None, description="Updated attributes")
    merge_with_id: Optional[int] = Field(None, description="ID of fact to merge with")
    notes: Optional[str] = Field(None, max_length=1000, description="Admin notes")


class FactResolutionResponse(BaseModel):
    """Response model for fact resolution."""
    success: bool
    message: str
    audit_id: int
    fact_id: int
    action: str


@router.post("/facts/{fact_id}/resolve", response_model=FactResolutionResponse, tags=["admin"])
def resolve_fact(
    fact_id: int,
    resolution: FactResolutionRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Resolve a fact through administrative review.
    
    This endpoint allows administrators to:
    - **accept**: Mark fact as verified (confidence = 1.0)
    - **reject**: Mark fact as invalid (confidence = 0.0) 
    - **edit**: Modify fact properties (predicate, attributes, confidence)
    - **merge**: Combine with another fact and mark as duplicate
    
    All actions are logged in the audit trail with:
    - Timestamp and user context
    - Before/after values
    - IP address and user agent
    - Action justification
    
    **Security**: This endpoint requires admin privileges (future authentication)
    
    **Audit Trail**: Every action creates an audit log entry for compliance
    """
    # Get the fact
    fact = db.query(Fact).filter(Fact.id == fact_id).first()
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    
    # Store original values for audit
    old_values = fact.to_dict()
    
    # Process action
    try:
        if resolution.action == "accept":
            fact.confidence = 1.0
            fact.created_via = "HUMAN_REVIEW"
            message = "Fact accepted and marked as verified"
            
        elif resolution.action == "reject":
            fact.confidence = 0.0
            fact.created_via = "HUMAN_REVIEW" 
            message = "Fact rejected and marked as invalid"
            
        elif resolution.action == "edit":
            if resolution.confidence is not None:
                fact.confidence = resolution.confidence
            if resolution.predicate is not None:
                fact.predicate = resolution.predicate
            if resolution.attributes is not None:
                fact.attributes_json = resolution.attributes
            fact.created_via = "HUMAN_REVIEW"
            message = "Fact updated with new values"
            
        elif resolution.action == "merge":
            if not resolution.merge_with_id:
                raise HTTPException(
                    status_code=400, 
                    detail="merge_with_id required for merge action"
                )
            
            # Check target fact exists
            target_fact = db.query(Fact).filter(Fact.id == resolution.merge_with_id).first()
            if not target_fact:
                raise HTTPException(status_code=400, detail="Target fact not found")
            
            # Mark as duplicate (confidence = 0, but preserve original)
            fact.confidence = 0.0
            fact.created_via = "HUMAN_REVIEW"
            fact.attributes_json = (fact.attributes_json or {})
            fact.attributes_json["merged_with"] = resolution.merge_with_id
            fact.attributes_json["original_confidence"] = old_values.get("confidence", 1.0)
            
            message = f"Fact merged with fact {resolution.merge_with_id}"
        
        # Commit fact changes
        db.commit()
        
        # Create audit log entry
        audit_entry = AuditLog(
            user_id="admin",  # Future: extract from auth token
            action=resolution.action,
            resource_type="fact",
            resource_id=fact_id,
            old_values=old_values,
            new_values=fact.to_dict(),
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )
        
        # Add notes to audit if provided
        if resolution.notes:
            audit_entry.new_values = audit_entry.new_values or {}
            audit_entry.new_values["admin_notes"] = resolution.notes
        
        db.add(audit_entry)
        db.commit()
        
        return FactResolutionResponse(
            success=True,
            message=message,
            audit_id=audit_entry.id,
            fact_id=fact_id,
            action=resolution.action
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to resolve fact: {str(e)}"
        )


@router.get("/facts/{fact_id}/audit", tags=["admin"])
def get_fact_audit_trail(
    fact_id: int,
    db: Session = Depends(get_db)
):
    """
    Get audit trail for a specific fact.
    
    Returns chronological list of all administrative actions
    taken on the fact, including:
    - Timestamps and users
    - Before/after values  
    - Action justifications
    - IP addresses for security tracking
    """
    # Verify fact exists
    fact = db.query(Fact).filter(Fact.id == fact_id).first()
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    
    # Get audit entries
    audit_entries = (
        db.query(AuditLog)
        .filter(
            AuditLog.resource_type == "fact",
            AuditLog.resource_id == fact_id
        )
        .order_by(AuditLog.timestamp.desc())
        .all()
    )
    
    return {
        "fact_id": fact_id,
        "current_state": fact.to_dict(),
        "audit_trail": [entry.to_dict() for entry in audit_entries]
    }


@router.get("/audit", tags=["admin"])
def get_recent_audit_entries(
    limit: int = 50,
    resource_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get recent audit entries across all resources.
    
    Useful for monitoring administrative activity and
    compliance reporting.
    
    **Filters**:
    - limit: Number of entries to return (max 100)
    - resource_type: Filter by resource type (fact, entity, etc.)
    """
    if limit > 100:
        limit = 100
    
    query = db.query(AuditLog)
    
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    
    audit_entries = (
        query.order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    
    return {
        "entries": [entry.to_dict() for entry in audit_entries],
        "total_shown": len(audit_entries),
        "filters": {"resource_type": resource_type} if resource_type else {}
    }