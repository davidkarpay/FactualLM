"""Document management endpoints."""
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Document, Passage

router = APIRouter()


@router.get("/documents/{document_id}")
async def get_document(document_id: int, db: Session = Depends(get_db)) -> Dict:
    """
    Get document by ID.
    
    Args:
        document_id: Document ID
        db: Database session
    
    Returns:
        Document metadata
    
    Raises:
        HTTPException: If document not found
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document.to_dict()


@router.get("/passages")
async def get_passages(
    document_id: Optional[int] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(50, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """
    Get passages, optionally filtered by document or search query.
    
    Args:
        document_id: Filter by document ID
        q: Search query (basic text search)
        limit: Maximum number of results
        offset: Offset for pagination
        db: Database session
    
    Returns:
        List of passages
    """
    query = db.query(Passage)
    
    if document_id:
        query = query.filter(Passage.document_id == document_id)
    
    if q:
        # Basic text search
        query = query.filter(Passage.text.contains(q))
    
    passages = query.offset(offset).limit(limit).all()
    
    return [passage.to_dict() for passage in passages]


@router.get("/documents")
async def list_documents(
    source_type: Optional[str] = Query(None),
    limit: int = Query(50, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
) -> List[Dict]:
    """
    List documents.
    
    Args:
        source_type: Filter by source type
        limit: Maximum number of results
        offset: Offset for pagination
        db: Database session
    
    Returns:
        List of documents
    """
    query = db.query(Document)
    
    if source_type:
        query = query.filter(Document.source_type == source_type)
    
    documents = query.order_by(Document.uploaded_at.desc()).offset(offset).limit(limit).all()
    
    return [doc.to_dict() for doc in documents]